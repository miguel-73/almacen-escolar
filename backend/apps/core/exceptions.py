from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class ReglaDeNegocio(Exception):
    """Error de dominio. La API lo responde como 400 con el mensaje y, si hay, el campo."""

    def __init__(self, mensaje: str, campo: str | None = None) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.campo = campo


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, ReglaDeNegocio):
        cuerpo = {exc.campo: [exc.mensaje]} if exc.campo else {"detail": exc.mensaje}
        return Response(cuerpo, status=status.HTTP_400_BAD_REQUEST)
    return drf_exception_handler(exc, context)
