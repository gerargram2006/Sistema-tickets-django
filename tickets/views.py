from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group, User
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect, reverse
from django.views.decorators.http import require_POST
from django.views.generic import ListView
from .models import Ticket, Articulo, Area, Categoria
from .forms import ComentarioForm, RegistroClienteForm, TicketForm
from .historial import HistorialComentarios
from .estructura import Pila
from .servicios import asignar_siguiente_ticket_fifo, registrar_cambio_estado
from .estructuras.arbol_bst import altura, construir_indice_balanceado, contar_pasos
from .estructuras.arbol_categorias import construir_arbol, buscar_nodo, nombres_subarbol
from .estructuras.ranking import ranking_agentes
from .estructuras.red import red_de_areas, ruta_mas_corta
from .estructuras.cola_prioridad import cola_urgentes, primeros


def _completar_ticket(ticket, user):
    cambios = []
    if ticket.estado == "completado":
        if ticket.resuelto_por_id is None:
            ticket.resuelto_por = user
            cambios.append("resuelto_por")
        if ticket.agente_asignado_id is None:
            ticket.agente_asignado = user
            cambios.append("agente_asignado")
    elif ticket.resuelto_por_id is not None:
        # Un ticket reabierto deja de tener responsable de resolución.
        ticket.resuelto_por = None
        cambios.append("resuelto_por")
    if cambios:
        ticket.save(update_fields=cambios)


def buscar_articulo(titulo_buscado):
    # Se obtienen todos los artículos y se ordenan alfabéticamente sin distinguir mayúsculas
    objetivo = (titulo_buscado or "").strip().casefold()
    articulos = sorted(Articulo.objects.all(), key=lambda a: a.titulo.casefold())
    inicio = 0
    fin = len(articulos) - 1
    comparaciones = 0

    while inicio <= fin:
        comparaciones += 1
        medio = (inicio + fin) // 2
        titulo_medio = articulos[medio].titulo.casefold()

        if titulo_medio == objetivo:
            return articulos[medio], comparaciones
        elif titulo_medio < objetivo:
            inicio = medio + 1
        else:
            fin = medio - 1

    return None, comparaciones


@login_required
def articulos(request):
    consulta = request.GET.get("q", "").strip()
    resultado = None
    comparaciones = 0
    sugerencias = []
    if consulta:
        resultado, comparaciones = buscar_articulo(consulta)
        if resultado is None:
            sugerencias = Articulo.objects.filter(titulo__icontains=consulta).order_by("titulo")[:10]
    return render(request, "tickets/articulos.html", {
        "consulta": consulta,
        "resultado": resultado,
        "comparaciones": comparaciones,
        "sugerencias": sugerencias,
        "articulos": Articulo.objects.order_by("titulo"),
    })


@login_required
def buscar_ticket_bst(request):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    base = (
        Ticket.objects.all()
        if es_agente
        else Ticket.objects.filter(creado_por=request.user)
    )
    consulta = request.GET.get("id", "").strip()
    tickets = list(base.only("id", "titulo"))
    raiz = construir_indice_balanceado(tickets)
    altura_arbol = altura(raiz)
    ticket = None
    comparaciones = 0
    error = ""

    if consulta:
        try:
            codigo = int(consulta)
        except ValueError:
            error = "Ingresa un ID numérico válido."
        else:
            comparaciones = contar_pasos(raiz, codigo)
            ticket = base.filter(id=codigo).first()

    return render(request, "tickets/buscar_ticket.html", {
        "consulta": consulta,
        "ticket": ticket,
        "comparaciones": comparaciones,
        "altura_arbol": altura_arbol,
        "total": len(tickets),
        "error": error,
        "es_agente": es_agente,
    })


@login_required
@require_POST
def tomar_siguiente_ticket(request):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if not es_agente:
        return HttpResponseForbidden("Solo los agentes pueden tomar tickets de la cola.")

    ticket = asignar_siguiente_ticket_fifo(request.user)
    if ticket is None:
        messages.info(request, "No hay tickets abiertos sin asignar en la cola.")
        return redirect("lista_tickets")

    messages.success(request, f"Tomaste el ticket #{ticket.id}: {ticket.titulo}")
    return redirect("detalle_ticket", ticket_id=ticket.id)


