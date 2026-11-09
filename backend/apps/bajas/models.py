"""Bajas: el retiro definitivo de bienes del inventario, con su acta."""

from django.conf import settings
from django.db import models

from apps.inventario.models import Bien


class Baja(models.Model):
    class Motivo(models.TextChoices):
        DANO = "dano", "Daño sin reparación"
        OBSOLESCENCIA = "obsolescencia", "Obsolescencia"
        PERDIDA = "perdida", "Pérdida"
        HURTO = "hurto", "Hurto"
        TRASPASO = "traspaso", "Entrega a otra entidad"

    fecha = models.DateField()
    motivo = models.CharField(max_length=20, choices=Motivo.choices)
    descripcion = models.TextField(help_text="Qué pasó y por qué no se recupera.")
    autorizada_por = models.CharField(
        max_length=200, help_text="Quién autoriza (cargo, comité o acta), tal como va en el acta."
    )
    soporte = models.FileField(upload_to="bajas/%Y/%m/", blank=True)
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bajas_registradas"
    )
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    def __str__(self) -> str:
        return self.numero

    @property
    def numero(self) -> str:
        """Como va en el acta: BAJA-2026-0007."""
        return f"BAJA-{self.fecha:%Y}-{self.pk:04d}"


class BajaItem(models.Model):
    """Un bien retirado. Un bien solo se da de baja una vez."""

    baja = models.ForeignKey(Baja, on_delete=models.PROTECT, related_name="items")
    bien = models.OneToOneField(Bien, on_delete=models.PROTECT, related_name="baja_item")
    estado = models.CharField(max_length=10, choices=Bien.Estado.choices)
    valor = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self) -> str:
        return f"{self.bien.codigo} en {self.baja}"
