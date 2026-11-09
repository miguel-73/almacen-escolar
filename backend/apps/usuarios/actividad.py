"""Registro de actividad: traduce cada cambio de la API a una frase que entienda control interno."""

import re
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from .models import RegistroActividad

METODOS_REGISTRADOS = {"POST", "PUT", "PATCH", "DELETE"}

PARAMETRICAS = r"^/api/inventario/(categorias|marcas|sedes|ubicaciones)/"

DESCRIPCIONES: list[tuple[str, str, str]] = [
    ("POST", r"^/api/auth/entrar/$", "Inició sesión"),
    ("POST", r"^/api/inventario/entradas/$", "Registró una entrada"),
    ("POST", r"^/api/inventario/entradas/\d+/soporte/$", "Adjuntó un soporte a una entrada"),
    ("POST", r"^/api/inventario/traslados/$", "Trasladó bienes"),
    ("POST", r"^/api/inventario/rotulos/$", "Generó rótulos"),
    ("POST", r"^/api/inventario/bienes/[^/]+/foto/$", "Cambió la foto de un bien"),
    ("DELETE", r"^/api/inventario/bienes/[^/]+/foto/$", "Quitó la foto de un bien"),
    ("PATCH", r"^/api/institucion/$", "Cambió los datos del colegio"),
    ("POST", PARAMETRICAS + r"$", "Creó una paramétrica"),
    ("PATCH", PARAMETRICAS + r"\d+/$", "Modificó una paramétrica"),
    ("PUT", PARAMETRICAS + r"\d+/$", "Modificó una paramétrica"),
    ("POST", r"^/api/prestamos/$", "Registró un préstamo"),
    ("POST", r"^/api/bajas/$", "Dio de baja bienes"),
    ("POST", r"^/api/asignaciones/$", "Dejó bienes a cargo de una persona"),
    ("POST", r"^/api/mantenimientos/$", "Programó un mantenimiento"),
    ("POST", r"^/api/mantenimientos/\d+/iniciar/$", "Llevó un equipo a mantenimiento"),
    ("POST", r"^/api/mantenimientos/\d+/terminar/$", "Terminó un mantenimiento"),
    ("POST", r"^/api/mantenimientos/\d+/cancelar/$", "Canceló un mantenimiento"),
    ("POST", r"^/api/asignaciones/\d+/recibir/$", "Recibió bienes que estaban a cargo"),
    ("POST", r"^/api/bajas/\d+/soporte/$", "Adjuntó un soporte a una baja"),
    ("POST", r"^/api/consumibles/$", "Creó un consumible"),
    ("PATCH", r"^/api/consumibles/\d+/$", "Modificó un consumible"),
    ("POST", r"^/api/consumibles/\d+/movimiento/$", "Movió existencias de un consumible"),
    ("POST", r"^/api/consumibles/solicitudes/$", "Pidió consumibles"),
    (
        "POST",
        r"^/api/consumibles/solicitudes/\d+/despachar/$",
        "Despachó una solicitud de consumibles",
    ),
    (
        "POST",
        r"^/api/consumibles/solicitudes/\d+/rechazar/$",
        "Rechazó una solicitud de consumibles",
    ),
    ("POST", r"^/api/prestamos/\d+/devolucion/$", "Recibió una devolución"),
    ("POST", r"^/api/usuarios/$", "Creó un usuario"),
    ("PATCH", r"^/api/usuarios/\d+/$", "Modificó un usuario"),
    ("POST", r"^/api/usuarios/\d+/clave/$", "Cambió la clave de un usuario"),
    ("POST", r"^/api/usuarios/roles/$", "Creó un rol"),
    ("PATCH", r"^/api/usuarios/roles/\d+/$", "Cambió los permisos de un rol"),
    ("DELETE", r"^/api/usuarios/roles/\d+/$", "Borró un rol"),
    ("POST", r"^/api/auth/yo/foto/$", "Cambió su foto"),
    ("POST", r"^/api/firmas/[a-z_]+/\d+/$", "Firmó un acta"),
    ("POST", r"^/api/firmas/mi-firma/$", "Guardó su firma"),
    ("DELETE", r"^/api/firmas/mi-firma/$", "Borró su firma guardada"),
    ("DELETE", r"^/api/auth/yo/foto/$", "Quitó su foto"),
]

# No se registran: renovar el token pasa cada media hora y la apariencia (tema, color, menú)
# es una preferencia personal que no cambia datos del colegio.
RUTAS_OMITIDAS = {"/api/auth/renovar/", "/api/auth/yo/apariencia/"}


def describir(metodo: str, ruta: str) -> str:
    for m, patron, texto in DESCRIPCIONES:
        if m == metodo and re.match(patron, ruta):
            return texto
    return f"{metodo} {ruta}"[:200]


# Orden importante: Edge y Opera también dicen "Chrome", y Chrome también dice "Safari".
_NAVEGADORES = (
    ("Edg", "Edge"),
    ("OPR/", "Opera"),
    ("SamsungBrowser", "Samsung Internet"),
    ("CriOS", "Chrome"),
    ("FxiOS", "Firefox"),
    ("Firefox/", "Firefox"),
    ("Chrome/", "Chrome"),
    ("Safari/", "Safari"),
)
_SISTEMAS = (
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Android", "Android"),
    ("CrOS", "Chromebook"),
    ("Windows", "Windows"),
    ("Macintosh", "Mac"),
    ("Linux", "Linux"),
)


def dispositivo_de(agente: str) -> str:
    """Equipo y navegador legibles a partir del User-Agent: «iPhone · Safari», «Windows · Edge».

    La IP interna del equipo no la entrega ningún navegador; esto es lo que sí se puede saber.
    """
    if not agente:
        return ""
    sistema = next((nombre for marca, nombre in _SISTEMAS if marca in agente), "")
    navegador = next((nombre for marca, nombre in _NAVEGADORES if marca in agente), "")
    if not sistema and not navegador:
        return "Otro"
    return " · ".join(p for p in (sistema, navegador) if p)


def ip_de(request: HttpRequest) -> str | None:
    # ponytail: confiar en X-Forwarded-For solo detrás del proxy de Railway; ajustar si cambia.
    reenviada = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return reenviada.split(",")[0].strip() or request.META.get("REMOTE_ADDR") or None


class RegistroActividadMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        respuesta = self.get_response(request)
        ruta = request.path
        if (
            request.method in METODOS_REGISTRADOS
            and ruta.startswith("/api/")
            and ruta not in RUTAS_OMITIDAS
        ):
            usuario = getattr(request, "usuario_api", None) or request.user
            descripcion = describir(request.method, ruta)
            intentado = getattr(request, "usuario_intentado", "")
            if intentado and respuesta.status_code >= 400:
                descripcion = f"Intento fallido de inicio de sesión: {intentado}"[:200]
            RegistroActividad.objects.create(
                usuario=usuario if usuario.is_authenticated else None,
                metodo=request.method,
                ruta=ruta[:255],
                descripcion=descripcion,
                codigo_respuesta=respuesta.status_code,
                ip=ip_de(request),
                dispositivo=dispositivo_de(request.META.get("HTTP_USER_AGENT", "")),
            )
        return respuesta
