from uuid import uuid4

from django.conf import settings
from django.db import models


class RegistroActividad(models.Model):
    """Quién hizo qué y cuándo. Una fila por cada cambio pedido a la API, haya salido bien o no."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="actividad",
    )
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    metodo = models.CharField(max_length=10)
    ruta = models.CharField(max_length=255)
    descripcion = models.CharField(max_length=200)
    codigo_respuesta = models.PositiveSmallIntegerField()
    ip = models.GenericIPAddressField(null=True, blank=True)
    dispositivo = models.CharField(
        max_length=60, blank=True, help_text="Equipo y navegador, por ejemplo «iPhone · Safari»."
    )

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "registro de actividad"
        verbose_name_plural = "registro de actividad"
        indexes = [models.Index(fields=["usuario", "-fecha"])]

    def __str__(self) -> str:
        return f"{self.fecha:%Y-%m-%d %H:%M} {self.usuario} {self.descripcion}"

    @property
    def exitosa(self) -> bool:
        return self.codigo_respuesta < 400


class PermisosRol(models.Model):
    """Lo que puede hacer un rol. El rol es un grupo de Django; esto lo hace editable."""

    grupo = models.OneToOneField(
        "auth.Group", on_delete=models.CASCADE, primary_key=True, related_name="permisos_rol"
    )
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.CharField(max_length=200, blank=True)
    capacidades = models.JSONField(default=list, blank=True)
    base = models.BooleanField(default=False, help_text="Rol del sistema: no se puede borrar.")

    class Meta:
        ordering = ["-base", "nombre"]
        verbose_name = "permisos de rol"
        verbose_name_plural = "permisos de roles"

    def __str__(self) -> str:
        return self.nombre


def _ruta_foto(perfil: "Perfil", nombre: str) -> str:
    # Nombre nuevo en cada cambio: así el navegador no muestra la foto vieja guardada en caché.
    return f"usuarios/{perfil.usuario_id}/foto-{uuid4().hex[:8]}.jpg"


def _ruta_firma(perfil: "Perfil", nombre: str) -> str:
    return f"usuarios/{perfil.usuario_id}/firma-{uuid4().hex[:8]}.png"


class Perfil(models.Model):
    """Datos propios del usuario: foto, firma guardada y cómo quiere ver el sistema."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True, related_name="perfil"
    )
    foto = models.ImageField(upload_to=_ruta_foto, blank=True)
    firma = models.ImageField(upload_to=_ruta_firma, blank=True)

    class Tema(models.TextChoices):
        AUTO = "auto", "Automático"
        CLARO = "claro", "Claro"
        OSCURO = "oscuro", "Oscuro"

    # Apariencia de cada persona; no cambia lo que ven los demás.
    color = models.CharField(
        max_length=7, blank=True, help_text="Color propio (#rrggbb). Vacío: el del colegio."
    )
    tema = models.CharField(max_length=10, choices=Tema.choices, default=Tema.AUTO)
    menu_plegado = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"Perfil de {self.usuario}"
