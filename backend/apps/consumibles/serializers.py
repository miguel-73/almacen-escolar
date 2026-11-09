from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.usuarios.fotos import foto_de

from .models import Consumible, MovimientoConsumible, Solicitud, SolicitudItem
from .selectors import NOMBRES_ESTADO


def _nombre(usuario) -> str:
    return (usuario.get_full_name() or usuario.get_username()) if usuario else ""


class ConsumibleSerializer(serializers.ModelSerializer):
    grupo_nombre = serializers.CharField(source="get_grupo_display", read_only=True)
    ubicacion_nombre = serializers.CharField(source="ubicacion.__str__", read_only=True)
    estado_stock = serializers.CharField(read_only=True, default="")
    estado_nombre = serializers.SerializerMethodField()
    existencia_inicial = serializers.IntegerField(write_only=True, min_value=0, default=0)

    class Meta:
        model = Consumible
        fields = [
            "id",
            "nombre",
            "grupo",
            "grupo_nombre",
            "unidad",
            "ubicacion",
            "ubicacion_nombre",
            "existencia",
            "minimo",
            "activo",
            "estado_stock",
            "estado_nombre",
            "existencia_inicial",
        ]
        read_only_fields = ["existencia"]

    def get_estado_nombre(self, consumible: Consumible) -> str:
        return NOMBRES_ESTADO.get(getattr(consumible, "estado_stock", ""), "")


class FiltroConsumiblesSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, default="", max_length=100)
    grupo = serializers.ChoiceField(choices=Consumible.Grupo.choices, required=False, default="")
    ubicacion = serializers.IntegerField(required=False, min_value=1)
    estado = serializers.ChoiceField(
        choices=["agotado", "bajo", "en_minimo", "suficiente", "por_pedir"],
        required=False,
        default="",
    )
    incluir_inactivos = serializers.BooleanField(required=False, default=False)


class MovimientoSerializer(serializers.ModelSerializer):
    tipo_nombre = serializers.CharField(source="get_tipo_display")
    usuario_nombre = serializers.SerializerMethodField()
    receptor_nombre = serializers.SerializerMethodField()

    class Meta:
        model = MovimientoConsumible
        fields = [
            "id",
            "tipo",
            "tipo_nombre",
            "cantidad",
            "existencia",
            "fecha",
            "detalle",
            "usuario_nombre",
            "receptor_nombre",
            "solicitud",
        ]

    def get_usuario_nombre(self, m: MovimientoConsumible) -> str:
        return _nombre(m.usuario)

    def get_receptor_nombre(self, m: MovimientoConsumible) -> str:
        return _nombre(m.receptor)


class MovimientoCrearSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=MovimientoConsumible.Tipo.choices)
    cantidad = serializers.IntegerField(min_value=0, max_value=100_000)
    detalle = serializers.CharField(required=False, default="", allow_blank=True, max_length=255)
    receptor = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.filter(is_active=True), required=False, allow_null=True
    )


class SolicitudItemSerializer(serializers.ModelSerializer):
    consumible_nombre = serializers.CharField(source="consumible.nombre")
    unidad = serializers.CharField(source="consumible.unidad")
    disponible = serializers.IntegerField(source="consumible.existencia")

    class Meta:
        model = SolicitudItem
        fields = [
            "id",
            "consumible",
            "consumible_nombre",
            "unidad",
            "disponible",
            "cantidad",
            "entregada",
        ]


class SolicitudSerializer(serializers.ModelSerializer):
    solicitante_nombre = serializers.SerializerMethodField()
    solicitante_foto = serializers.SerializerMethodField()
    atendida_por_nombre = serializers.SerializerMethodField()
    estado_nombre = serializers.CharField(source="get_estado_display")
    items = SolicitudItemSerializer(many=True)

    class Meta:
        model = Solicitud
        fields = [
            "id",
            "solicitante",
            "solicitante_nombre",
            "solicitante_foto",
            "estado",
            "estado_nombre",
            "observaciones",
            "creada",
            "atendida_por_nombre",
            "atendida_en",
            "respuesta",
            "items",
        ]

    def get_solicitante_nombre(self, s: Solicitud) -> str:
        return _nombre(s.solicitante)

    def get_solicitante_foto(self, s: Solicitud) -> str | None:
        return foto_de(s.solicitante)

    def get_atendida_por_nombre(self, s: Solicitud) -> str:
        return _nombre(s.atendida_por)


class PedidoSerializer(serializers.Serializer):
    consumible = serializers.PrimaryKeyRelatedField(queryset=Consumible.objects.all())
    cantidad = serializers.IntegerField(min_value=1, max_value=10_000)


class SolicitudCrearSerializer(serializers.Serializer):
    items = PedidoSerializer(many=True)
    observaciones = serializers.CharField(
        required=False, default="", allow_blank=True, max_length=255
    )


class EntregaSerializer(serializers.Serializer):
    item = serializers.IntegerField()
    cantidad = serializers.IntegerField(min_value=0)


class DespachoSerializer(serializers.Serializer):
    entregas = EntregaSerializer(many=True)
    nota = serializers.CharField(required=False, default="", allow_blank=True, max_length=255)


class RechazoSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=255)


class FiltroSolicitudesSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=Solicitud.Estado.choices, required=False, default="")