@login_required
def lista_tickets(request):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser

    if es_agente:
        base_tickets = Ticket.objects.all().select_related("categoria", "creado_por", "area").order_by("-creado")
    else:
        base_tickets = Ticket.objects.filter(creado_por=request.user).select_related("categoria", "area").order_by("-creado")

    categoria_actual = request.GET.get("categoria", "").strip()
    if categoria_actual:
        arbol = construir_arbol(Categoria.objects.all())
        nodo_cat = buscar_nodo(arbol, categoria_actual)
        if nodo_cat is not None:
            nombres = nombres_subarbol(nodo_cat)
            base_tickets = base_tickets.filter(categoria__nombre__in=nombres)
        else:
            categoria_actual = ""

    resumen = {
        "total": base_tickets.count(),
        "abiertos": base_tickets.filter(estado="abierto").count(),
        "en_progreso": base_tickets.filter(estado="en_progreso").count(),
        "completados": base_tickets.filter(estado="completado").count(),
    }

    tickets = base_tickets
    estado_filtro = request.GET.get("estado")
    if estado_filtro in dict(Ticket.ESTADOS):
        tickets = tickets.filter(estado=estado_filtro)
    else:
        estado_filtro = ""

    abiertos = base_tickets.filter(estado="abierto")
    urgentes = primeros(cola_urgentes(abiertos), 5)
    pendientes_sin_asignar = (
        Ticket.objects.filter(estado="abierto", agente_asignado__isnull=True).count()
        if es_agente
        else 0
    )

    return render(request, "tickets/lista.html", {
        "tickets": tickets,
        "es_agente": es_agente,
        "estado_actual": estado_filtro,
        "categoria_actual": categoria_actual,
        "resumen": resumen,
        "urgentes": urgentes,
        "pendientes_sin_asignar": pendientes_sin_asignar,
    })

@login_required
def detalle_ticket(request, ticket_id):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    qs_detalle = Ticket.objects.select_related(
        "categoria", "area", "creado_por", "agente_asignado", "resuelto_por"
    )
    if es_agente:
        ticket = get_object_or_404(qs_detalle, id=ticket_id)
    else:
        ticket = get_object_or_404(qs_detalle, id=ticket_id, creado_por=request.user)

    puede_editar = es_agente or ticket.estado != "completado"
    comentario_form = ComentarioForm()
    if request.method == "POST":
        if not puede_editar:
            return HttpResponseForbidden("No puedes comentar un ticket completado.")
        comentario_form = ComentarioForm(request.POST)
        if comentario_form.is_valid():
            comentario = comentario_form.save(commit=False)
            comentario.ticket = ticket
            autor = request.user.get_full_name().strip() or request.user.username
            comentario.autor = autor[:100]
            comentario.save()
            messages.success(request, "Comentario publicado.")
            url = reverse("detalle_ticket", args=[ticket.id])
            return redirect(f"{url}?pos={ticket.comentarios.count() - 1}")

    comentarios = list(ticket.comentarios.order_by("fecha"))

    historial = HistorialComentarios(comentarios)
    try:
        pos = max(0, min(int(request.GET.get("pos", "0")), max(0, len(comentarios) - 1)))
    except (TypeError, ValueError):
        pos = 0
    for _ in range(pos):
        historial.siguiente()

    historial_estados = list(
        ticket.historial_estados.select_related("usuario").order_by("-fecha")
    )

    return render(request, "tickets/detalle.html", {
        "ticket": ticket,
        "comentario_actual": historial.actual(),
        "hay_anterior": historial.hay_anterior(),
        "hay_siguiente": historial.hay_siguiente(),
        "pos": pos,
        "puede_editar": puede_editar,
        "comentario_form": comentario_form,
        "historial_estados": historial_estados,
        "comentarios": comentarios,
        "es_agente": es_agente,
        "puede_deshacer": es_agente and bool(historial_estados),
    })


