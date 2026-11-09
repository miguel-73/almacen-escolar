from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.inventario.models import Bien


class Prestamo(models.Model):
    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="prestamos"
    )
    fecha_prestamo = models.DateTimeField(auto_now_add=True)
    fecha_limite = models.DateTimeField()
    observaciones = models.TextField(blank=True)
    entregado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["-fecha_prestamo", "-id"]
        verbose_name = "préstamo"

    def __str__(self) -> str:
        return f"Préstamo {self.id} a {self.solicitante}"


class PrestamoItem(models.Model):
    """Un bien dentro del préstamo. Se devuelve por separado: un préstamo puede quedar a medias."""

    prestamo = models.ForeignKey(Prestamo, on_delete=models.PROTECT, related_name="items")
    bien = models.ForeignKey(Bien, on_delete=models.PROTECT, related_name="prestamos")
    piezas_entregadas = models.PositiveIntegerField()
    estado_entrega = models.CharField(max_length=10, choices=Bien.Estado.choices)
    devuelto_en = models.DateTimeField(null=True, blank=True)
    recibido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    piezas_devueltas = models.PositiveIntegerField(null=True, blank=True)
    estado_devolucion = models.CharField(max_length=10, choices=Bien.Estado.choices, blank=True)
    novedad = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["bien__codigo"]
        constraints = [
            models.UniqueConstraint(
                fields=["bien"],
                condition=Q(devuelto_en__isnull=True),
                name="bien_con_un_solo_prestamo_abierto",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.bien.codigo} en préstamo {self.prestamo_id}"
