from django.db import migrations


def normalizar(apps, schema_editor):
    Ticket = apps.get_model("tickets", "Ticket")
    estados_validos = ["abierto", "en_progreso", "completado"]
    Ticket.objects.exclude(estado__in=estados_validos).update(estado="completado")
    Ticket.objects.filter(impacto__lt=1).update(impacto=1)
    Ticket.objects.filter(impacto__gt=5).update(impacto=5)


class Migration(migrations.Migration):
    dependencies = [
        ("tickets", "0014_area_ticket_area"),
    ]

    operations = [
        migrations.RunPython(normalizar, migrations.RunPython.noop),
    ]
