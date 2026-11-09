from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.usuarios.roles import Capacidad

from . import selectors, services
from .serializers import (
    CancelarSerializer,
    FiltroSerializer,
    MantenimientoSerializer,
    ProgramarSerializer,
    TerminarSerializer,
)

VER = Capacidad.MANTENIMIENTOS_VER
OPERAR = Capacidad.MANTENIMIENTOS_EDITAR


class MantenimientoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = MantenimientoSerializer
    capacidades = {
        "list": VER,
        "retrieve": VER,
        "resumen": VER,
        "create": OPERAR,
        "iniciar": OPERAR,
        "terminar": OPERAR,
        "cancelar": Capacidad.MANTENIMIENTOS_ELIMINAR,
    }

    def get_queryset(self):
        if self.action != "list":
            return selectors.mantenimientos_listar()
        filtros = FiltroSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        d = filtros.validated_data
        return selectors.mantenimientos_listar(
            estado=d["estado"], bien_codigo=d["bien"], tipo=d["tipo"], q=d["q"]
        )

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        return Response(
            MantenimientoSerializer(selectors.mantenimientos_listar().get(pk=pk)).data,
            status=codigo,
        )

    def create(self, request: Request) -> Response:
        entrada = ProgramarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        m = services.programar(usuario=request.user, **entrada.validated_data)
        return self._responder(m.pk, status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def resumen(self, request: Request) -> Response:
        return Response(selectors.resumen_mantenimientos())

    @action(detail=True, methods=["post"])
    def iniciar(self, request: Request, pk: str) -> Response:
        services.iniciar(mantenimiento=self.get_object(), usuario=request.user)
        return self._responder(int(pk))

    @action(detail=True, methods=["post"])
    def terminar(self, request: Request, pk: str) -> Response:
        entrada = TerminarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.terminar(
            mantenimiento=self.get_object(), usuario=request.user, **entrada.validated_data
        )
        return self._responder(int(pk))

    @action(detail=True, methods=["post"])
    def cancelar(self, request: Request, pk: str) -> Response:
        entrada = CancelarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.cancelar(mantenimiento=self.get_object(), **entrada.validated_data)
        return self._responder(int(pk))
