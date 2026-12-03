from django import forms
from .models import Ticket, Usuario, Area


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
        self.fields["agente_asignado"].queryset = Usuario.objects.order_by("nombre")
        self.fields["agente_asignado"].empty_label = "Sin asignar"
        self.fields["area"].queryset = Area.objects.order_by("nombre")
        self.fields["area"].required = False
        self.fields["area"].empty_label = "Sin área"
        if not es_agente:
            self.fields.pop("estado", None)
            self.fields.pop("agente_asignado", None)
            self.fields.pop("area", None)

    def clean_impacto(self):
        impacto = self.cleaned_data.get("impacto") or 1
        if impacto < 1 or impacto > 5:
            raise forms.ValidationError("El impacto debe estar entre 1 y 5.")
        return impacto

    def clean_estado(self):
        return self.cleaned_data.get("estado") or "abierto"
