# 🎫 Sistema de Gestión de Tickets de Soporte

![Django](https://img.shields.io/badge/Django-6.1.1-092E20?style=for-the-badge&logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![DRF](https://img.shields.io/badge/Django_REST-3.18.3-A30000?style=for-the-badge&logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![PythonAnywhere](https://img.shields.io/badge/Live-PythonAnywhere-1D9BF0?style=for-the-badge&logo=pythonanywhere&logoColor=white)

Proyecto del portafolio de **Estructuras de Datos y Algoritmos (Tecsup)**, desarrollado con Django. Implementa pilas, colas FIFO y circulares, listas doblemente enlazadas, árboles genéricos, árboles de expresión postfija, BST balanceado, MinHeap/MaxHeap (HeapSort) y grafos dirigidos con BFS sobre un sistema real de mesa de ayuda.

> 🌐 **Aplicación desplegada en vivo:** [https://gerargram2006.pythonanywhere.com](https://gerargram2006.pythonanywhere.com)

---

## 👥 Integrantes

- **Hugo Flores Merma**
- **Gerar Camma**
- **Samuel Llallacachi Salhua**

---

## 🛠️ Tecnologías utilizadas

| Capa | Tecnología | Uso en el proyecto |
|---|---|---|
| **Backend** | Python 3.13 · Django 6.1.1 | Vistas, ORM, autenticación, RBAC por grupos y panel `/admin/` personalizado |
| **API REST** | Django REST Framework 3.18.3 | Endpoint `/api/tickets/urgentes/` con `SessionAuthentication` y *throttling* |
| **Frontend** | HTML5 · CSS3 · Bootstrap 5.3 · JS | Interfaz responsiva, KPIs interactivos, árbol colapsable y buscador en vivo |
| **Base de datos** | SQLite 3 (local/PA) · PostgreSQL (`psycopg`) | Persistencia relacional con `dj-database-url` para producción |
| **Despliegue** | PythonAnywhere · Gunicorn · WhiteNoise | Servido WSGI, archivos estáticos comprimidos y `/healthz/` |
| **Seguridad** | Middleware propio · `ComplejidadPasswordValidator` | Rate limiting por IP, contraseñas ≥ 12 caracteres, headers de seguridad y CSRF |

---

## 🚀 Cómo ejecutar en local

```bash
python -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python manage.py migrate
venv/bin/python manage.py datos_demo
venv/bin/python manage.py runserver
```

> En Windows, activa el entorno y usa `venv\Scripts\python.exe` en lugar de `venv/bin/python`.

- **Portal:** http://127.0.0.1:8000/
- **Panel administrativo:** http://127.0.0.1:8000/admin/
- **Registro público (solo Clientes):** http://127.0.0.1:8000/cuentas/registro/

## 🔐 Usuarios y roles de prueba

El sistema usa control de acceso basado en roles (**RBAC**) mediante los grupos `Cliente` y `Agente` (más `is_superuser`):
- **Clientes:** pueden registrarse desde `/cuentas/registro/` (se asignan automáticamente al grupo `Cliente`, sin acceso a `/admin/`) y solo ven sus propios tickets.
- **Agentes y Administradores:** se crean desde `/admin/` o con `cuentas_demo` y gestionan la cola FIFO, prioridades, estados y derivaciones.

Para cargar grupos, subcategorías, áreas con derivaciones y artículos de ejemplo, y crear cuentas de evaluación:

```bash
python manage.py datos_demo
python manage.py cuentas_demo
```

## Preguntas Semana 8

### a) ¿Qué equivale, en su lista doble, a `has_previous()` y a `has_next()` del `Paginator`?

`hay_anterior()` equivale a `has_previous()`, y `hay_siguiente()` equivale a `has_next()`: ambos indican si existe un nodo (o página) hacia ese lado antes de intentar moverse.

### b) Si llega un comentario nuevo mientras el agente lee el comentario 3, ¿qué método de su lista doble usarían para agregarlo al final sin perder la posición actual?

`agregar_al_final()`. Ese método solo enlaza el nodo nuevo después del último nodo existente y nunca modifica `self._actual`, así que el agente sigue leyendo el comentario 3.

## Preguntas Semana 9

### a) ¿Qué recorrido del laboratorio sigue el template tag recursivo y por qué?

Sigue un recorrido en **preorden**: primero muestra el dato del nodo actual (`{{ nodo.nombre }}`) y luego recorre recursivamente cada uno de sus hijos.

### b) ¿Qué pasaría con el menú si una categoría tuviera como padre a una de sus propias subcategorías?

Se generaría una referencia circular (ciclo) y, al renderizar el menú, la recursión no tendría fin hasta que Python/Django lance un `RecursionError`.

## Preguntas Semana 10

### a) ¿Qué son hojas y qué son nodos internos en la expresión de permisos?

Hojas: `Q(estado="abierto")`, `Q(impacto__gte=4)` y `Q(categoria__peso__gte=3)`. Nodos internos: `AND` (raíz) y `OR` (hijo derecho de la raíz).

### b) ¿Por qué la postfija facilita el cálculo y evita depender de precedencia o paréntesis?

La postfija no necesita paréntesis ni precedencia, el árbol se construye con una sola pasada usando una pila, y la fórmula es texto fácil de cambiar sin tocar el código.

## Preguntas Semana 11

### a) ¿Por qué su índice quedó con una altura igual a la cantidad de tickets cuando no los mezclaron?

Porque los tickets salen de la base de datos ordenados de forma ascendente por `id`. Al insertarlos en ese orden en un BST, cada nodo nuevo es mayor que el anterior y se coloca siempre a la derecha, degenerando el árbol en una fila cuya altura es igual al número de tickets.

### b) En la salida de `explain()`, ¿qué significa `SCAN` y qué significa `SEARCH USING INDEX`?

`SCAN` significa que la base de datos recorre toda la tabla fila por fila (búsqueda lineal) porque la columna no tiene índice. `SEARCH USING INDEX` significa que usa el índice (árbol B) para descartar ramas y encontrar el registro en pocos pasos.

## Preguntas Semana 12

### a) ¿Por qué con `medio = 0` falló la prueba de la altura?

Porque al elegir siempre el primer elemento como raíz en una lista ordenada, el subárbol izquierdo queda vacío y todos los elementos se colocan a la derecha, generando un árbol degenerado de altura 100 que supera el límite de 7 niveles.

### b) ¿Para qué sirve tener pruebas unitarias si el programa ya funciona hoy?

Sirven para detectar automáticamente regresiones si un cambio futuro rompe algo que ya funcionaba, verificando el comportamiento esperado en segundos sin depender solo de pruebas manuales.

## Preguntas Semana 13

### a) ¿Por qué guardan `-prioridad`, y no `prioridad`, en un min-heap?

Porque un min-heap siempre deja en la raíz el valor más pequeño; al guardar la prioridad en negativo, la prioridad más alta pasa a ser el número menor y sube a la raíz.

### b) ¿Qué diferencia hay entre la página de lista de tickets y la API de urgentes?

La página devuelve HTML para que una persona la lea en el navegador; la API devuelve datos en JSON para que otro programa los consuma, entregando los tickets en el orden en que los extrae el heap.

## Preguntas Semana 14

### a) ¿Dónde se ordena el ranking con `heap_sort` y dónde con `order_by`: en Python o en la base de datos?

Con `heap_sort` se ordena en Python (en memoria del programa con nuestro algoritmo); con `order_by` se ordena directamente en la base de datos antes de devolver las filas.

### b) ¿Por qué en `order_by` se agrega `"-username"` como segundo criterio?

Para que desempate igual que `heap_sort`: ante igual cantidad de tickets resueltos, Python compara la tupla por `username` dejando primero al mayor alfabéticamente, y `"-username"` replica exactamente ese criterio en SQL.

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
| `DJANGO_SECURE_HSTS_SECONDS` | Duración de HSTS en segundos | `3600` |

En producción define al menos `DJANGO_SECRET_KEY` y `DJANGO_DEBUG=False`; de lo contrario Django no arrancará.

Todas las respuestas incluyen `Content-Security-Policy` y `Permissions-Policy` (ver `tickets/middleware.py`), y Bootstrap se carga desde CDN con `integrity` (SRI).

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

Enlace: https://TU_USUARIO.pythonanywhere.com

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