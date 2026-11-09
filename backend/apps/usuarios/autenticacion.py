from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTConRegistro(JWTAuthentication):
    """JWT que deja el usuario en la petición de Django para que el registro de actividad lo vea.

    El middleware corre fuera de DRF y no conoce al usuario del token; sin esto quedaría anónimo.
    """

    def authenticate(self, request: Request):
        resultado = super().authenticate(request)
        if resultado:
            request._request.usuario_api = resultado[0]
        return resultado
