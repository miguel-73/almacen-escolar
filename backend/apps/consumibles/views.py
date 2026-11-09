from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.usuarios.permisos import tiene
from apps.usuarios.roles import Capacidad

from . import selectors, services
from .serializers import (
    ConsumibleSerializer,
    DespachoSerializer,
    FiltroConsumiblesSerializer,
    FiltroSolicitudesSerializer,
    MovimientoCrearSerializer,
    MovimientoSerializer,
    RechazoSerializer,
    SolicitudCrearSerializer,
    SolicitudSerializer,
)

VER = Capacidad.CONSUMIBLES_VER
OPERAR = Capacidad.CONSUMIBLES_EDITAR
ELIMINAR = Capacidad.CONSUMIBLES_ELIMINAR


def _propias(request: Request) -> int | None:
    """Quien no opera el almacén (un docente) solo ve sus propias solicitudes."""
    return None if tiene(request, OPERAR) else request.user.id


class ConsumibleViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ConsumibleSerializer
    http_method_names = ["get", "post", "patch"]
    capacidades = {
        "list": VER,
        "retrieve": VER,
        "resumen": VER,
        "movimientos": VER,
        "create": OPERAR,
        "partial_update": OPERAR,
        "movimiento": OPERAR,
    }

    def get_queryset(self):
        if self.action != "list":
            return selectors.consumibles_listar(incluir_inactivos=True)
        filtros = FiltroConsumiblesSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        d = filtros.validated_data
        return selectors.consumibles_listar(
            q=d["q"],
            grupo=d["grupo"],
            ubicacion_id=d.get("ubicacion"),
            estado=d["estado"],
            incluir_inactivos=d["incluir_inactivos"],
        )

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        consumible = selectors.consumibles_listar(incluir_inactivos=True).get(pk=pk)
        return Response(ConsumibleSerializer(consumible).data, status=codigo)

    def create(self, request: Request) -> Response:
        entrada = ConsumibleSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        inicial = datos.pop("existencia_inicial", 0)
        consumible = services.crear_consumible(
            datos=datos, existencia_inicial=inicial, usuario=request.user
        )
        return self._responder(consumible.pk, status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        entrada = ConsumibleSerializer(self.get_object(), data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        datos = {k: v for k, v in entrada.validated_data.items() if k != "existencia_inicial"}
        entrada.save(**datos)
        return self._responder(int(pk))

    @action(detail=False, methods=["get"])
    def resumen(self, request: Request) -> Response:
        return Response(selectors.resumen_consumibles(solicitante_id=_propias(request)))

    @action(detail=True, methods=["get"])
    def movimientos(self, request: Request, pk: str) -> Response:
        movimientos = selectors.movimientos_de(self.get_object())[:100]
        return Response(MovimientoSerializer(movimientos, many=True).data)

    @action(detail=True, methods=["post"])
    def movimiento(self, request: Request, pk: str) -> Response:
        entrada = MovimientoCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.registrar_movimiento(
            consumible=self.get_object(), usuario=request.user, **entrada.validated_data
        )
        return self._responder(int(pk))


class SolicitudViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SolicitudSerializer
    capacidades = {
        "list": VER,
        "retrieve": VER,
        "create": VER,
        "despachar": OPERAR,
        "rechazar": ELIMINAR,
    }

    def get_queryset(self):
        estado = ""
        if self.action == "list":
            filtros = FiltroSolicitudesSerializer(data=self.request.query_params)
            filtros.is_valid(raise_exception=True)
            estado = filtros.validated_data["estado"]
        return selectors.solicitudes_listar(estado=estado, solicitante_id=_propias(self.request))

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        return Response(
            SolicitudSerializer(selectors.solicitudes_listar().get(pk=pk)).data, status=codigo
        )

    def create(self, request: Request) -> Response:
        entrada = SolicitudCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        solicitud = services.solicitar(
            solicitante=request.user,
            pedidos=[services.Pedido(p["consumible"], p["cantidad"]) for p in d["items"]],
            observaciones=d["observaciones"],
        )
        return self._responder(solicitud.pk, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def despachar(self, request: Request, pk: str) -> Response:
        entrada = DespachoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        services.despachar(
            solicitud=self.get_object(),
            usuario=request.user,
            entregas={e["item"]: e["cantidad"] for e in d["entregas"]},
            nota=d["nota"],
        )
        return self._responder(int(pk))

    @action(detail=True, methods=["post"])
    def rechazar(self, request: Request, pk: str) -> Response:
        entrada = RechazoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.rechazar(
            solicitud=self.get_object(), usuario=request.user, **entrada.validated_data
        )
        return self._responder(int(pk))
