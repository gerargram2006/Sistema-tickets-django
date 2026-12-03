from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Ticket
from .estructuras.cola_prioridad import cola_urgentes, primeros


class UrgentesAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            n = int(request.GET.get("n", 5))
            n = max(1, min(n, 50))
        except (TypeError, ValueError):
            n = 5

        es_agente = request.user.groups.filter(name="Agente").exists() or request.user.is_superuser
        abiertos = Ticket.objects.filter(estado__iexact="abierto").select_related("categoria")
        if not es_agente:
            abiertos = abiertos.filter(creado_por=request.user)

        cola = cola_urgentes(abiertos)
        return Response(primeros(cola, n))