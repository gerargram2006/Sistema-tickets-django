from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction

from tickets.models import Area, Articulo, Categoria


CATEGORIAS = [
    ("Hardware", 3, None),
    ("Software", 3, None),
    ("Red e Internet", 4, None),
    ("Acceso y cuentas", 2, None),
    ("Correo electrónico", 2, None),
    ("Otros", 1, None),
    ("Impresoras", 1, "Hardware"),
    ("Monitores", 1, "Hardware"),
    ("Sistema operativo", 1, "Software"),
    ("Aplicaciones", 1, "Software"),
    ("Conexión Wi-Fi", 1, "Red e Internet"),
    ("VPN", 1, "Red e Internet"),
]

AREAS = {
    "Mesa de ayuda": ["Redes", "Hardware", "Software"],
    "Redes": ["Seguridad"],
    "Hardware": ["Mesa de ayuda"],
    "Software": ["Seguridad", "Mesa de ayuda"],
    "Seguridad": [],
}

ARTICULOS = [
    (
        "Cómo reportar un ticket correctamente",
        "Describe el problema con el mayor detalle posible: qué esperabas que ocurriera, "
        "qué ocurrió realmente y los pasos para reproducirlo. Adjunta el número de ticket "
        "cuando consultes el avance.",
    ),
    (
        "Estados de un ticket explicados",
        "Abierto: el ticket fue registrado y espera atención. En progreso: un agente ya lo "
        "está revisando. Completado: la solución fue aplicada y el ticket queda cerrado.",
    ),
    (
        "Guía de solución de problemas de red",
        "Verifica el cable o la conexión Wi-Fi, reinicia el adaptador de red y prueba con "
        "otro equipo. Si el problema continúa, registra un ticket en la categoría Red e Internet.",
    ),
    (
        "Recuperación de acceso a la cuenta",
        "Confirma tu usuario y correo registrado. Si no recuerdas la contraseña, solicita el "
        "restablecimiento desde el inicio de sesión o contacta a la mesa de ayuda.",
    ),
    (
        "Mantenimiento preventivo de equipos",
        "Limpia el polvo del equipo, revisa la ventilación y mantén actualizado el sistema "
        "operativo y el antivirus. Reporta cualquier ruido o calentamiento anormal.",
    ),
]


class Command(BaseCommand):
    help = "Carga grupos, categorías, áreas, derivaciones y artículos de ejemplo."

    @transaction.atomic
    def handle(self, *args, **options):
        for nombre in ("Cliente", "Agente"):
            Group.objects.get_or_create(name=nombre)

        creadas = 0
        for nombre, peso, padre_nombre in CATEGORIAS:
            padre = Categoria.objects.filter(nombre=padre_nombre).first() if padre_nombre else None
            categoria, nueva = Categoria.objects.get_or_create(
                nombre=nombre, defaults={"peso": peso, "padre": padre}
            )
            if nueva:
                creadas += 1
            elif categoria.padre_id is None and padre is not None:
                categoria.padre = padre
                categoria.save(update_fields=["padre"])

        areas = {}
        for nombre in AREAS:
            area, _ = Area.objects.get_or_create(nombre=nombre)
            areas[nombre] = area
        for origen, destinos in AREAS.items():
            for destino in destinos:
                areas[origen].deriva_a.add(areas[destino])

        articulos_creados = 0
        for titulo, contenido in ARTICULOS:
            _, nueva = Articulo.objects.get_or_create(
                titulo=titulo, defaults={"contenido": contenido}
            )
            if nueva:
                articulos_creados += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Datos de ejemplo listos: "
                f"{creadas} categorías nuevas, {len(AREAS)} áreas, "
                f"{articulos_creados} artículos nuevos."
            )
        )
