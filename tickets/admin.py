import csv

from django.contrib import admin, messages
from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html

from .models import Area, Articulo, Categoria, Comentario, HistorialEstado, Ticket, Usuario
from .servicios import asignar_siguiente_ticket_fifo, registrar_cambio_estado


admin.site.site_header = "Soporte · Panel de Administración"
admin.site.site_title = "Administración · Soporte"
admin.site.index_title = "Gestión del Sistema de Tickets"
admin.site.site_url = "/"
admin.site.empty_value_display = "—"


@admin.action(description="Marcar como en progreso")
def marcar_en_progreso(modeladmin, request, queryset):
    actualizados = 0
    for ticket in queryset:
        estado_anterior = ticket.estado
        ticket.estado = "en_progreso"
        ticket.resuelto_por = None
        ticket.save(update_fields=["estado", "resuelto_por"])
        registrar_cambio_estado(ticket, estado_anterior, request.user)
        actualizados += 1
    modeladmin.message_user(
        request,
        f"{actualizados} ticket(s) marcados como en progreso.",
        messages.SUCCESS,
    )


@admin.action(description="Marcar como completado")
def marcar_completado(modeladmin, request, queryset):
    actualizados = 0
    for ticket in queryset:
        estado_anterior = ticket.estado
        ticket.estado = "completado"
        if ticket.resuelto_por_id is None:
            ticket.resuelto_por = request.user
        if ticket.agente_asignado_id is None:
            ticket.agente_asignado = request.user
        ticket.save(update_fields=["estado", "resuelto_por", "agente_asignado"])
        registrar_cambio_estado(ticket, estado_anterior, request.user)
        actualizados += 1
    modeladmin.message_user(
        request,
        f"{actualizados} ticket(s) marcados como completados.",
        messages.SUCCESS,
    )


@admin.action(description="Reabrir tickets seleccionados")
def reabrir_tickets(modeladmin, request, queryset):
    actualizados = 0
    for ticket in queryset:
        estado_anterior = ticket.estado
        ticket.estado = "abierto"
        ticket.resuelto_por = None
        ticket.save(update_fields=["estado", "resuelto_por"])
        registrar_cambio_estado(ticket, estado_anterior, request.user)
        actualizados += 1
    modeladmin.message_user(
        request,
        f"{actualizados} ticket(s) reabiertos.",
        messages.SUCCESS,
    )


@admin.action(description="Asignarme el siguiente ticket abierto (FIFO)")
def asignarme_siguiente_fifo(modeladmin, request, queryset):
    ticket = asignar_siguiente_ticket_fifo(request.user)
    if ticket is None:
        modeladmin.message_user(
            request,
            "No hay tickets abiertos sin asignar en la cola.",
            messages.INFO,
        )
        return
    modeladmin.message_user(
        request,
        f"Tomaste el ticket #{ticket.id}: {ticket.titulo}",
        messages.SUCCESS,
    )


@admin.action(description="Asignarme los tickets seleccionados")
def asignarme_tickets(modeladmin, request, queryset):
    actualizados = queryset.update(agente_asignado=request.user)
    modeladmin.message_user(
        request,
        f"{actualizados} ticket(s) asignados a {request.user}.",
        messages.SUCCESS,
    )


def _sanitizar_celda_csv(valor):
    """Previene CSV/Formula Injection prefijando apóstrofo si inicia con carácter peligroso."""
    texto = str(valor)
    if texto.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{texto}"
    return texto


@admin.action(description="Exportar seleccionados a CSV")
def exportar_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="tickets.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "ID",
        "Título",
        "Estado",
        "Impacto",
        "Prioridad",
        "Categoría",
        "Área",
        "Creado por",
        "Agente asignado",
        "Resuelto por",
        "Creado",
    ])
    tickets = queryset.select_related(
        "categoria", "area", "creado_por", "agente_asignado", "resuelto_por"
    )
    for ticket in tickets:
        writer.writerow([
            ticket.id,
            _sanitizar_celda_csv(ticket.titulo),
            _sanitizar_celda_csv(ticket.get_estado_display()),
            ticket.impacto,
            ticket.prioridad(),
            _sanitizar_celda_csv(ticket.categoria.nombre if ticket.categoria else ""),
            _sanitizar_celda_csv(ticket.area.nombre if ticket.area else ""),
            _sanitizar_celda_csv(ticket.creado_por.username if ticket.creado_por else ""),
            _sanitizar_celda_csv(ticket.agente_asignado.username if ticket.agente_asignado else ""),
            _sanitizar_celda_csv(ticket.resuelto_por.username if ticket.resuelto_por else ""),
            timezone.localtime(ticket.creado).strftime("%Y-%m-%d %H:%M"),
        ])
    return response


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "total_derivaciones")
    search_fields = ("nombre",)
    filter_horizontal = ("deriva_a",)
    ordering = ("nombre",)
    list_per_page = 30

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("deriva_a")

    @admin.display(description="Deriva a")
    def total_derivaciones(self, obj):
        destinos = [a.nombre for a in obj.deriva_a.all()]
        return ", ".join(destinos) if destinos else "—"


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "peso", "padre", "total_subcategorias", "total_tickets")
    list_filter = ("peso", "padre")
    search_fields = ("nombre",)
    autocomplete_fields = ("padre",)
    list_select_related = ("padre",)
    ordering = ("nombre",)
    list_per_page = 50

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("padre")
            .annotate(
                _total_subcategorias=Count("subcategorias", distinct=True),
                _total_tickets=Count("ticket", distinct=True),
            )
        )

    @admin.display(description="Subcategorías", ordering="_total_subcategorias")
    def total_subcategorias(self, obj):
        return obj._total_subcategorias

    @admin.display(description="Tickets", ordering="_total_tickets")
    def total_tickets(self, obj):
        return obj._total_tickets


