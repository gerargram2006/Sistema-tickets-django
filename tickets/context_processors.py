from django.conf import settings

from .models import Categoria
from .estructuras.arbol_categorias import construir_arbol


def menu_categorias(request):
    return {"menu_categorias": construir_arbol(Categoria.objects.all())}


def rol_usuario(request):
    user = getattr(request, "user", None)
    es_agente = bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.groups.filter(name="Agente").exists())
    )
    return {
        "es_agente_global": es_agente,
        "support_email": getattr(settings, "SUPPORT_EMAIL", "soporte@mesadetickets.pe"),
    }