from typing import TYPE_CHECKING

from rest_framework.permissions import BasePermission

from .roles import Capacidad, capacidades_de

if TYPE_CHECKING:
    # Solo para tipos: importarlo de verdad crea un ciclo, porque DRF carga este
    # módulo desde su propia configuración mientras arma `rest_framework.views`.
    from rest_framework.request import Request
    from rest_framework.views import APIView


class PorCapacidad(BasePermission):
    """Exige la capacidad que la vista declara para la acción o el método en curso.

    La vista declara `capacidades = {"list": ..., "foto:DELETE": ..., "GET": ..., "*": ...}`.
    Se busca la acción con su método, la acción sola, el método HTTP y por último `"*"`.
    El valor puede ser una capacidad o una tupla (basta con tener una de ellas).
    Una vista sin capacidad declarada para la petición la niega.
    """

    message = "Su rol no permite esta acción."

    def has_permission(self, request: "Request", view: "APIView") -> bool:
        mapa: dict[str, Capacidad | tuple[Capacidad, ...]] = getattr(view, "capacidades", {})
        accion = getattr(view, "action", None) or ""
        requerida = (
            mapa.get(f"{accion}:{request.method}")
            or mapa.get(accion)
            or mapa.get(request.method)
            or mapa.get("*")
        )
        if requerida is None:
            return False
        return tiene(request, requerida)


def tiene(request: "Request", capacidad: Capacidad | tuple[Capacidad, ...]) -> bool:
    """Calcula las capacidades una sola vez por petición. Con una tupla basta una de ellas."""
    if not hasattr(request, "_capacidades"):
        request._capacidades = capacidades_de(request.user)
    opciones = capacidad if isinstance(capacidad, tuple) else (capacidad,)
    return any(c in request._capacidades for c in opciones)
