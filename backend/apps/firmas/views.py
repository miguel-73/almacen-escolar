from django.http import Http404
from rest_framework import status
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.archivos import url_firmada
from apps.usuarios.actividad import ip_de
from apps.usuarios.models import Perfil

from . import selectors, services
from .documentos import TIPOS, TipoDocumento
from .serializers import FirmarSerializer, GuardarFirmaSerializer


def _url(request: Request, archivo) -> str | None:
    return url_firmada(request, archivo)


class FirmasDocumentoView(APIView):
    """GET: los papeles del acta, quién firmó y cuál puede firmar quien consulta. POST: firmar."""

    permission_classes = [IsAuthenticated]

    def _documento(self, request: Request, tipo: str, pk: int) -> tuple[TipoDocumento, object]:
        definicion = TIPOS.get(tipo)
        objeto = definicion.modelo.objects.filter(pk=pk).first() if definicion else None
        if not definicion or not objeto or not definicion.ver(request.user, objeto):
            raise Http404
        return definicion, objeto

    def _estado(self, request: Request, definicion: TipoDocumento, objeto) -> dict:
        hechas = selectors.firmas_de(definicion.clave, objeto.pk)
        perfil = Perfil.objects.filter(usuario=request.user).first()
        return {
            "documento": definicion.titulo,
            "numero": getattr(objeto, "numero", ""),
            "mi_firma": _url(request, perfil.firma) if perfil and perfil.firma else None,
            "papeles": [
                {
                    "papel": p.clave,
                    "nombre": p.nombre,
                    "puedo_firmar": p.clave not in hechas and p.puede(request.user, objeto),
                    "firma": {
                        "firmante": hechas[p.clave].nombre,
                        "fecha": hechas[p.clave].fecha,
                        "codigo": hechas[p.clave].codigo,
                        "imagen": _url(request, hechas[p.clave].imagen),
                    }
                    if p.clave in hechas
                    else None,
                }
                for p in definicion.papeles
            ],
        }

    def get(self, request: Request, tipo: str, pk: int) -> Response:
        definicion, objeto = self._documento(request, tipo, pk)
        return Response(self._estado(request, definicion, objeto))

    def post(self, request: Request, tipo: str, pk: int) -> Response:
        definicion, objeto = self._documento(request, tipo, pk)
        entrada = FirmarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        services.firmar(
            tipo=definicion,
            objeto=objeto,
            papel=d["papel"],
            usuario=request.user,
            clave=d["clave"],
            trazo=d["imagen"],
            usar_guardada=d["usar_guardada"],
            guardar=d["guardar"],
            ip=ip_de(request),
            navegador=request.META.get("HTTP_USER_AGENT", ""),
        )
        return Response(self._estado(request, definicion, objeto), status=status.HTTP_201_CREATED)


class MiFirmaView(APIView):
    """La firma guardada de quien consulta: verla, dibujarla o subirla, y quitarla."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, JSONParser]

    def get(self, request: Request) -> Response:
        perfil = Perfil.objects.filter(usuario=request.user).first()
        return Response({"firma": url_firmada(request, perfil.firma) if perfil else None})

    def post(self, request: Request) -> Response:
        entrada = GuardarFirmaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        if d.get("archivo"):
            contenido = d["archivo"].read()
        else:
            contenido = services.leer_trazo(d["imagen"])
        perfil = services.guardar_firma(usuario=request.user, clave=d["clave"], contenido=contenido)
        return Response({"firma": url_firmada(request, perfil.firma)})

    def delete(self, request: Request) -> Response:
        services.borrar_firma_guardada(usuario=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerificarFirmaView(APIView):
    """Pública: con el código impreso bajo la firma, cualquiera confirma quién firmó y si el
    acta sigue igual a como se firmó."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request: Request, codigo: str) -> Response:
        datos = selectors.verificar(codigo)
        if datos is None:
            return Response({"detail": "No existe una firma con ese código."}, status=404)
        return Response(datos)
