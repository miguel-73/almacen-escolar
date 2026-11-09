from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.permisos import tiene
from apps.usuarios.roles import Capacidad

from . import selectors, services
from .serializers import (
    DevolucionSerializer,
    HistorialBienSerializer,
    PrestamoCrearSerializer,
    PrestamoFiltroSerializer,
    PrestamoSerializer,
    SolicitanteSerializer,
)


class PrestamoViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = PrestamoSerializer
    capacidades = {
        "list": Capacidad.PRESTAMOS_VER,
        "retrieve": Capacidad.PRESTAMOS_VER,
        "resumen": Capacidad.PRESTAMOS_VER,
        "create": Capacidad.PRESTAMOS_EDITAR,
        "devolucion": Capacidad.PRESTAMOS_EDITAR,
    }

    def get_queryset(self):
        # Quien no ve los préstamos de todos (un docente) solo ve los suyos.
        ve_todos = tiene(self.request, Capacidad.PRESTAMOS_VER_TODOS)
        propios = None if ve_todos else self.request.user.id
        if self.action != "list":
            return selectors.prestamos_listar(solicitante_id=propios)
        filtros = PrestamoFiltroSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        return selectors.prestamos_listar(
            estado=filtros.validated_data["estado"],
            solicitante_id=propios or filtros.validated_data.get("solicitante"),
        )

    def _responder(self, prestamo_id: int, codigo: int = status.HTTP_200_OK) -> Response:
        prestamo = selectors.prestamos_listar().get(pk=prestamo_id)
        return Response(PrestamoSerializer(prestamo).data, status=codigo)

    def create(self, request: Request) -> Response:
        entrada = PrestamoCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        prestamo = services.prestar(entregado_por=request.user, **entrada.validated_data)
        return self._responder(prestamo.id, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def devolucion(self, request: Request, pk: str) -> Response:
        prestamo = self.get_object()
        entrada = DevolucionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        devoluciones = [services.Devolucion(**d) for d in entrada.validated_data["items"]]
        services.devolver(prestamo=prestamo, recibido_por=request.user, devoluciones=devoluciones)
        return self._responder(prestamo.id)

    @action(detail=False, methods=["get"])
    def resumen(self, request: Request) -> Response:
        return Response(selectors.resumen_prestamos())


class HistorialBienView(APIView):
    capacidades = {"*": Capacidad.INVENTARIO_VER}

    def get(self, request: Request, codigo: str) -> Response:
        historial = selectors.historial_de_bien(codigo)
        return Response(HistorialBienSerializer(historial, many=True).data)


class SolicitantesView(APIView):
    """Personas a quienes se presta o se asigna; también la usa el paz y salvo."""

    capacidades = {
        "*": (
            Capacidad.PRESTAMOS_EDITAR,
            Capacidad.ASIGNACIONES_EDITAR,
            Capacidad.CONSUMIBLES_EDITAR,
        )
    }

    def get(self, request: Request) -> Response:
        q = request.query_params.get("q", "")[:50]
        usuarios = selectors.solicitantes_listar(q)[:50]
        return Response(SolicitanteSerializer(usuarios, many=True).data)
