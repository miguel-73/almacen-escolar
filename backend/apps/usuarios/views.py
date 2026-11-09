from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from . import selectors, services
from .roles import Capacidad
from .serializers import (
    ActividadFiltroSerializer,
    ActividadSerializer,
    AparienciaSerializer,
    ClaveSerializer,
    FotoPropiaSerializer,
    RolEscrituraSerializer,
    RolSerializer,
    UsuarioActualizarSerializer,
    UsuarioActualSerializer,
    UsuarioCrearSerializer,
    UsuarioFiltroSerializer,
    UsuarioSerializer,
    catalogo_permisos,
)


class UsuarioActualView(APIView):
    """Quién está conectado, su rol y qué puede hacer. El front arma el menú con esto."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(UsuarioActualSerializer(request.user, context={"request": request}).data)


class AparienciaView(APIView):
    """Cada quien elige su color, su tema y si quiere el menú plegado."""

    permission_classes = [IsAuthenticated]

    def patch(self, request: Request) -> Response:
        entrada = AparienciaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.cambiar_apariencia(usuario=request.user, **entrada.validated_data)
        usuario = selectors.usuarios_listar().get(pk=request.user.pk)
        return Response(UsuarioActualSerializer(usuario, context={"request": request}).data)


class FotoPropiaView(APIView):
    """Cada quien pone o quita su foto (se ve en el menú y en la lista de usuarios)."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request: Request) -> Response:
        entrada = FotoPropiaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.cambiar_foto_propia(usuario=request.user, foto=entrada.validated_data["foto"])
        return self._responder(request)

    def delete(self, request: Request) -> Response:
        services.cambiar_foto_propia(usuario=request.user, foto=None)
        return self._responder(request)

    def _responder(self, request: Request) -> Response:
        usuario = selectors.usuarios_listar().get(pk=request.user.pk)
        return Response(UsuarioActualSerializer(usuario, context={"request": request}).data)


class UsuarioViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = UsuarioSerializer
    capacidades = {"*": Capacidad.USUARIOS_EDITAR}

    def get_queryset(self):
        if self.action != "list":
            return selectors.usuarios_listar()
        filtros = UsuarioFiltroSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        return selectors.usuarios_listar(**filtros.validated_data)

    def _responder(self, usuario_id: int, codigo: int = status.HTTP_200_OK) -> Response:
        usuario = selectors.usuarios_listar().get(pk=usuario_id)
        return Response(
            UsuarioSerializer(usuario, context={"request": self.request}).data, status=codigo
        )

    def create(self, request: Request) -> Response:
        entrada = UsuarioCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        nuevo = services.crear_usuario(
            por=request.user, **{**datos, "clave": datos["clave"] or None}
        )
        return self._responder(nuevo.pk, status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        entrada = UsuarioActualizarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        services.actualizar_usuario(por=request.user, objetivo=self.get_object(), **datos)
        return self._responder(int(pk))

    @action(detail=True, methods=["post"])
    def clave(self, request: Request, pk: str) -> Response:
        entrada = ClaveSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.cambiar_clave(
            por=request.user, objetivo=self.get_object(), clave=entrada.validated_data["clave"]
        )
        return self._responder(int(pk))


class RolViewSet(viewsets.GenericViewSet):
    """Roles con sus permisos. Los base no se borran; los del colegio sí, si no tienen gente."""

    serializer_class = RolSerializer
    capacidades = {"*": Capacidad.USUARIOS_EDITAR}

    def get_queryset(self):
        return selectors.roles_listar()

    def list(self, request: Request) -> Response:
        # Instalación nueva: los roles base aparecen aunque nadie los tenga todavía.
        services.asegurar_roles_base()
        return Response(
            {
                "roles": RolSerializer(self.get_queryset(), many=True).data,
                "modulos": catalogo_permisos(),
            }
        )

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        return Response(RolSerializer(self.get_queryset().get(pk=pk)).data, status=codigo)

    def create(self, request: Request) -> Response:
        entrada = RolEscrituraSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        permisos = services.crear_rol(**entrada.validated_data)
        return self._responder(permisos.grupo_id, status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        entrada = RolEscrituraSerializer(data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        services.actualizar_rol(grupo=self.get_object(), **entrada.validated_data)
        return self._responder(int(pk))

    def destroy(self, request: Request, pk: str) -> Response:
        services.borrar_rol(grupo=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeADiez(PageNumberPagination):
    page_size = 10


class ActividadView(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ActividadSerializer
    pagination_class = DeADiez
    capacidades = {"*": Capacidad.ACTIVIDAD_VER}

    @action(detail=False, methods=["get"])
    def acciones(self, request: Request) -> Response:
        return Response(selectors.acciones_registradas())

    def get_queryset(self):
        filtros = ActividadFiltroSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        return selectors.actividad_listar(**filtros.validated_data)
