from datetime import timedelta

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from .forms import TicketForm
from .models import Area, Articulo, Categoria, Comentario, Ticket
from .estructuras.red import red_de_areas, ruta_mas_corta
from .estructuras.arbol_bst import (
    construir_balanceado,
    a_lista,
    altura,
    contar_pasos,
)

from django.contrib.auth.models import User
from tickets.estructuras.cola_prioridad import MinHeap, primeros
from tickets.estructuras.ranking import heap_sort


class ArbolBalanceadoTest(SimpleTestCase):
    def setUp(self):
        self.datos = []
        for i in range(1, 101):
            self.datos.append((i, "Ticket " + str(i)))
        self.raiz = construir_balanceado(self.datos)

    def test_altura_balanceada(self):
        self.assertLessEqual(altura(self.raiz), 7)

    def test_inorden_sale_ordenado(self):
        salida = []
        a_lista(self.raiz, salida)
        self.assertEqual(salida, self.datos)

    def test_lista_vacia(self):
        self.assertIsNone(construir_balanceado([]))


class ListaTicketsTest(TestCase):
    def test_pide_iniciar_sesion(self):
        respuesta = self.client.get("/tickets/todos/")
        self.assertEqual(respuesta.status_code, 302)


class BusquedaTest(SimpleTestCase):
    def test_busqueda_rapida(self):
        datos = [(i, "Ticket " + str(i)) for i in range(1, 101)]
        raiz = construir_balanceado(datos)
        pasos = contar_pasos(raiz, 100)
        self.assertLessEqual(pasos, 7)


class RedAreasTest(TestCase):
    def test_red_es_dirigida(self):
        mesa = Area.objects.create(nombre="Mesa de ayuda")
        redes = Area.objects.create(nombre="Redes")
        mesa.deriva_a.add(redes)
        red = red_de_areas(Area.objects.order_by("nombre"))
        self.assertEqual(red.vecinos("Mesa de ayuda"), ["Redes"])
        self.assertEqual(red.vecinos("Redes"), [])

    def test_area_sin_derivaciones(self):
        seguridad = Area.objects.create(nombre="Seguridad")
        red = red_de_areas(Area.objects.order_by("nombre"))
        self.assertEqual(red.grado("Seguridad"), 0)
        self.assertEqual(red.grado_entrada("Seguridad"), 0)


class ColaUrgentesTest(TestCase):
    def test_extrae_primero_el_mas_urgente(self):
        cola = MinHeap()
        cola.insertar((-3, 1, "normal"))
        cola.insertar((-9, 2, "urgente"))
        cola.insertar((-5, 3, "media"))
        self.assertEqual(primeros(cola, 1)[0]["titulo"], "urgente")

    def test_empate_sale_el_mas_antiguo(self):
        cola = MinHeap()
        cola.insertar((-5, 8, "nuevo"))
        cola.insertar((-5, 2, "antiguo"))
        self.assertEqual(primeros(cola, 1)[0]["id"], 2)

    def test_orden_completo(self):
        cola = MinHeap()
        for i, p in enumerate([4, 9, 1, 7, 9, 2], start=1):
            cola.insertar((-p, i, f"ticket {i}"))
        prioridades = [t["prioridad"] for t in primeros(cola, 10)]
        self.assertEqual(prioridades, sorted(prioridades, reverse=True))

    def test_cola_vacia(self):
        self.assertEqual(primeros(MinHeap(), 3), [])


class UrgentesAPITest(TestCase):
    def test_sin_sesion_da_403(self):
        respuesta = self.client.get("/api/tickets/urgentes/")
        self.assertEqual(respuesta.status_code, 403)

    def test_con_sesion_da_200(self):
        User.objects.create_user("agente_test", password="clave12345")
        self.client.login(username="agente_test", password="clave12345")
        respuesta = self.client.get("/api/tickets/urgentes/?n=3")
        self.assertEqual(respuesta.status_code, 200)

class RankingTest(TestCase):
    def test_heap_sort_coincide_con_sorted(self):
        datos = [(3, "ana"), (7, "beto"), (3, "luis"), (1, "carla"), (7, "zoe")]
        self.assertEqual(heap_sort(datos), sorted(datos, reverse=True))

    def test_tablero_pide_login(self):
        respuesta = self.client.get("/tablero/")
        self.assertEqual(respuesta.status_code, 302)


