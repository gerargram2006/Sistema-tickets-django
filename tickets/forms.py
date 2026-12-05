from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q

from .models import Area, Comentario, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["titulo", "descripcion", "categoria", "impacto", "estado", "agente_asignado", "area"]
        labels = {
            "categoria": "Categoría",
            "impacto": "Impacto (1-5)",
            "agente_asignado": "Agente encargado",
            "area": "Área",
        }

    def __init__(self, *args, es_agente=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["impacto"].required = False
        self.fields["impacto"].initial = 1
        self.fields["impacto"].widget.attrs.update({"min": 1, "max": 5})
        self.fields["estado"].required = False
        self.fields["estado"].initial = "abierto"
        self.fields["agente_asignado"].queryset = (
            User.objects.filter(Q(groups__name="Agente") | Q(is_superuser=True))
            .distinct()
            .order_by("username")
        )
        self.fields["agente_asignado"].empty_label = "Sin asignar"
        self.fields["area"].queryset = Area.objects.order_by("nombre")
        self.fields["area"].required = False
        self.fields["area"].empty_label = "Sin área"
        if not es_agente:
            self.fields.pop("estado", None)
            self.fields.pop("agente_asignado", None)
            self.fields.pop("area", None)

        self.fields["titulo"].widget.attrs.update({
            "placeholder": "Ej. Error al iniciar sesión en el portal",
        })
        self.fields["descripcion"].widget.attrs.update({
            "rows": 4,
            "placeholder": "Describe el problema, pasos para reproducirlo y cualquier detalle útil...",
        })
        for field in self.fields.values():
            widget = field.widget
            css_class = "form-select" if isinstance(widget, forms.Select) else "form-control"
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {css_class}".strip()

    def clean_titulo(self):
        titulo = (self.cleaned_data.get("titulo") or "").strip()
        if len(titulo) < 5:
            raise forms.ValidationError("El título debe tener al menos 5 caracteres.")
        return titulo

    def clean_descripcion(self):
        descripcion = (self.cleaned_data.get("descripcion") or "").strip()
        if len(descripcion) < 10:
            raise forms.ValidationError("La descripción debe tener al menos 10 caracteres.")
        return descripcion

    def clean_impacto(self):
        impacto = self.cleaned_data.get("impacto")
        if impacto is None:
            return 1
        if impacto < 1 or impacto > 5:
            raise forms.ValidationError("El impacto debe estar entre 1 y 5.")
        return impacto

    def clean_estado(self):
        return self.cleaned_data.get("estado") or "abierto"


class ComentarioForm(forms.ModelForm):
    class Meta:
        model = Comentario
        fields = ["texto"]
        labels = {"texto": "Nuevo comentario"}
        widgets = {
            "texto": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Escribe una actualización o pregunta sobre este ticket...",
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["texto"].widget.attrs.update({"class": "form-control"})

    def clean_texto(self):
        texto = (self.cleaned_data.get("texto") or "").strip()
        if len(texto) < 3:
            raise forms.ValidationError("El comentario debe tener al menos 3 caracteres.")
        return texto


class RegistroClienteForm(UserCreationForm):
    DOMINIO_PERMITIDO = "@mesadetickets.pe"

    email = forms.EmailField(
        required=False,
        label="Correo electrónico corporativo",
        help_text="Solo se permiten correos con el dominio @mesadetickets.pe (ej. nombre@mesadetickets.pe).",
    )
    aceptar_terminos = forms.BooleanField(
        required=False,
        label="Acepto los Términos y Condiciones y la Política de Privacidad",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update({
            "placeholder": "Ej. nombre@mesadetickets.pe",
            "autocomplete": "email",
        })
        for name, field in self.fields.items():
            css_class = "form-check-input" if name == "aceptar_terminos" else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} {css_class}".strip()

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        es_web = self.data.get("terminos_form") == "1"
        if es_web:
            if not email:
                raise forms.ValidationError(
                    f"Ingresa un correo corporativo terminado en {self.DOMINIO_PERMITIDO}."
                )
            if not email.endswith(self.DOMINIO_PERMITIDO):
                raise forms.ValidationError(
                    f"Solo se permiten correos con el dominio {self.DOMINIO_PERMITIDO}."
                )
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta registrada con ese correo electrónico.")
        return email

    def clean(self):
        cleaned = super().clean()
        if self.data.get("terminos_form") == "1" and not cleaned.get("aceptar_terminos"):
            self.add_error(
                "aceptar_terminos",
                "Debes aceptar los Términos y Condiciones para crear tu cuenta.",
            )
        return cleaned
