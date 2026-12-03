# Sistema de Gestión de Tickets de Soporte

Proyecto del portafolio de Estructuras de Datos y Algoritmos (Tecsup), desarrollado con Django.

## Integrantes

- Hugo Flores Merma
- Gerar Camma
- Samuel Llallacachi Salhua

## Cómo ejecutar

```bash
python -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python manage.py makemigrations
venv/bin/python manage.py migrate
venv/bin/python manage.py runserver
```

En Windows, activa el entorno y usa `venv\Scripts\python.exe` en lugar de `venv/bin/python`.

Abre http://127.0.0.1:8000/ para iniciar sesión. Panel administrativo: http://127.0.0.1:8000/admin/.

## Usuarios y roles de prueba

Crea los usuarios desde `/admin/` y agrégalos a los grupos `Cliente` o `Agente`. Se recomienda al menos un usuario por grupo. También asigna `peso=3` a la categoría crítica `Hardware`.

## Preguntas Semana 10

### a) ¿Qué son hojas y qué son nodos internos en la expresión de permisos?

Hojas: `Q(estado="abierto")`, `Q(impacto__gte=4)` y `Q(categoria__peso__gte=3)`. Nodos internos: `AND` (raíz) y `OR` (hijo derecho de la raíz).

### b) ¿Por qué la postfija facilita el cálculo y evita depender de precedencia o paréntesis?

La postfija no necesita paréntesis ni precedencia, el árbol se construye con una sola pasada usando una pila, y la fórmula es texto fácil de cambiar sin tocar el código.

## Cómo ejecutar el proyecto

1. Crear el entorno virtual:
   python -m venv venv

2. Activarlo:
   - Linux / Mac: source venv/bin/activate
   - Windows: venv\Scripts\activate

3. Instalar Django:
   pip install django

4. Crear la base de datos:
   python manage.py migrate

5. Crear el superusuario (te pedirá usuario y contraseña):
   python manage.py createsuperuser

6. Iniciar el servidor:
   python manage.py runserver

7. Abrir en el navegador: http://127.0.0.1:8000/

## Usuarios de prueba

Los usuarios se crean desde el panel de administración (`/admin/`) o con `python manage.py createsuperuser`. Las contraseñas no se guardan en el repositorio: defínelas al crear cada usuario y agrega al usuario correspondiente a los grupos `Cliente` o `Agente`.

## Variables de entorno de seguridad

| Variable | Descripción | Valor por defecto (desarrollo) |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta de Django | Clave insegura solo para desarrollo |
| `DJANGO_DEBUG` | Activa el modo depuración | `True` |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos, separados por coma | `127.0.0.1,localhost` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes de confianza para CSRF | vacío |
| `DJANGO_SECURE_SSL_REDIRECT` | Forzar HTTPS en producción | `True` |
| `DJANGO_SECURE_HSTS_SECONDS` | Duración de HSTS en segundos | `31536000` |

En producción define al menos `DJANGO_SECRET_KEY` y `DJANGO_DEBUG=False`; de lo contrario Django no arrancará.

## Red de derivación entre áreas

```mermaid
graph LR
    MA[Mesa de ayuda] --> RE[Redes]
    MA --> HW[Hardware]
    MA --> SW[Software]
    RE --> SEG[Seguridad]
    HW --> MA
    SW --> SEG
    SW --> MA
```

## Diagrama de clases

```mermaid
classDiagram
    Area "1" --> "*" Ticket : tickets
    Area "*" --> "*" Area : deriva_a
    User "1" --> "*" Ticket : creado_por
    User "1" --> "*" Ticket : resuelto_por
```

## Preguntas Semana 15

### a) ¿Por qué `deriva_a` usa `symmetrical=False`? ¿Qué pasaría con la matriz si fuera `True`?

Porque las derivaciones son dirigidas (en un solo sentido): que Mesa de ayuda derive a Redes no significa que Redes derive a Mesa de ayuda. Si fuera `True`, Django guardaría la relación en ambos sentidos automáticamente y la matriz de adyacencia sería simétrica.

### b) ¿Qué guarda cada fila de la tabla intermedia que crea el `ManyToManyField`?

Guarda un par `(área de origen, área de destino)` usando sus claves primarias (`from_area_id`, `to_area_id`), que representa una arista dirigida del grafo.

## Sistema publicado

Enlace: https://usuario.pythonanywhere.com

```mermaid
graph LR
    N[Navegador] --> S[PythonAnywhere]
    S --> P[Sistema de Tickets]
    P --> B[(SQLite)]
    P --> DJ[Django]
    P --> RF[djangorestframework]
    DJ --> A[asgiref]
    DJ --> Q[sqlparse]
    DJ --> T[tzdata]
```

## Preguntas Semana 16

### a) ¿Por qué usaron BFS y no DFS para encontrar la ruta con menos derivaciones?

Porque BFS recorre el grafo por niveles (primero a distancia 1, luego 2, etc.), lo que garantiza que la primera vez que llega al área destino lo hace por el camino con menos derivaciones. DFS profundiza por una rama primero y puede encontrar un camino más largo.

### b) ¿Qué pasaría en PythonAnywhere si `requirements.txt` no tuviera Django?

Al ejecutar `pip install -r requirements.txt` en el entorno virtual de PythonAnywhere, Django no se instalaría y la aplicación fallaría al arrancar con `ModuleNotFoundError: No module named 'django'`.