@login_required
@require_POST
def accion_rapida_ticket(request, ticket_id):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if not es_agente:
        return HttpResponseForbidden("Solo los agentes pueden ejecutar acciones rápidas.")

    ticket = get_object_or_404(Ticket, id=ticket_id)
    accion = request.POST.get("accion", "").strip()
    estado_anterior = ticket.estado

    if accion == "tomar":
        ticket.agente_asignado = request.user
        if ticket.estado == "abierto":
            ticket.estado = "en_progreso"
            ticket.save(update_fields=["agente_asignado", "estado"])
            registrar_cambio_estado(ticket, estado_anterior, request.user)
        else:
            ticket.save(update_fields=["agente_asignado"])
        messages.success(request, f"Ticket #{ticket.id} asignado a {request.user.username}.")
    elif accion in dict(Ticket.ESTADOS):
        ticket.estado = accion
        ticket.save(update_fields=["estado"])
        _completar_ticket(ticket, request.user)
        registrar_cambio_estado(ticket, estado_anterior, request.user)
        messages.success(request, f"Estado actualizado a «{ticket.get_estado_display()}».")
    else:
        messages.warning(request, "Acción rápida no reconocida.")

    return redirect("detalle_ticket", ticket_id=ticket.id)


@login_required
@require_POST
def deshacer_ultimo_estado(request, ticket_id):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if not es_agente:
        return HttpResponseForbidden("Solo los agentes pueden deshacer cambios de estado.")

    ticket = get_object_or_404(Ticket, id=ticket_id)
    pila = Pila()
    for cambio in ticket.historial_estados.order_by("fecha"):
        pila.push(cambio)

    ultimo = pila.cima()
    if ultimo is None:
        messages.info(request, "Este ticket no tiene cambios de estado para deshacer.")
        return redirect("detalle_ticket", ticket_id=ticket.id)

    ticket.estado = ultimo.estado_anterior or "abierto"
    ticket.save(update_fields=["estado"])
    _completar_ticket(ticket, request.user)
    ultimo.delete()
    messages.success(
        request,
        f"Se deshizo el último cambio; el ticket volvió a «{ticket.get_estado_display()}».",
    )
    return redirect("detalle_ticket", ticket_id=ticket.id)

@login_required
def crear_ticket_form(request):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if request.method == "POST":
        form = TicketForm(request.POST, es_agente=es_agente)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.creado_por = request.user
            ticket.save()
            if es_agente:
                _completar_ticket(ticket, request.user)
            registrar_cambio_estado(ticket, None, request.user)
            messages.success(request, f"Ticket #{ticket.id} creado correctamente.")
            return redirect("lista_tickets")
    else:
        form = TicketForm(es_agente=es_agente)
    return render(request, "tickets/form_ticket.html", {"form": form, "titulo_pagina": "Nuevo ticket"})


@login_required
def editar_ticket_form(request, ticket_id):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if es_agente:
        ticket = get_object_or_404(Ticket, id=ticket_id)
    else:
        ticket = get_object_or_404(Ticket, id=ticket_id, creado_por=request.user)
        if ticket.estado == "completado":
            return HttpResponseForbidden("No puedes editar un ticket que ya fue completado.")
    if request.method == "POST":
        estado_anterior = ticket.estado
        form = TicketForm(request.POST, instance=ticket, es_agente=es_agente)
        if form.is_valid():
            ticket = form.save()
            if es_agente:
                _completar_ticket(ticket, request.user)
            registrar_cambio_estado(ticket, estado_anterior, request.user)
            messages.success(request, f"Ticket #{ticket.id} actualizado.")
            return redirect("detalle_ticket", ticket_id=ticket.id)
    else:
        form = TicketForm(instance=ticket, es_agente=es_agente)
    return render(request, "tickets/form_ticket.html", {"form": form, "titulo_pagina": "Editar ticket"})


