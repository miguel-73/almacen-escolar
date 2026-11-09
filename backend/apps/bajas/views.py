from django.http import HttpResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from apps.inventario.serializers import SoporteSerializer
from apps.usuarios.roles import Capacidad

from . import selectors, services
from .acta import generar_acta
from .serializers import BajaCrearSerializer, BajaSerializer, FiltroBajasSerializer


class BajaViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BajaSerializer
    capacidades = {
        "list": Capacidad.BAJAS_VER,
        "retrieve": Capacidad.BAJAS_VER,
        "acta": Capacidad.BAJAS_VER,
        "resumen": Capacidad.BAJAS_VER,
        "create": Capacidad.BAJAS_EDITAR,
        "soporte": Capacidad.BAJAS_EDITAR,
    }

    def get_queryset(self):
        if self.action != "list":
            return selectors.detalle_qs()
        filtros = FiltroBajasSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        d = filtros.validated_data
        return selectors.detalle_qs().filter(
            pk__in=selectors.bajas_listar(
                desde=d.get("desde"), hasta=d.get("hasta"), motivo=d["motivo"]
            ).values("pk")
        )

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        baja = selectors.detalle_qs().get(pk=pk)
        return Response(BajaSerializer(baja, context={"request": self.request}).data, status=codigo)

    def create(self, request: Request) -> Response:
        entrada = BajaCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        baja = services.dar_de_baja(usuario=request.user, **entrada.validated_data)
        return self._responder(baja.pk, status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def resumen(self, request: Request) -> Response:
        return Response(selectors.resumen_bajas())

    @action(detail=True, methods=["get"])
    def acta(self, request: Request, pk: str) -> HttpResponse:
        baja = self.get_object()
        return HttpResponse(
            generar_acta(baja),
            content_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{baja.numero}.pdf"'},
        )

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def soporte(self, request: Request, pk: str) -> Response:
        entrada = SoporteSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.adjuntar_soporte(baja=self.get_object(), archivo=entrada.validated_data["archivo"])
        return self._responder(int(pk))
