"""Asignaciones: bienes que quedan a cargo de una persona (un aula, un laboratorio, un
computador de un docente) con su acta de entrega, hasta que los devuelve."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.inventario.models import Bien


class Asignacion(models.Model):
    persona = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="asignaciones"
    )
    fecha = models.DateField()
    entregado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    observaciones = models.CharField(max_length=255, blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    def __str__(self) -> str:
        return self.numero

    @property
    def numero(self) -> str:
        """Como va en el acta: ASIG-2026-0012."""
        return f"ASIG-{self.fecha:%Y}-{self.pk:04d}"


class AsignacionItem(models.Model):
    asignacion = models.ForeignKey(Asignacion, on_delete=models.PROTECT, related_name="items")
    bien = models.ForeignKey(Bien, on_delete=models.PROTECT, related_name="asignaciones")
    estado_entrega = models.CharField(max_length=10, choices=Bien.Estado.choices)
    devuelto_en = models.DateTimeField(null=True, blank=True)
    estado_devolucion = models.CharField(max_length=10, choices=Bien.Estado.choices, blank=True)
    recibido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    novedad = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["bien__codigo"]
        constraints = [
            models.UniqueConstraint(
                fields=["bien"],
                condition=Q(devuelto_en__isnull=True),
                name="bien_con_una_sola_asignacion_vigente",
            )
        ]

    def __str__(self) -> str:
        return f"{self.bien.codigo} en {self.asignacion}"
