from django.contrib import admin
from .models import Ticket, Usuario, Articulo, Categoria, Comentario, Area

admin.site.site_header = "Soporte · Panel de Administración"
admin.site.site_title = "Administración · Soporte"
admin.site.index_title = "Gestión del Sistema de Tickets"


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "total_derivaciones")
    search_fields = ("nombre",)
    filter_horizontal = ("deriva_a",)

    @admin.display(description="Deriva a")
    def total_derivaciones(self, obj):
        destinos = [a.nombre for a in obj.deriva_a.all()]
        return ", ".join(destinos) if destinos else "—"


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "peso", "padre")
    list_filter = ("peso", "padre")
    search_fields = ("nombre",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "titulo",
        "estado",
        "impacto",
        "categoria",
        "area",
        "creado_por",
        "agente_asignado",
        "resuelto_por",
        "creado",
    )
    list_display_links = ("id", "titulo")
    list_filter = ("estado", "impacto", "categoria", "area")
    search_fields = ("titulo", "descripcion")
    date_hierarchy = "creado"


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email")
    search_fields = ("nombre", "email")


@admin.register(Articulo)
class ArticuloAdmin(admin.ModelAdmin):
    list_display = ("titulo",)
    search_fields = ("titulo", "contenido")


@admin.register(Comentario)
class ComentarioAdmin(admin.ModelAdmin):
    list_display = ("ticket", "autor", "fecha")
    list_filter = ("fecha",)
    search_fields = ("texto", "autor")
