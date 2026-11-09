from django.db import connection
from django.http import FileResponse
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.roles import Capacidad

from .archivos import abrir
from .models import Institucion
from .serializers import InstitucionSerializer
from .services import actualizar_institucion


class HealthView(APIView):
    """Responde si la API y la base de datos están arriba. Lo usa el chequeo del servidor."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request: Request) -> Response:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response({"status": "ok"})


class ArchivoView(APIView):
    """Sirve un archivo subido si el enlace está firmado y vigente (ver `apps/core/archivos.py`)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request: Request, token: str) -> FileResponse:
        return abrir(token)


class InstitucionView(APIView):
    """Nombre, logo y color del colegio. Sin sesión solo se entrega el color (para pintar el
    inicio de sesión): el nombre y el escudo no se muestran a quien no ha entrado."""

    parser_classes = [MultiPartParser, JSONParser]
    capacidades = {"PATCH": Capacidad.CONFIGURACION_EDITAR}

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return super().get_permissions()

    def get(self, request: Request) -> Response:
        institucion = Institucion.actual()
        if not request.user.is_authenticated:
            return Response({"nombre": "", "logo": None, "color": institucion.color})
        return Response(InstitucionSerializer(institucion, context={"request": request}).data)

    def patch(self, request: Request) -> Response:
        entrada = InstitucionSerializer(Institucion.actual(), data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        institucion = actualizar_institucion(cambios=dict(entrada.validated_data))
        return Response(InstitucionSerializer(institucion, context={"request": request}).data)
