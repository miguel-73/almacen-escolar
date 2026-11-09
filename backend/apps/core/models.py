from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

COLOR_PREDETERMINADO = "#0f8f6a"


class Institucion(models.Model):
    """Datos del colegio que usa el sistema: nombre, logo y color. Hay una sola fila."""

    nombre = models.CharField(max_length=150)
    logo = models.ImageField(upload_to="institucion/", blank=True)
    color = models.CharField(
        max_length=7,
        default=COLOR_PREDETERMINADO,
        validators=[RegexValidator(r"^#[0-9a-fA-F]{6}$", "Use un color como #0f8f6a.")],
    )
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "institución"
        verbose_name_plural = "institución"

    def __str__(self) -> str:
        return self.nombre

    @classmethod
    def actual(cls) -> "Institucion":
        """La única fila; se crea con el nombre del .env la primera vez."""
        institucion, _ = cls.objects.get_or_create(
            pk=1, defaults={"nombre": settings.ROTULO_INSTITUCION}
        )
        return institucion
