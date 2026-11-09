"""Consumibles: lo que se gasta (papelería, aseo, laboratorio). No llevan código por unidad,
se controlan por cantidad. La existencia solo cambia con un movimiento del kardex."""

from django.conf import settings
from django.db import models

from apps.inventario.models import Ubicacion


class Consumible(models.Model):
    class Grupo(models.TextChoices):
        PAPELERIA = "papeleria", "Papelería"
        ASEO = "aseo", "Aseo"
        LABORATORIO = "laboratorio", "Laboratorio"
        DEPORTES = "deportes", "Deportes"
        CAFETERIA = "cafeteria", "Cafetería"
        OTRO = "otro", "Otro"

    nombre = models.CharField(max_length=150)
    grupo = models.CharField(max_length=20, choices=Grupo.choices, default=Grupo.PAPELERIA)
    unidad = models.CharField(max_length=40, help_text="Cómo se cuenta: resma, caja x 12, galón…")
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT, related_name="consumibles")
    existencia = models.PositiveIntegerField(default=0, editable=False)
    minimo = models.PositiveIntegerField(default=0, help_text="Por debajo de esto hay que pedir.")
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "unidad", "ubicacion"], name="consumible_unico_por_ubicacion"
            )
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.unidad})"


class Solicitud(models.Model):
    """Lo que pide una persona (un docente desde el celular). El almacén despacha o rechaza."""

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        DESPACHADA = "despachada", "Despachada"
        RECHAZADA = "rechazada", "Rechazada"

    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="solicitudes_consumibles"
    )
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    observaciones = models.CharField(max_length=255, blank=True)
    creada = models.DateTimeField(auto_now_add=True)
    atendida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    atendida_en = models.DateTimeField(null=True, blank=True)
    respuesta = models.CharField(max_length=255, blank=True, help_text="Motivo del rechazo o nota.")

    class Meta:
        ordering = ["-creada", "-id"]
        indexes = [models.Index(fields=["estado", "creada"])]

    def __str__(self) -> str:
        return f"Solicitud {self.id} de {self.solicitante}"


class SolicitudItem(models.Model):
    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, related_name="items")
    consumible = models.ForeignKey(Consumible, on_delete=models.PROTECT, related_name="+")
    cantidad = models.PositiveIntegerField()
    entregada = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["solicitud", "consumible"], name="consumible_una_vez_por_solicitud"
            )
        ]

    def __str__(self) -> str:
        return f"{self.cantidad} x {self.consumible}"


class MovimientoConsumible(models.Model):
    """Kardex de consumibles: cada cambio de existencia es una fila nueva. No se edita."""

    class Tipo(models.TextChoices):
        ENTRADA = "entrada", "Entrada"
        SALIDA = "salida", "Salida"
        AJUSTE = "ajuste", "Ajuste por conteo"

    consumible = models.ForeignKey(Consumible, on_delete=models.PROTECT, related_name="movimientos")
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    cantidad = models.IntegerField(help_text="Positiva si suma, negativa si resta.")
    existencia = models.PositiveIntegerField(help_text="Cuánto quedó después del movimiento.")
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    receptor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    solicitud = models.ForeignKey(
        Solicitud, on_delete=models.PROTECT, related_name="movimientos", null=True, blank=True
    )
    detalle = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        indexes = [models.Index(fields=["consumible", "fecha"])]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} {self.cantidad:+d} de {self.consumible}"
