from django import template
from django.contrib.auth import get_user_model
from tickets.models import Area, Articulo, Categoria, Ticket

register = template.Library()


@register.inclusion_tag("tickets/_nodo_menu.html")
def nodo_menu(nodo):
    return {"nodo": nodo}


@register.simple_tag
def get_admin_stats():
    User = get_user_model()
    return {
        "tickets_total": Ticket.objects.count(),
        "tickets_abiertos": Ticket.objects.filter(estado="abierto").count(),
        "tickets_progreso": Ticket.objects.filter(estado="en_progreso").count(),
        "tickets_completados": Ticket.objects.filter(estado="completado").count(),
        "usuarios": User.objects.count(),
        "areas": Area.objects.count(),
        "categorias": Categoria.objects.count(),
        "articulos": Articulo.objects.count(),
    }
