"""Mantenimientos: la hoja de vida de cada equipo. Preventivos que se programan (y se repiten)
y correctivos cuando algo falla. Mientras un bien está en mantenimiento no se presta ni asigna."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.inventario.models import Bien


class Mantenimiento(models.Model):
    class Tipo(models.TextChoices):
        PREVENTIVO = "preventivo", "Preventivo"
        CORRECTIVO = "correctivo", "Correctivo"

    class Estado(models.TextChoices):
        PROGRAMADO = "programado", "Programado"
        EN_CURSO = "en_curso", "En curso"
        TERMINADO = "terminado", "Terminado"
        CANCELADO = "cancelado", "Cancelado"

    bien = models.ForeignKey(Bien, on_delete=models.PROTECT, related_name="mantenimientos")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PROGRAMADO)
    descripcion = models.CharField(max_length=500, help_text="Qué hay que hacer o qué falla.")
    tecnico = models.CharField(
        max_length=150, blank=True, help_text="Persona o empresa que lo hace."
    )
    fecha_programada = models.DateField()
    cada_meses = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Si se repite: al terminar, se programa el siguiente."
    )
    iniciado_en = models.DateTimeField(null=True, blank=True)
    terminado_en = models.DateTimeField(null=True, blank=True)
    resultado = models.CharField(max_length=500, blank=True)
    costo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    estado_final = models.CharField(max_length=10, choices=Bien.Estado.choices, blank=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_programada", "id"]
        indexes = [models.Index(fields=["estado", "fecha_programada"])]
        constraints = [
            models.UniqueConstraint(
                fields=["bien"],
                condition=Q(estado="en_curso"),
                name="bien_con_un_solo_mantenimiento_en_curso",
            )
        ]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} de {self.bien.codigo} ({self.get_estado_display()})"
