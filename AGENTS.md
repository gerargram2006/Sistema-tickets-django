# AGENTS.md — Sistema de Tickets Django

## Stack y cómo levantar el servidor

- Django 6.1.1, configuración en `config/settings.py`, punto de entrada `manage.py` (raíz).
- App única: `tickets`. Base de datos SQLite (`db.sqlite3`).
- No hay `pytest`; los tests son `django.test.TestCase` en `tickets/tests.py`.

Desde la raíz del proyecto:

```bash
# 1. Crear y activar entorno virtual (Linux/Mac)
python -m venv venv
source venv/bin/activate

# 2. Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Migraciones (requerido antes de runserver)
python manage.py makemigrations tickets
python manage.py migrate

# 5. Servidor
python manage.py runserver
# http://127.0.0.1:8000/  (panel admin: /admin/)
```

## Comandos ejecutables de alto valor

| Propósito | Comando |
|-----------|---------|
| Correr todos los tests | `python manage.py test tickets` |
| Correr un solo test | `python manage.py test tickets.TicketAgentAssignmentTests.test_new_ticket_form_lists_agents_and_assigns_selected_agent` |
| Crear migraciones | `python manage.py makemigrations tickets` |
| Aplicar migraciones | `python manage.py migrate` |
| Revisar errores sin servidor | `python manage.py check` |
| Crear superuser | `python manage.py createsuperuser` |

Orden cuando toca modelos: `makemigrations` → `migrate` → `runserver`.

## Arquitectura y convención no obvia

- Todas las vistas de `tickets/views.py` llevan `@login_required`. Sin sesión, redirige a `login` (vía `django.contrib.auth.urls` bajo `cuentas/`).
- Templates viven en `tickets/templates/tickets/`. `lista.html` hace `{% extends "tickets/base.html" %}`, por lo que `base.html` **debe estar dentro de `tickets/templates/tickets/`** (no un nivel arriba). Si se mueve, `TemplateDoesNotExist`.
- Sintaxis de plantillas Django: dentro de `{% if %}` el operador `==` **necesita espacios alrededor** (`{% if x == "y" %}`). Sin espacios Django falla al parsear (`Could not parse the remainder`).
- Roles: grupos `Cliente` y `Agente`. Los superusuarios cuentan como agente. Los agentes ven **todos los tickets** ordenados por fecha de creación (más recientes primero). Los clientes ven solo sus propios tickets con filtro opcional por estado.
- `Ticket.prioridad()` evalúa la fórmula postfija `"impacto peso * dias +"` desde `tickets/estructuras/arbol_expresion.py` (`construir_postfija` / `evaluar_con_variables`). No tocar sin entender la notación postfija.
- Los usuarios de prueba (`cliente_prueba`, `agente_prueba`, `admin`) **no se crean con un comando `crear_usuarios`** (ese comando no existe en el repo). Círlos desde `/admin/` y agréguelos a los grupos `Cliente` o `Agente`.

## Seguridad

- La configuración sensible se lee de variables de entorno: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_SSL_REDIRECT` y `DJANGO_SECURE_HSTS_SECONDS`. En desarrollo hay valores por defecto; con `DJANGO_DEBUG=False` se exige `DJANGO_SECRET_KEY`.
- El login tiene rate limiting por IP (5 intentos fallidos / 5 minutos) mediante `tickets.middleware.LoginRateLimitMiddleware`.
- Las cookies seguras, HTTPS y HSTS solo se activan cuando `DEBUG=False`.
- No hay `.env` ni CI configurado.

## Qué NO asumir

- No hay lint, formatter ni typecheck configurados en el repo.
- No hay tests de integración ni servicios externos requeridos (sqlite embebido, email por consola).

## Reglas para agentes (OpenCode)

- Después de terminar cualquier edición, crear un commit obligatorio con la estructura: `feat: <descripción breve del cambio realizado>`.
- Los agentes **no pueden hacer `git push`**. Solo `git commit`.
- No eliminar ni modificar los tests existentes en `tickets/tests.py`.
- No borrar funcionalidad existente; las mejoras son aditivas o correctivas.
- Las instrucciones completas están en `agentes/README.md` y `agentes/instrucciones_commit.md`.
