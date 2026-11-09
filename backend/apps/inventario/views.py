from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Institucion
from apps.usuarios.roles import Capacidad

from . import selectors, services
from .models import Categoria, Marca, Sede, Ubicacion
from .rotulos import Formato, Papel, matriz_qr
from .serializers import (
    BienDetalleSerializer,
    BienFiltroSerializer,
    BienListaSerializer,
    CategoriaSerializer,
    EntradaCrearSerializer,
    EntradaSerializer,
    FotoSerializer,
    MarcaSerializer,
    MovimientoSerializer,
    RotulosSolicitudSerializer,
    SedeSerializer,
    SoporteSerializer,
    TrasladoSerializer,
    UbicacionSerializer,
)


class ParametricaViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Paramétricas: no se borran, se inactivan con `activo`. Son pocas filas: van sin paginar."""

    pagination_class = None
    capacidades = {
        "list": Capacidad.INVENTARIO_VER,
        "retrieve": Capacidad.INVENTARIO_VER,
        "create": Capacidad.CONFIGURACION_EDITAR,
        "update": Capacidad.CONFIGURACION_EDITAR,
        "partial_update": Capacidad.CONFIGURACION_EDITAR,
    }


class CategoriaViewSet(ParametricaViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class MarcaViewSet(ParametricaViewSet):
    queryset = Marca.objects.all()
    serializer_class = MarcaSerializer


class SedeViewSet(ParametricaViewSet):
    queryset = Sede.objects.all()
    serializer_class = SedeSerializer


class UbicacionViewSet(ParametricaViewSet):
    queryset = Ubicacion.objects.select_related("sede")
    serializer_class = UbicacionSerializer


class BienViewSet(viewsets.ReadOnlyModelViewSet):
    """Consulta de bienes por código, que es lo que lleva el rótulo."""

    lookup_field = "codigo"
    capacidades = {
        "foto:POST": Capacidad.INVENTARIO_EDITAR,
        "foto:DELETE": Capacidad.INVENTARIO_ELIMINAR,
        "*": Capacidad.INVENTARIO_VER,
    }

    def get_queryset(self):
        if self.action == "list":
            filtros = BienFiltroSerializer(data=self.request.query_params)
            filtros.is_valid(raise_exception=True)
            d = filtros.validated_data
            return selectors.bienes_listar(
                q=d["q"],
                categoria_id=d.get("categoria"),
                ubicacion_id=d.get("ubicacion"),
                sede_id=d.get("sede"),
                estado=d["estado"],
                incluir_inactivos=d["incluir_inactivos"],
            )
        return selectors.bien_detalle_qs()

    def get_serializer_class(self):
        return BienListaSerializer if self.action == "list" else BienDetalleSerializer

    @action(detail=True, methods=["get"])
    def rotulo(self, request: Request, codigo: str) -> Response:
        """Lo que lleva el rótulo de este bien, con el QR real, para verlo en la ficha."""
        bien = self.get_object()
        url = services.url_ficha(bien.codigo)
        return Response(
            {
                "codigo": bien.codigo,
                "nombre": bien.nombre,
                "ubicacion": str(bien.ubicacion),
                "institucion": Institucion.actual().nombre,
                "url": url,
                "qr": matriz_qr(url),
            }
        )

    @action(detail=True, methods=["post", "delete"], parser_classes=[MultiPartParser])
    def foto(self, request: Request, codigo: str) -> Response:
        """POST con la foto (multipart) la pone o la cambia; DELETE la quita."""
        bien = self.get_object()
        if request.method == "DELETE":
            services.cambiar_foto(bien=bien, foto=None)
        else:
            entrada = FotoSerializer(data=request.data)
            entrada.is_valid(raise_exception=True)
            services.cambiar_foto(bien=bien, foto=entrada.validated_data["foto"])
        bien = selectors.bien_detalle_qs().get(pk=bien.pk)
        return Response(BienDetalleSerializer(bien, context={"request": request}).data)

    @action(detail=True, methods=["get"])
    def movimientos(self, request: Request, codigo: str) -> Response:
        bien = self.get_object()
        return Response(MovimientoSerializer(selectors.movimientos_de_bien(bien), many=True).data)


class EntradaViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = EntradaSerializer
    capacidades = {
        "list": Capacidad.INVENTARIO_VER,
        "retrieve": Capacidad.INVENTARIO_VER,
        "create": Capacidad.INVENTARIO_EDITAR,
        "soporte": Capacidad.INVENTARIO_EDITAR,
    }

    def get_queryset(self):
        return selectors.entradas_listar()

    def create(self, request: Request) -> Response:
        entrada_in = EntradaCrearSerializer(data=request.data)
        entrada_in.is_valid(raise_exception=True)
        datos = entrada_in.validated_data
        items = [services.ItemEntrada(**item) for item in datos.pop("items")]
        entrada = services.registrar_entrada(usuario=request.user, items=items, **datos)
        salida = get_object_or_404(self.get_queryset(), pk=entrada.pk)
        return Response(EntradaSerializer(salida).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def soporte(self, request: Request, pk: str) -> Response:
        entrada = self.get_object()
        archivo_in = SoporteSerializer(data=request.data)
        archivo_in.is_valid(raise_exception=True)
        services.adjuntar_soporte(entrada=entrada, archivo=archivo_in.validated_data["archivo"])
        return Response(EntradaSerializer(self.get_object()).data)


class ResumenView(APIView):
    capacidades = {"*": Capacidad.INVENTARIO_VER}

    def get(self, request: Request) -> Response:
        return Response(selectors.resumen_inventario())


class RotulosView(APIView):
    """PDF de rótulos: hoja carta de 30 o una etiqueta por página para impresora de rollo."""

    capacidades = {"*": Capacidad.INVENTARIO_EDITAR}

    def post(self, request: Request) -> HttpResponse:
        solicitud = RotulosSolicitudSerializer(data=request.data)
        solicitud.is_valid(raise_exception=True)
        d = solicitud.validated_data
        bienes = selectors.bienes_para_rotulos(
            codigos=d.get("codigos"), entrada_id=d.get("entrada"), ubicacion_id=d.get("ubicacion")
        )
        pdf = services.generar_rotulos(
            bienes=bienes,
            formato=Formato(d["formato"]),
            inicio=d["inicio"],
            codigos_pedidos=d.get("codigos"),
            papel=Papel(d["papel"]),
        )
        respuesta = HttpResponse(pdf, content_type="application/pdf")
        respuesta["Content-Disposition"] = 'inline; filename="rotulos.pdf"'
        return respuesta


class TrasladoView(APIView):
    """Mueve bienes a otra ubicación. Responde los bienes ya con su ubicación nueva."""

    capacidades = {"*": Capacidad.INVENTARIO_EDITAR}

    def post(self, request: Request) -> Response:
        entrada = TrasladoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        bienes = services.trasladar_bienes(usuario=request.user, **entrada.validated_data)
        return Response(BienListaSerializer(bienes, many=True).data)