class TicketListView(LoginRequiredMixin, ListView):
    model = Ticket
    template_name = "tickets/todos.html"
    context_object_name = "tickets"
    paginate_by = 10
    ordering = ["-creado"]

    def _es_agente(self):
        user = self.request.user
        return user.groups.filter(name="Agente").exists() or user.is_superuser

    def get_queryset(self):
        es_agente = self._es_agente()
        relaciones = ("categoria", "creado_por", "agente_asignado", "area")
        qs = (
            Ticket.objects.all()
            if es_agente
            else Ticket.objects.filter(creado_por=self.request.user)
        )
        qs = qs.select_related(*relaciones).order_by("-creado")

        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(titulo__icontains=q) | Q(descripcion__icontains=q))

        estado = self.request.GET.get("estado", "").strip()
        if estado in dict(Ticket.ESTADOS):
            qs = qs.filter(estado=estado)

        area_id = self.request.GET.get("area", "").strip()
        if area_id.isdigit():
            qs = qs.filter(area_id=int(area_id))

        if es_agente:
            asignacion = self.request.GET.get("asignacion", "").strip()
            if asignacion == "mios":
                qs = qs.filter(agente_asignado=self.request.user)
            elif asignacion == "sin_asignar":
                qs = qs.filter(agente_asignado__isnull=True)

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        es_agente = self._es_agente()
        params = self.request.GET.copy()
        params.pop("page", None)
        estado = self.request.GET.get("estado", "").strip()
        area = self.request.GET.get("area", "").strip()
        context.update({
            "es_agente": es_agente,
            "q": self.request.GET.get("q", "").strip(),
            "estado_actual": estado if estado in dict(Ticket.ESTADOS) else "",
            "area_actual": area if area.isdigit() else "",
            "asignacion_actual": self.request.GET.get("asignacion", "").strip() if es_agente else "",
            "areas": Area.objects.order_by("nombre"),
            "estados": Ticket.ESTADOS,
            "query_params": params.urlencode(),
        })
        return context

@login_required
def tablero(request):
    agentes = User.objects.filter(groups__name="Agente").annotate(
        num_resueltos=Count("tickets_resueltos", distinct=True)
    )
    ranking = ranking_agentes(agentes)
    total_resueltos = sum(fila["resueltos"] for fila in ranking)
    return render(request, "tickets/tablero.html", {
        "ranking": ranking,
        "total_resueltos": total_resueltos,
    })


@login_required
def red_areas(request):
    areas = list(Area.objects.order_by("nombre").prefetch_related("deriva_a"))
    red = red_de_areas(areas)
    filas = []
    total_conexiones = 0
    for i in range(len(red.nombres)):
        nombre = red.nombres[i]
        salen = red.grado(nombre)
        total_conexiones += salen
        celdas = [
            {"destino": red.nombres[j], "valor": red.matriz[i][j]}
            for j in range(len(red.nombres))
        ]
        filas.append({
            "nombre": nombre,
            "valores": red.matriz[i],
            "celdas": celdas,
            "salen": salen,
            "llegan": red.grado_entrada(nombre),
        })
    return render(request, "tickets/red_areas.html", {
        "nombres": red.nombres,
        "filas": filas,
        "total_areas": len(red.nombres),
        "total_conexiones": total_conexiones,
    })


@login_required
def ruta_areas(request):
    areas = list(Area.objects.order_by("nombre").prefetch_related("deriva_a"))
    nombres = {area.nombre for area in areas}
    desde = request.GET.get("desde", "")
    hasta = request.GET.get("hasta", "")
    ruta = None
    error_seleccion = ""
    if desde and hasta:
        if desde not in nombres or hasta not in nombres:
            error_seleccion = "Selecciona áreas válidas de la red de derivación."
        else:
            red = red_de_areas(areas)
            ruta = ruta_mas_corta(red, desde, hasta)
    return render(request, "tickets/ruta_areas.html", {
        "areas": areas,
        "desde": desde,
        "hasta": hasta,
        "ruta": ruta,
        "error_seleccion": error_seleccion,
    })


def registro_cliente(request):
    if request.user.is_authenticated:
        return redirect("lista_tickets")
    if request.method == "POST":
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = False
            user.is_superuser = False
            user.save()
            grupo_cliente, _ = Group.objects.get_or_create(name="Cliente")
            user.groups.add(grupo_cliente)
            login(request, user)
            messages.success(request, "Cuenta creada correctamente. ¡Bienvenido!")
            return redirect("lista_tickets")
    else:
        form = RegistroClienteForm()
    return render(request, "registration/registro.html", {"form": form})


def healthz(request):
    """Endpoint ligero de verificación de estado para despliegues en la nube."""
    return JsonResponse({"status": "ok"})