class RutaAreasTest(TestCase):
    def test_ruta_con_escala(self):
        mesa = Area.objects.create(nombre="Mesa de ayuda")
        redes = Area.objects.create(nombre="Redes")
        seguridad = Area.objects.create(nombre="Seguridad")
        mesa.deriva_a.add(redes)
        redes.deriva_a.add(seguridad)
        red = red_de_areas(Area.objects.order_by("nombre"))
        self.assertEqual(ruta_mas_corta(red, "Mesa de ayuda", "Seguridad"),
                         ["Mesa de ayuda", "Redes", "Seguridad"])

    def test_sin_ruta_de_vuelta(self):
        mesa = Area.objects.create(nombre="Mesa de ayuda")
        redes = Area.objects.create(nombre="Redes")
        mesa.deriva_a.add(redes)
        red = red_de_areas(Area.objects.order_by("nombre"))
        self.assertEqual(ruta_mas_corta(red, "Redes", "Mesa de ayuda"), [])


class LoginUXAndViewsTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.user = User.objects.create_user("usuario_ui", password="ClaveValida123!")

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

    def test_login_muestra_favicon_y_feedback_dinamico_en_error(self):
        resp_get = self.client.get("/cuentas/login/")
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, "favicon.svg")

        resp_fail = self.client.post(
            "/cuentas/login/",
            {"username": "usuario_ui", "password": "incorrecta"},
        )
        self.assertEqual(resp_fail.status_code, 200)
        self.assertContains(resp_fail, "has-error")
        self.assertContains(resp_fail, "Te quedan 4 de 5 intentos")

    def test_login_bloquea_tras_cinco_intentos_fallidos(self):
        for _ in range(5):
            resp = self.client.post(
                "/cuentas/login/",
                {"username": "usuario_ui", "password": "mal"},
            )
            self.assertEqual(resp.status_code, 200)

        resp_locked = self.client.post(
            "/cuentas/login/",
            {"username": "usuario_ui", "password": "mal"},
        )
        self.assertEqual(resp_locked.status_code, 429)
        self.assertContains(resp_locked, "Demasiados intentos fallidos", status_code=429)

    def test_vistas_principales_renderizan_con_favicon_y_navegacion(self):
        self.client.force_login(self.user)
        for ruta in ("/", "/tickets/todos/", "/tablero/", "/areas/red/", "/areas/ruta/", "/nuevo/"):
            resp = self.client.get(ruta)
            self.assertEqual(resp.status_code, 200, f"Falló la ruta {ruta}")
            self.assertContains(resp, "favicon.svg")
            self.assertContains(resp, "/areas/ruta/")


class SecurityHardeningTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.cliente = User.objects.create_user("cliente_sec", password="ClaveSegura123!")

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

    def test_api_rechaza_basic_auth(self):
        import base64
        cred = base64.b64encode(b"cliente_sec:ClaveSegura123!").decode()
        resp = self.client.get(
            "/api/tickets/urgentes/",
            HTTP_AUTHORIZATION=f"Basic {cred}",
        )
        self.assertEqual(resp.status_code, 403)

    def test_password_reset_no_expuesto(self):
        resp = self.client.get("/cuentas/password_reset/")
        self.assertEqual(resp.status_code, 404)

    def test_admin_login_protegido_con_rate_limit_y_retry_after(self):
        for _ in range(5):
            resp = self.client.post(
                "/admin/login/",
                {"username": "cliente_sec", "password": "mal"},
            )
            self.assertEqual(resp.status_code, 200)

        resp_locked = self.client.post(
            "/admin/login/",
            {"username": "cliente_sec", "password": "mal"},
        )
        self.assertEqual(resp_locked.status_code, 429)
        self.assertIn("Retry-After", resp_locked)

    def test_cliente_no_puede_editar_ticket_completado(self):
        from .models import Ticket
        ticket = Ticket.objects.create(
            titulo="Ticket cerrado",
            descripcion="Ya atendido",
            estado="completado",
            creado_por=self.cliente,
        )
        self.client.force_login(self.cliente)
        resp = self.client.get(f"/{ticket.id}/editar/")
        self.assertEqual(resp.status_code, 403)
        ticket.refresh_from_db()
        self.assertIsNone(ticket.resuelto_por)

