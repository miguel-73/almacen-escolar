"""Firma electrónica de actas: quién firmó, en qué papel, cuándo y sobre qué contenido."""

from django.conf import settings
from django.db import models


class Firma(models.Model):
    """Una firma sobre un documento. La huella es el SHA-256 del contenido al momento de firmar:
    si el acta cambia después, la verificación lo muestra."""

    documento = models.CharField(max_length=20)
    documento_id = models.PositiveIntegerField()
    papel = models.CharField(max_length=30)
    firmante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="firmas"
    )
    nombre = models.CharField(max_length=150, help_text="Nombre del firmante al momento de firmar.")
    imagen = models.ImageField(upload_to="firmas/%Y/%m/")
    huella = models.CharField(max_length=64)
    codigo = models.CharField(max_length=14, unique=True)
    fecha = models.DateTimeField(auto_now_add=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    navegador = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["fecha", "id"]
        indexes = [models.Index(fields=["documento", "documento_id"])]
        constraints = [
            models.UniqueConstraint(
                fields=["documento", "documento_id", "papel"], name="una_firma_por_papel"
            )
        ]

    def __str__(self) -> str:
        return f"{self.documento} {self.documento_id} · {self.papel} · {self.nombre}"
