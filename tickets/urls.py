from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_tickets, name='lista_tickets'),
    path('tickets/todos/', views.TicketListView.as_view(), name='tickets_todos'),
    path('tickets/buscar/', views.buscar_ticket_bst, name='buscar_ticket_bst'),
    path('tickets/siguiente/', views.tomar_siguiente_ticket, name='tomar_siguiente_ticket'),
    path('<int:ticket_id>/', views.detalle_ticket, name='detalle_ticket'),
    path('nuevo/', views.crear_ticket_form, name='crear_ticket_form'),
    path('<int:ticket_id>/editar/', views.editar_ticket_form, name='editar_ticket_form'),
    path('<int:ticket_id>/accion-rapida/', views.accion_rapida_ticket, name='accion_rapida_ticket'),
    path('<int:ticket_id>/deshacer-estado/', views.deshacer_ultimo_estado, name='deshacer_ultimo_estado'),
    path("tablero/", views.tablero, name="tablero"),
    path("areas/red/", views.red_areas, name="red_areas"),
    path("areas/ruta/", views.ruta_areas, name="ruta_areas"),
    path("articulos/", views.articulos, name="articulos"),
]
