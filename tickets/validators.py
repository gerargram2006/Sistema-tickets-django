import re

from django.core.exceptions import ValidationError


class ComplejidadPasswordValidator:
    """Exige mayúscula, minúscula, número y símbolo en las contraseñas."""

    def validate(self, password, user=None):
        errores = []
        if not re.search(r"[A-ZÁÉÍÓÚÑ]", password):
            errores.append("al menos una letra mayúscula")
        if not re.search(r"[a-záéíóúñ]", password):
            errores.append("al menos una letra minúscula")
        if not re.search(r"\d", password):
            errores.append("al menos un número")
        if not re.search(r"[^A-Za-zÁÉÍÓÚáéíóúÑñ\d\s]", password):
            errores.append("al menos un símbolo (por ejemplo ! @ # $ % _ -)")

        if errores:
            raise ValidationError(
                "La contraseña debe contener " + ", ".join(errores) + ".",
                code="password_no_complex",
            )

    def get_help_text(self):
        return (
            "Tu contraseña debe incluir al menos una mayúscula, una minúscula, "
            "un número y un símbolo especial."
        )
