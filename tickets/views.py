from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect, reverse
from django.views.generic import ListView
from .models import Ticket, Articulo, Area, Categoria
from .forms import ComentarioForm, TicketForm
from .historial import HistorialComentarios
from django.contrib.auth.models import User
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
    # Se obtienen todos los artículos y se ordenan alfabéticamente
    articulos = list(Articulo.objects.all().order_by('titulo'))
    inicio = 0
    fin = len(articulos) - 1
    comparaciones = 0

    while inicio <= fin:
        comparaciones += 1
        medio = (inicio + fin) // 2
        titulo_medio = articulos[medio].titulo

        if titulo_medio == titulo_buscado:
            return articulos[medio], comparaciones
        elif titulo_medio < titulo_buscado:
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

    return render(request, "tickets/lista.html", {
        "tickets": tickets,
        "es_agente": es_agente,
        "estado_actual": estado_filtro,
        "categoria_actual": categoria_actual,
        "resumen": resumen,
        "urgentes": urgentes,
    })

@login_required
def detalle_ticket(request, ticket_id):
    es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
    if es_agente:
        ticket = get_object_or_404(Ticket, id=ticket_id)
    else:
        ticket = get_object_or_404(Ticket, id=ticket_id, creado_por=request.user)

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

    return render(request, "tickets/detalle.html", {
        "ticket": ticket,
        "comentario_actual": historial.actual(),
        "hay_anterior": historial.hay_anterior(),
        "hay_siguiente": historial.hay_siguiente(),
        "pos": pos,
        "puede_editar": puede_editar,
        "comentario_form": comentario_form,
    })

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
        form = TicketForm(request.POST, instance=ticket, es_agente=es_agente)
        if form.is_valid():
            ticket = form.save()
            if es_agente:
                _completar_ticket(ticket, request.user)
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

    def get_queryset(self):
        es_agente = self.request.user.groups.filter(name="Agente").exists() or self.request.user.is_superuser
        relaciones = ("categoria", "creado_por", "agente_asignado", "area")
        if es_agente:
            return Ticket.objects.all().select_related(*relaciones).order_by("-creado")
        return (
            Ticket.objects.filter(creado_por=self.request.user)
            .select_related(*relaciones)
            .order_by("-creado")
        )

@login_required
def tablero(request):
    agentes = User.objects.filter(groups__name="Agente")
    return render(request, "tickets/tablero.html", {"ranking": ranking_agentes(agentes)})


@login_required
def red_areas(request):
    areas = list(Area.objects.order_by("nombre").prefetch_related("deriva_a"))
    red = red_de_areas(areas)
    filas = []
    for i in range(len(red.nombres)):
        nombre = red.nombres[i]
        filas.append({
            "nombre": nombre,
            "valores": red.matriz[i],
            "salen": red.grado(nombre),
            "llegan": red.grado_entrada(nombre),
        })
    return render(request, "tickets/red_areas.html",
                  {"nombres": red.nombres, "filas": filas})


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