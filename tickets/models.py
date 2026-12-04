from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from .estructuras.arbol_expresion import construir_postfija, evaluar_con_variables


FORMULA_PRIORIDAD = "impacto peso * dias +"
_ARBOL_PRIORIDAD = None


def _obtener_arbol_prioridad():
    global _ARBOL_PRIORIDAD
    if _ARBOL_PRIORIDAD is None:
        _ARBOL_PRIORIDAD = construir_postfija(FORMULA_PRIORIDAD)
    return _ARBOL_PRIORIDAD


class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.nombre

class Categoria(models.Model):
    nombre = models.CharField(max_length=60)
    peso = models.PositiveIntegerField(default=1)
    padre = models.ForeignKey(
        "self", null=True, blank=True,
        on_delete=models.CASCADE, related_name="subcategorias"
    )

    def __str__(self):
        return self.nombre

    def clean(self):
        super().clean()
        if self.padre_id is None:
            return
        if self.pk and self.padre_id == self.pk:
            raise ValidationError(
                {"padre": "Una categoría no puede ser su propio padre."}
            )
        actual = self.padre
        visitados = set()
        while actual is not None:
            if self.pk and actual.pk == self.pk:
                raise ValidationError(
                    {"padre": "La jerarquía de categorías no puede tener ciclos."}
                )
            if actual.pk in visitados:
                break
            visitados.add(actual.pk)
            actual = actual.padre

class Area(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    deriva_a = models.ManyToManyField(
        "self", symmetrical=False, blank=True,
        related_name="recibe_de",
    )

    def __str__(self):
        return self.nombre


class Ticket(models.Model):
    ESTADOS = (
        ("abierto", "Abierto"),
        ("en_progreso", "En progreso"),
        ("completado", "Completado"),
    )

    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="abierto")
    impacto = models.PositiveSmallIntegerField(
        choices=((1, "Muy bajo"), (2, "Bajo"), (3, "Medio"), (4, "Alto"), (5, "Crítico")),
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    creado = models.DateTimeField(default=timezone.now)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tickets",
    )
    agente_asignado = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tickets_asignados",
    )
    categoria = models.ForeignKey(
        Categoria, null=True, blank=True, on_delete=models.SET_NULL
    )
    area = models.ForeignKey(
        Area, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="tickets",
    )

    resuelto_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="tickets_resueltos"
    )

    @property
    def propietario(self):
        return self.creado_por

    @propietario.setter
    def propietario(self, value):
        self.creado_por = value

    def prioridad(self):
        valores = {
            "impacto": self.impacto,
            "peso": self.categoria.peso if self.categoria else 1,
            "dias": max(0, (timezone.now() - self.creado).days),
        }
        arbol = _obtener_arbol_prioridad()
        return evaluar_con_variables(arbol, valores)

    def __str__(self):
        return f"[{self.pk}] {self.titulo} - {self.estado}"

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estado__in=["abierto", "en_progreso", "completado"]),
                name="ticket_estado_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(impacto__gte=1) & models.Q(impacto__lte=5),
                name="ticket_impacto_entre_1_y_5",
            ),
        ]

class Articulo(models.Model):
    titulo = models.CharField(max_length=150, unique=True)
    contenido = models.TextField()

    def __str__(self):
        return self.titulo

class Comentario(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="comentarios"
    )
    texto = models.TextField()
    autor = models.CharField(max_length=100)
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comentario de {self.autor} en [{self.ticket_id}]"


class HistorialEstado(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="historial_estados"
    )
    estado_anterior = models.CharField(
        max_length=20, choices=Ticket.ESTADOS, blank=True
    )
    estado_nuevo = models.CharField(max_length=20, choices=Ticket.ESTADOS)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="cambios_estado",
    )
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.ticket_id}] {self.estado_anterior or 'inicio'} -> {self.estado_nuevo}"

    class Meta:
        ordering = ("-fecha",)
        verbose_name = "cambio de estado"
        verbose_name_plural = "historial de estados"


class CodigoPrueba(models.Model):
    sin_indice = models.IntegerField()
    con_indice = models.IntegerField(db_index=True)
