"""Operaciones compartidas entre las vistas del portal y el admin."""

from .estructura import Cola
from .models import HistorialEstado, Ticket


def registrar_cambio_estado(ticket, estado_anterior, usuario=None):
    """Guarda un cambio de estado para el historial y la pila de deshacer."""
    if estado_anterior == ticket.estado:
        return None
    return HistorialEstado.objects.create(
        ticket=ticket,
        estado_anterior=estado_anterior or "",
        estado_nuevo=ticket.estado,
        usuario=usuario,
    )


def asignar_siguiente_ticket_fifo(agente):
    """Asigna el ticket abierto más antiguo sin agente usando una cola FIFO."""
    pendientes = (
        Ticket.objects.filter(estado="abierto", agente_asignado__isnull=True)
        .order_by("creado", "id")
    )
    cola = Cola()
    for ticket in pendientes:
        cola.enqueue(ticket)

    ticket = cola.dequeue()
    if ticket is None:
        return None

    estado_anterior = ticket.estado
    ticket.agente_asignado = agente
    ticket.estado = "en_progreso"
    ticket.save(update_fields=["agente_asignado", "estado"])
    registrar_cambio_estado(ticket, estado_anterior, agente)
    return ticket
