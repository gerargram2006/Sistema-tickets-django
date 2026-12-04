from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def migrar_asignaciones(apps, schema_editor):
    Ticket = apps.get_model("tickets", "Ticket")
    Usuario = apps.get_model("tickets", "Usuario")
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))

    usuarios = {usuario.pk: usuario for usuario in Usuario.objects.all()}
    for ticket in Ticket.objects.exclude(agente_asignado__isnull=True):
        legado = usuarios.get(ticket.agente_asignado_id)
        if legado is None:
            continue

        user = None
        if legado.nombre:
            user = User.objects.filter(username__iexact=legado.nombre).first()
            if user is None:
                user = User.objects.filter(first_name__iexact=legado.nombre).first()
        if user is None and legado.email:
            user = User.objects.filter(email__iexact=legado.email).first()

        if user is not None:
            ticket.agente_asignado_usuario_id = user.pk
            ticket.save(update_fields=["agente_asignado_usuario"])


class Migration(migrations.Migration):
    dependencies = [
        ("tickets", "0016_ticket_ticket_estado_valido_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="ticket",
            name="agente_asignado_usuario",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="tickets_asignados",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(migrar_asignaciones, migrations.RunPython.noop),
        migrations.RemoveField(model_name="ticket", name="agente_asignado"),
        migrations.RenameField(
            model_name="ticket",
            old_name="agente_asignado_usuario",
            new_name="agente_asignado",
        ),
    ]