class ComentarioInline(admin.TabularInline):
    model = Comentario
    extra = 0
    fields = ("autor", "texto", "fecha")
    readonly_fields = ("fecha",)
    ordering = ("fecha",)


class HistorialEstadoInline(admin.TabularInline):
    model = HistorialEstado
    extra = 0
    fields = ("estado_anterior", "estado_nuevo", "usuario", "fecha")
    readonly_fields = ("estado_anterior", "estado_nuevo", "usuario", "fecha")
    can_delete = False
    ordering = ("-fecha",)


class AsignacionListFilter(admin.SimpleListFilter):
    title = "asignación"
    parameter_name = "asignacion"

    def lookups(self, request, model_admin):
        return (
            ("sin_asignar", "Sin asignar"),
            ("mios", "Asignados a mí"),
        )

    def queryset(self, request, queryset):
        if self.value() == "sin_asignar":
            return queryset.filter(agente_asignado__isnull=True)
        if self.value() == "mios":
            return queryset.filter(agente_asignado=request.user)
        return queryset


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "titulo",
        "estado_badge",
        "impacto",
        "prioridad_display",
        "dias_abierto",
        "categoria",
        "area",
        "creado_por",
        "agente_display",
        "creado",
    )
    list_display_links = ("id", "titulo")
    list_filter = (
        "estado",
        AsignacionListFilter,
        "impacto",
        "categoria",
        "area",
        "agente_asignado",
        "resuelto_por",
        "creado",
    )
    search_fields = (
        "=id",
        "titulo",
        "descripcion",
        "creado_por__username",
        "agente_asignado__username",
        "categoria__nombre",
        "area__nombre",
    )
    date_hierarchy = "creado"
    list_select_related = (
        "categoria",
        "area",
        "creado_por",
        "agente_asignado",
        "resuelto_por",
    )
    autocomplete_fields = (
        "categoria",
        "area",
        "creado_por",
        "agente_asignado",
        "resuelto_por",
    )
    readonly_fields = ("creado",)
    fieldsets = (
        ("Ticket", {"fields": ("titulo", "descripcion", "estado", "impacto")}),
        ("Clasificación", {"fields": ("categoria", "area")}),
        ("Asignación", {"fields": ("creado_por", "agente_asignado", "resuelto_por")}),
        ("Metadatos", {"fields": ("creado",), "classes": ("collapse",)}),
    )
    inlines = (ComentarioInline, HistorialEstadoInline)
    actions = (
        marcar_en_progreso,
        marcar_completado,
        reabrir_tickets,
        asignarme_tickets,
        asignarme_siguiente_fifo,
        exportar_csv,
    )
    save_on_top = True
    list_per_page = 25
    ordering = ("-creado",)

    def save_model(self, request, obj, form, change):
        estado_anterior = None
        if change:
            estado_anterior = (
                Ticket.objects.filter(pk=obj.pk)
                .values_list("estado", flat=True)
                .first()
            )
        super().save_model(request, obj, form, change)
        registrar_cambio_estado(obj, estado_anterior, request.user)

    @admin.display(description="Estado", ordering="estado")
    def estado_badge(self, obj):
        clases = {
            "abierto": "adm-status-abierto",
            "en_progreso": "adm-status-en-progreso",
            "completado": "adm-status-completado",
        }
        return format_html(
            '<span class="adm-status {}">{}</span>',
            clases.get(obj.estado, ""),
            obj.get_estado_display(),
        )

    @admin.display(description="Prioridad", ordering="impacto")
    def prioridad_display(self, obj):
        return obj.prioridad()

    @admin.display(description="Días abierto", ordering="creado")
    def dias_abierto(self, obj):
        return max(0, (timezone.now() - obj.creado).days)

    @admin.display(description="Agente", ordering="agente_asignado__username")
    def agente_display(self, obj):
        if obj.agente_asignado_id:
            return obj.agente_asignado
        return format_html(
            '<span class="adm-status-sin-asignar">{}</span>',
            "Sin asignar",
        )


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email")
    search_fields = ("nombre", "email")
    ordering = ("nombre",)
    list_per_page = 30


@admin.register(Articulo)
class ArticuloAdmin(admin.ModelAdmin):
    list_display = ("titulo",)
    search_fields = ("titulo", "contenido")
    ordering = ("titulo",)
    list_per_page = 30


@admin.register(Comentario)
class ComentarioAdmin(admin.ModelAdmin):
    list_display = ("ticket", "autor", "fecha")
    list_filter = ("fecha",)
    search_fields = ("texto", "autor", "ticket__titulo")
    list_select_related = ("ticket",)
    autocomplete_fields = ("ticket",)
    readonly_fields = ("fecha",)
    date_hierarchy = "fecha"
    ordering = ("-fecha",)
    list_per_page = 30


@admin.register(HistorialEstado)
class HistorialEstadoAdmin(admin.ModelAdmin):
    list_display = ("ticket", "estado_anterior", "estado_nuevo", "usuario", "fecha")
    list_filter = ("estado_nuevo", "fecha")
    search_fields = ("ticket__titulo", "usuario__username")
    list_select_related = ("ticket", "usuario")
    readonly_fields = ("ticket", "estado_anterior", "estado_nuevo", "usuario", "fecha")
    date_hierarchy = "fecha"
    ordering = ("-fecha",)
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
