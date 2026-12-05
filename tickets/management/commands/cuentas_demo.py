import secrets
import string

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction


def _generar_clave_segura():
    """Genera una clave aleatoria de 16 caracteres compatible con la política de complejidad."""
    mayus = string.ascii_uppercase
    minus = string.ascii_lowercase
    digitos = string.digits
    simbolos = "!@#$%&*-_"
    todos = mayus + minus + digitos + simbolos
    caracteres = [
        secrets.choice(mayus),
        secrets.choice(minus),
        secrets.choice(digitos),
        secrets.choice(simbolos),
    ] + [secrets.choice(todos) for _ in range(12)]
    secrets.SystemRandom().shuffle(caracteres)
    return "".join(caracteres)


class Command(BaseCommand):
    help = "Crea o actualiza cuentas de evaluación para Admin, Agente y Cliente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            type=str,
            default="",
            help="Contraseña común opcional (si se omite, genera una clave segura por cuenta).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        grupo_agente, _ = Group.objects.get_or_create(name="Agente")
        grupo_cliente, _ = Group.objects.get_or_create(name="Cliente")
        clave_comun = (options.get("password") or "").strip()

        definiciones = [
            {
                "username": "profe_admin",
                "email": "profe.admin@mesadetickets.pe",
                "first_name": "Profesor",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
                "grupo": None,
                "rol": "Administrador (Superusuario)",
            },
            {
                "username": "profe_agente",
                "email": "profe.agente@mesadetickets.pe",
                "first_name": "Profesor",
                "last_name": "Agente",
                "is_staff": True,
                "is_superuser": False,
                "grupo": grupo_agente,
                "rol": "Agente",
            },
            {
                "username": "profe_cliente",
                "email": "profe.cliente@mesadetickets.pe",
                "first_name": "Profesor",
                "last_name": "Cliente",
                "is_staff": False,
                "is_superuser": False,
                "grupo": grupo_cliente,
                "rol": "Cliente",
            },
        ]

        self.stdout.write(self.style.SUCCESS("Cuentas de evaluación listas:"))
        for item in definiciones:
            clave = clave_comun or _generar_clave_segura()
            user, _ = User.objects.get_or_create(username=item["username"])
            user.email = item["email"]
            user.first_name = item["first_name"]
            user.last_name = item["last_name"]
            user.is_staff = item["is_staff"]
            user.is_superuser = item["is_superuser"]
            user.is_active = True
            user.set_password(clave)
            user.save()
            user.groups.clear()
            if item["grupo"] is not None:
                user.groups.add(item["grupo"])
            self.stdout.write(
                f" - {item['rol']}: usuario={item['username']} | contraseña={clave}"
            )