class ValidacionesFormularioTest(TestCase):
    def test_titulo_corto_se_rechaza(self):
        form = TicketForm({
            "titulo": "Hola",
            "descripcion": "Descripción suficientemente larga para el ticket.",
            "impacto": "3",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("titulo", form.errors)

    def test_descripcion_corta_se_rechaza(self):
        form = TicketForm({
            "titulo": "Error al iniciar sesión",
            "descripcion": "corto",
            "impacto": "3",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("descripcion", form.errors)

    def test_limpia_espacios_del_titulo_y_descripcion(self):
        form = TicketForm({
            "titulo": "  Error de acceso  ",
            "descripcion": "  No puedo ingresar al portal con mi usuario.  ",
            "impacto": "3",
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["titulo"], "Error de acceso")
        self.assertEqual(
            form.cleaned_data["descripcion"],
            "No puedo ingresar al portal con mi usuario.",
        )


class IntegracionEstructurasTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("usuario_estructuras", password="ClaveSegura123!")
        self.client.force_login(self.user)

    def test_lista_muestra_cola_de_prioridad(self):
        categoria = Categoria.objects.create(nombre="Red crítica", peso=5)
        Ticket.objects.create(
            titulo="Caída total de la red",
            descripcion="La sede principal no tiene conectividad.",
            impacto=5,
            categoria=categoria,
            creado=timezone.now() - timedelta(days=3),
            creado_por=self.user,
        )
        respuesta = self.client.get("/")
        self.assertContains(respuesta, "Atención prioritaria")
        self.assertContains(respuesta, "Caída total de la red")

    def test_busqueda_de_articulos_usa_comparaciones(self):
        Articulo.objects.create(
            titulo="Estados de un ticket explicados",
            contenido="Abierto, en progreso y completado.",
        )
        respuesta = self.client.get("/articulos/", {"q": "Estados de un ticket explicados"})
        self.assertContains(respuesta, "Abierto, en progreso y completado.")
        self.assertContains(respuesta, "comparaciones")

    def test_ruta_rechaza_areas_fuera_de_la_red(self):
        Area.objects.create(nombre="Mesa de ayuda")
        respuesta = self.client.get(
            "/areas/ruta/", {"desde": "Área inexistente", "hasta": "Otra área"}
        )
        self.assertContains(respuesta, "Selecciona áreas válidas")

    def test_detalle_oculta_edicion_de_ticket_completado(self):
        ticket = Ticket.objects.create(
            titulo="Ticket finalizado",
            descripcion="La solicitud ya fue atendida por completo.",
            estado="completado",
            creado_por=self.user,
        )
        respuesta = self.client.get(f"/{ticket.id}/")
        self.assertNotContains(respuesta, "Editar ticket")
        self.assertContains(respuesta, "Ticket completado")


class RestriccionesModeloTest(TestCase):
    def test_estado_invalido_no_se_guarda(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Ticket.objects.create(
                    titulo="Estado inválido",
                    descripcion="Este ticket usa un estado fuera del catálogo.",
                    estado="Resuelto",
                )

    def test_impacto_fuera_de_rango_no_se_guarda(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Ticket.objects.create(
                    titulo="Impacto inválido",
                    descripcion="Este ticket usa un impacto fuera del rango permitido.",
                    impacto=9,
                )


class DatosDemoCommandTest(TestCase):
    def test_comando_es_idempotente(self):
        from io import StringIO

        call_command("datos_demo", stdout=StringIO())
        call_command("datos_demo", stdout=StringIO())
        self.assertTrue(Group.objects.filter(name="Cliente").exists())
        self.assertTrue(Area.objects.filter(nombre="Mesa de ayuda").exists())
        self.assertGreaterEqual(Articulo.objects.count(), 5)


class AgenteAsignadoTest(TestCase):
    def setUp(self):
        self.grupo_agente = Group.objects.create(name="Agente")
        self.agente = User.objects.create_user("agente_asignado", password="ClaveSegura123!")
        self.agente.groups.add(self.grupo_agente)
        self.cliente = User.objects.create_user("cliente_asignado", password="ClaveSegura123!")

    def test_formulario_solo_ofrece_agentes_reales(self):
        form = TicketForm(es_agente=True)
        ids = set(form.fields["agente_asignado"].queryset.values_list("id", flat=True))
        self.assertIn(self.agente.id, ids)
        self.assertNotIn(self.cliente.id, ids)

    def test_asignacion_guarda_usuario_de_django(self):
        self.client.force_login(self.agente)
        respuesta = self.client.post("/nuevo/", {
            "titulo": "Asignación de agente",
            "descripcion": "El ticket debe quedar asignado al agente autenticado.",
            "impacto": "3",
            "estado": "abierto",
            "agente_asignado": self.agente.id,
            "categoria": "",
            "area": "",
        })
        self.assertEqual(respuesta.status_code, 302)
        ticket = Ticket.objects.get(titulo="Asignación de agente")
        self.assertEqual(ticket.agente_asignado, self.agente)

    def test_completar_asigna_agente_y_resuelto(self):
        ticket = Ticket.objects.create(
            titulo="Ticket para completar",
            descripcion="El agente lo completará desde el formulario.",
            creado_por=self.cliente,
        )
        self.client.force_login(self.agente)
        respuesta = self.client.post(f"/{ticket.id}/editar/", {
            "titulo": ticket.titulo,
            "descripcion": ticket.descripcion,
            "impacto": "2",
            "estado": "completado",
            "agente_asignado": "",
            "categoria": "",
            "area": "",
        })
        self.assertEqual(respuesta.status_code, 302)
        ticket.refresh_from_db()
        self.assertEqual(ticket.agente_asignado, self.agente)
        self.assertEqual(ticket.resuelto_por, self.agente)


class ComentariosTest(TestCase):
    def setUp(self):
        grupo_agente = Group.objects.create(name="Agente")
        self.agente = User.objects.create_user("agente_comentarios", password="ClaveSegura123!")
        self.agente.groups.add(grupo_agente)
        self.cliente = User.objects.create_user("cliente_comentarios", password="ClaveSegura123!")
        self.ticket = Ticket.objects.create(
            titulo="Ticket con comentarios",
            descripcion="Ticket de prueba para agregar comentarios desde la interfaz.",
            creado_por=self.cliente,
        )

    def test_cliente_comenta_su_ticket(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.post(
            f"/{self.ticket.id}/", {"texto": "  Necesito ayuda con esto  "}
        )
        self.assertEqual(respuesta.status_code, 302)
        comentario = Comentario.objects.get(ticket=self.ticket)
        self.assertEqual(comentario.autor, "cliente_comentarios")
        self.assertEqual(comentario.texto, "Necesito ayuda con esto")

    def test_cliente_no_comenta_ticket_completado(self):
        self.ticket.estado = "completado"
        self.ticket.save(update_fields=["estado"])
        self.client.force_login(self.cliente)
        respuesta = self.client.post(f"/{self.ticket.id}/", {"texto": "Intento tardío"})
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(Comentario.objects.filter(ticket=self.ticket).exists())

    def test_agente_comenta_ticket_completado(self):
        self.ticket.estado = "completado"
        self.ticket.save(update_fields=["estado"])
        self.client.force_login(self.agente)
        respuesta = self.client.post(
            f"/{self.ticket.id}/", {"texto": "Cierre registrado por el agente."}
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(Comentario.objects.filter(ticket=self.ticket).exists())

    def test_comentario_corto_no_se_guarda(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.post(f"/{self.ticket.id}/", {"texto": "ok"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "al menos 3 caracteres")
        self.assertFalse(Comentario.objects.filter(ticket=self.ticket).exists())


class ReaperturaTicketTest(TestCase):
    def setUp(self):
        grupo = Group.objects.create(name="Agente")
        self.agente = User.objects.create_user("agente_reapertura", password="ClaveSegura123!")
        self.agente.groups.add(grupo)
        self.cliente = User.objects.create_user("cliente_reapertura", password="ClaveSegura123!")

    def test_reapertura_limpia_resuelto_por(self):
        ticket = Ticket.objects.create(
            titulo="Ticket completado",
            descripcion="Ticket que se reabrirá para verificar la limpieza.",
            estado="completado",
            creado_por=self.cliente,
            resuelto_por=self.agente,
            agente_asignado=self.agente,
        )
        self.client.force_login(self.agente)
        respuesta = self.client.post(f"/{ticket.id}/editar/", {
            "titulo": ticket.titulo,
            "descripcion": ticket.descripcion,
            "impacto": "2",
            "estado": "abierto",
            "agente_asignado": self.agente.id,
            "categoria": "",
            "area": "",
        })
        self.assertEqual(respuesta.status_code, 302)
        ticket.refresh_from_db()
        self.assertIsNone(ticket.resuelto_por)
        self.assertEqual(ticket.agente_asignado, self.agente)


class CategoriaJerarquiaTest(TestCase):
    def test_no_permite_padre_que_genera_ciclo(self):
        padre = Categoria.objects.create(nombre="Padre")
        hijo = Categoria.objects.create(nombre="Hijo", padre=padre)
        padre.padre = hijo
        with self.assertRaises(ValidationError) as contexto:
            padre.full_clean()
        self.assertIn("padre", contexto.exception.message_dict)

    def test_no_permite_ser_su_propio_padre(self):
        categoria = Categoria.objects.create(nombre="Autociclo")
        categoria.padre = categoria
        with self.assertRaises(ValidationError) as contexto:
            categoria.full_clean()
        self.assertIn("padre", contexto.exception.message_dict)


class SecurityHeadersTest(TestCase):
    def test_csp_y_permissions_policy_en_login(self):
        respuesta = self.client.get("/cuentas/login/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("frame-ancestors 'none'", respuesta["Content-Security-Policy"])
        self.assertIn("geolocation=()", respuesta["Permissions-Policy"])

    def test_sri_de_bootstrap_en_pagina_autenticada(self):
        user = User.objects.create_user("usuario_sri", password="ClaveSegura123!")
        self.client.force_login(user)
        respuesta = self.client.get("/")
        self.assertContains(respuesta, 'bootstrap.min.css" rel="stylesheet" integrity="sha384-')
        self.assertContains(respuesta, 'bootstrap.bundle.min.js" integrity="sha384-')


class AdminPanelTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin_panel", "admin@example.com", "ClaveSegura123!"
        )
        self.client.force_login(self.admin)

    def test_dashboard_y_changelists_cargan(self):
        for ruta in (
            "/admin/",
            "/admin/tickets/ticket/",
            "/admin/tickets/categoria/",
            "/admin/tickets/area/",
            "/admin/tickets/comentario/",
        ):
            respuesta = self.client.get(ruta)
            self.assertEqual(respuesta.status_code, 200, f"Falló {ruta}")

    def test_changelist_con_ticket_sin_agente(self):
        Ticket.objects.create(
            titulo="Ticket sin agente",
            descripcion="Ticket sin agente para validar el listado del admin.",
            estado="abierto",
        )
        respuesta = self.client.get("/admin/tickets/ticket/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Sin asignar")

    def test_accion_marcar_completado(self):
        ticket = Ticket.objects.create(
            titulo="Acción admin",
            descripcion="Ticket para probar acciones masivas del admin.",
            estado="abierto",
        )
        respuesta = self.client.post("/admin/tickets/ticket/", {
            "action": "marcar_completado",
            "_selected_action": [ticket.id],
        })
        self.assertEqual(respuesta.status_code, 302)
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, "completado")
        self.assertEqual(ticket.resuelto_por, self.admin)

    def test_accion_exportar_csv(self):
        ticket = Ticket.objects.create(
            titulo="Ticket CSV",
            descripcion="Ticket para exportar desde el admin a CSV.",
            estado="abierto",
        )
        respuesta = self.client.post("/admin/tickets/ticket/", {
            "action": "exportar_csv",
            "_selected_action": [ticket.id],
        })
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "text/csv")
        self.assertIn("Ticket CSV", respuesta.content.decode())


class BusquedaBSTTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("usuario_bst", password="ClaveSegura123!")
        self.otro = User.objects.create_user("otro_bst", password="ClaveSegura123!")
        self.ticket = Ticket.objects.create(
            titulo="Ticket BST propio",
            descripcion="Ticket propio para probar la búsqueda en el BST.",
            creado_por=self.user,
        )
        self.ajeno = Ticket.objects.create(
            titulo="Ticket BST ajeno",
            descripcion="Ticket de otro usuario que no debe mostrarse.",
            creado_por=self.otro,
        )

    def test_busqueda_bst_encuentra_ticket_propio(self):
        self.client.force_login(self.user)
        respuesta = self.client.get("/tickets/buscar/", {"id": self.ticket.id})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ticket BST propio")
        self.assertContains(respuesta, "comparaciones realizadas por el BST")

    def test_busqueda_bst_no_expone_tickets_ajenos(self):
        self.client.force_login(self.user)
        respuesta = self.client.get("/tickets/buscar/", {"id": self.ajeno.id})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "No existe un ticket con ID")
        self.assertNotContains(respuesta, "Ticket BST ajeno")


class HistorialEstadoTest(TestCase):
    def setUp(self):
        grupo = Group.objects.create(name="Agente")
        self.agente = User.objects.create_user(
            "agente_historial", password="ClaveSegura123!"
        )
        self.agente.groups.add(grupo)
        self.cliente = User.objects.create_user(
            "cliente_historial", password="ClaveSegura123!"
        )

    def test_crear_y_editar_registran_historial(self):
        self.client.force_login(self.cliente)
        self.client.post("/nuevo/", {
            "titulo": "Ticket con historial",
            "descripcion": "Ticket para probar el historial de estados.",
            "impacto": "2",
            "categoria": "",
        })
        ticket = Ticket.objects.get(titulo="Ticket con historial")
        self.assertEqual(ticket.historial_estados.count(), 1)
        self.assertEqual(ticket.historial_estados.first().estado_nuevo, "abierto")

        self.client.force_login(self.agente)
        self.client.post(f"/{ticket.id}/editar/", {
            "titulo": ticket.titulo,
            "descripcion": ticket.descripcion,
            "impacto": "2",
            "estado": "completado",
            "agente_asignado": "",
            "categoria": "",
            "area": "",
        })
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, "completado")
        self.assertEqual(ticket.historial_estados.count(), 2)

    def test_deshacer_ultimo_estado(self):
        ticket = Ticket.objects.create(
            titulo="Ticket para deshacer",
            descripcion="Ticket que cambiará de estado y luego se deshará.",
            creado_por=self.cliente,
        )
        self.client.force_login(self.agente)
        self.client.post(f"/{ticket.id}/editar/", {
            "titulo": ticket.titulo,
            "descripcion": ticket.descripcion,
            "impacto": "2",
            "estado": "en_progreso",
            "agente_asignado": "",
            "categoria": "",
            "area": "",
        })
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, "en_progreso")
        self.assertEqual(ticket.historial_estados.count(), 1)

        respuesta = self.client.post(f"/{ticket.id}/deshacer-estado/")
        self.assertEqual(respuesta.status_code, 302)
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, "abierto")
        self.assertEqual(ticket.historial_estados.count(), 0)


class ColaFIFOTest(TestCase):
    def setUp(self):
        grupo = Group.objects.create(name="Agente")
        self.agente = User.objects.create_user("agente_fifo", password="ClaveSegura123!")
        self.agente.groups.add(grupo)
        self.cliente = User.objects.create_user("cliente_fifo", password="ClaveSegura123!")

    def test_toma_el_ticket_mas_antiguo(self):
        antiguo = Ticket.objects.create(
            titulo="Ticket antiguo",
            descripcion="Ticket que debe salir primero de la cola FIFO.",
            creado_por=self.cliente,
            creado=timezone.now() - timedelta(days=2),
        )
        nuevo = Ticket.objects.create(
            titulo="Ticket nuevo",
            descripcion="Ticket que debe quedar en la cola para después.",
            creado_por=self.cliente,
            creado=timezone.now(),
        )
        self.client.force_login(self.agente)
        respuesta = self.client.post("/tickets/siguiente/")
        self.assertEqual(respuesta.status_code, 302)

        antiguo.refresh_from_db()
        nuevo.refresh_from_db()
        self.assertEqual(antiguo.agente_asignado, self.agente)
        self.assertEqual(antiguo.estado, "en_progreso")
        self.assertIsNone(nuevo.agente_asignado)
        self.assertEqual(antiguo.historial_estados.count(), 1)


class MejorasPrioridad1y2Tests(TestCase):
    def setUp(self):
        self.grupo_agente = Group.objects.create(name="Agente")
        self.grupo_cliente = Group.objects.create(name="Cliente")
        self.agente = User.objects.create_user("agente_m", password="ClaveSegura123!")
        self.agente.groups.add(self.grupo_agente)
        self.cliente = User.objects.create_user("cliente_m", password="ClaveSegura123!")
        self.cliente.groups.add(self.grupo_cliente)
        self.ticket = Ticket.objects.create(
            titulo="Error en factura electrónica",
            descripcion="No descarga el PDF de la factura.",
            creado_por=self.cliente,
        )

    def test_accion_rapida_agente_y_bloqueo_cliente(self):
        self.client.force_login(self.cliente)
        resp_forbidden = self.client.post(f"/{self.ticket.id}/accion-rapida/", {"accion": "tomar"})
        self.assertEqual(resp_forbidden.status_code, 403)

        self.client.force_login(self.agente)
        resp_tomar = self.client.post(f"/{self.ticket.id}/accion-rapida/", {"accion": "tomar"})
        self.assertEqual(resp_tomar.status_code, 302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.agente_asignado, self.agente)
        self.assertEqual(self.ticket.estado, "en_progreso")

        resp_comp = self.client.post(f"/{self.ticket.id}/accion-rapida/", {"accion": "completado"})
        self.assertEqual(resp_comp.status_code, 302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.estado, "completado")
        self.assertEqual(self.ticket.resuelto_por, self.agente)
        self.assertEqual(self.ticket.historial_estados.count(), 2)

    def test_busqueda_y_filtros_en_todos_tickets(self):
        otro = Ticket.objects.create(
            titulo="Solicitud de acceso VPN",
            descripcion="Necesito credenciales VPN para trabajar remoto.",
            creado_por=self.cliente,
            agente_asignado=self.agente,
            estado="en_progreso",
        )
        self.client.force_login(self.agente)
        resp = self.client.get("/tickets/todos/", {"q": "VPN", "estado": "en_progreso", "asignacion": "mios"})
        self.assertEqual(resp.status_code, 200)
        tickets = list(resp.context["tickets"])
        self.assertEqual(tickets, [otro])

    def test_sanitizacion_csv_en_admin(self):
        from .admin import _sanitizar_celda_csv
        self.assertEqual(_sanitizar_celda_csv("=CMD()"), "'=CMD()")
        self.assertEqual(_sanitizar_celda_csv("+1+1"), "'+1+1")
        self.assertEqual(_sanitizar_celda_csv("-2+3"), "'-2+3")
        self.assertEqual(_sanitizar_celda_csv("@SUM(A1)"), "'@SUM(A1)")
        self.assertEqual(_sanitizar_celda_csv("Título normal"), "Título normal")

    def test_registro_cliente_asigna_grupo_cliente_y_autentica(self):
        resp = self.client.post("/cuentas/registro/", {
            "username": "nuevo_cliente",
            "email": "nuevo@example.com",
            "password1": "ClaveMuySegura123!",
            "password2": "ClaveMuySegura123!",
        })
        self.assertEqual(resp.status_code, 302)
        user = User.objects.get(username="nuevo_cliente")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.groups.filter(name="Cliente").exists())

    def test_password_change_template_carga(self):
        self.client.force_login(self.cliente)
        resp = self.client.get("/cuentas/password_change/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Cambiar contraseña")


class AdminPanelMejorasTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser("admin_panel", "admin@example.com", "ClaveSegura123!")
        self.cliente = User.objects.create_user("cliente_panel", password="ClaveSegura123!")
        self.sin_asignar = Ticket.objects.create(
            titulo="Ticket sin agente",
            descripcion="Descripción de ticket sin agente asignado.",
            creado_por=self.cliente,
        )
        self.asignado_a_mi = Ticket.objects.create(
            titulo="Ticket asignado al admin",
            descripcion="Descripción de ticket asignado al admin.",
            creado_por=self.cliente,
            agente_asignado=self.admin_user,
        )

    def test_admin_filtro_asignacion(self):
        self.client.force_login(self.admin_user)
        resp_sin = self.client.get("/admin/tickets/ticket/", {"asignacion": "sin_asignar"})
        self.assertEqual(resp_sin.status_code, 200)
        self.assertContains(resp_sin, "Ticket sin agente")
        self.assertNotContains(resp_sin, "Ticket asignado al admin")

        resp_mios = self.client.get("/admin/tickets/ticket/", {"asignacion": "mios"})
        self.assertEqual(resp_mios.status_code, 200)
        self.assertContains(resp_mios, "Ticket asignado al admin")
        self.assertNotContains(resp_mios, "Ticket sin agente")

    def test_historial_estado_admin_es_solo_lectura(self):
        self.client.force_login(self.admin_user)
        resp_list = self.client.get("/admin/tickets/historialestado/")
        self.assertEqual(resp_list.status_code, 200)
        resp_add = self.client.get("/admin/tickets/historialestado/add/")
        self.assertEqual(resp_add.status_code, 403)

    def test_admin_index_tiene_boton_fifo(self):
        self.client.force_login(self.admin_user)
        resp = self.client.get("/admin/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Tomar siguiente (FIFO)")


class MejorasPortalTests(TestCase):
    def setUp(self):
        self.cliente = User.objects.create_user("cliente_mejoras", password="ClaveSegura123!")
        self.cat_hw, _ = Categoria.objects.get_or_create(nombre="Hardware", defaults={"peso": 2})

    def test_busqueda_binaria_articulo_insensible_a_mayusculas(self):
        Articulo.objects.create(titulo="Estados de un Ticket", contenido="Detalle de estados.")
        self.client.force_login(self.cliente)
        resp = self.client.get("/articulos/?q=estados+de+un+ticket")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Coincidencia exacta")
        self.assertContains(resp, "Estados de un Ticket")

    def test_kpis_conservan_filtro_categoria(self):
        Ticket.objects.create(
            titulo="Falla en monitor",
            descripcion="El monitor no enciende desde hoy.",
            creado_por=self.cliente,
            categoria=self.cat_hw,
        )
        self.client.force_login(self.cliente)
        resp = self.client.get("/?categoria=Hardware")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "?estado=abierto&categoria=Hardware")

    def test_ruta_areas_pluralizacion_y_red_clicable(self):
        a1 = Area.objects.create(nombre="Mesa de Ayuda")
        a2 = Area.objects.create(nombre="Soporte Nivel 2")
        a1.deriva_a.add(a2)
        self.client.force_login(self.cliente)

        resp_red = self.client.get("/areas/red/")
        self.assertEqual(resp_red.status_code, 200)
        self.assertContains(resp_red, "desde=Mesa%20de%20Ayuda&hasta=Soporte%20Nivel%202")

        resp_ruta = self.client.get("/areas/ruta/?desde=Mesa+de+Ayuda&hasta=Soporte+Nivel+2")
        self.assertEqual(resp_ruta.status_code, 200)
        self.assertContains(resp_ruta, "1 derivación")

    def test_healthz_responde_ok_sin_autenticacion(self):
        resp = self.client.get("/healthz/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok"})

    def test_plantillas_error_404_y_500_renderizan(self):
        from django.template.loader import render_to_string

        html_404 = render_to_string("404.html")
        html_500 = render_to_string("500.html")
        self.assertIn("Página no encontrada", html_404)
        self.assertIn("Error 500", html_500)

    def test_politica_contrasena_rechaza_8_caracteres_y_falta_complejidad(self):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_password("Ab1!cdef")
        with self.assertRaises(ValidationError):
            validate_password("solo_minusculas123")
        validate_password("SoporteTecsup2026!")

    def test_comando_cuentas_demo_crea_los_tres_roles(self):
        from io import StringIO
        from django.core.management import call_command

        salida = StringIO()
        call_command("cuentas_demo", stdout=salida)
        self.assertTrue(User.objects.filter(username="profe_admin", is_superuser=True).exists())
        self.assertTrue(User.objects.filter(username="profe_agente", groups__name="Agente").exists())
        self.assertTrue(User.objects.filter(username="profe_cliente", groups__name="Cliente").exists())

    def test_registro_web_exige_aceptar_terminos_y_valida_correo_unico(self):
        resp_otro_dominio = self.client.post("/cuentas/registro/", {
            "terminos_form": "1",
            "username": "cliente_otro_dom",
            "email": "alumno@gmail.com",
            "password1": "ClaveSegura2026#",
            "password2": "ClaveSegura2026#",
            "aceptar_terminos": "on",
        })
        self.assertEqual(resp_otro_dominio.status_code, 200)
        self.assertContains(resp_otro_dominio, "@mesadetickets.pe")
        self.assertFalse(User.objects.filter(username="cliente_otro_dom").exists())

        resp_sin_terminos = self.client.post("/cuentas/registro/", {
            "terminos_form": "1",
            "username": "cliente_sin_terminos",
            "email": "alumno@mesadetickets.pe",
            "password1": "ClaveSegura2026#",
            "password2": "ClaveSegura2026#",
        })
        self.assertEqual(resp_sin_terminos.status_code, 200)
        self.assertContains(resp_sin_terminos, "Debes aceptar los Términos y Condiciones")
        self.assertFalse(User.objects.filter(username="cliente_sin_terminos").exists())

        resp_ok = self.client.post("/cuentas/registro/", {
            "terminos_form": "1",
            "username": "cliente_con_terminos",
            "email": "alumno@mesadetickets.pe",
            "password1": "ClaveSegura2026#",
            "password2": "ClaveSegura2026#",
            "aceptar_terminos": "on",
        })
        self.assertEqual(resp_ok.status_code, 302)
        self.assertTrue(User.objects.filter(username="cliente_con_terminos").exists())

        self.client.logout()
        resp_duplicado = self.client.post("/cuentas/registro/", {
            "terminos_form": "1",
            "username": "otro_cliente_dup",
            "email": "ALUMNO@MESADETICKETS.PE",
            "password1": "ClaveSegura2026#",
            "password2": "ClaveSegura2026#",
            "aceptar_terminos": "on",
        })
        self.assertEqual(resp_duplicado.status_code, 200)
        self.assertContains(resp_duplicado, "Ya existe una cuenta registrada con ese correo")






