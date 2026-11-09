from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from apps.inventario.models import Bien
from apps.usuarios.fotos import foto_de

from . import selectors
from .models import Prestamo, PrestamoItem


def nombre_usuario(usuario) -> str:
    return (usuario.get_full_name() or usuario.get_username()) if usuario else ""


class PrestamoCrearSerializer(serializers.Serializer):
    solicitante = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())
    fecha_limite = serializers.DateTimeField()
    codigos = serializers.ListField(
        child=serializers.CharField(max_length=20), allow_empty=False, max_length=200
    )
    observaciones = serializers.CharField(required=False, default="", allow_blank=True)


class DevolucionItemSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=20)
    estado = serializers.ChoiceField(choices=Bien.Estado.choices)
    piezas = serializers.IntegerField(min_value=0)
    novedad = serializers.CharField(max_length=255, required=False, default="", allow_blank=True)


class DevolucionSerializer(serializers.Serializer):
    items = DevolucionItemSerializer(many=True, allow_empty=False)


class PrestamoFiltroSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(
        choices=[selectors.ABIERTOS, selectors.VENCIDOS, selectors.CERRADOS],
        required=False,
        default="",
    )
    solicitante = serializers.IntegerField(required=False, min_value=1)


class PrestamoItemSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(source="bien.codigo")
    nombre = serializers.CharField(source="bien.nombre")
    estado_entrega_nombre = serializers.CharField(source="get_estado_entrega_display")
    estado_devolucion_nombre = serializers.CharField(source="get_estado_devolucion_display")
    recibido_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model = PrestamoItem
        fields = [
            "codigo",
            "nombre",
            "piezas_entregadas",
            "estado_entrega",
            "estado_entrega_nombre",
            "devuelto_en",
            "piezas_devueltas",
            "estado_devolucion",
            "estado_devolucion_nombre",
            "novedad",
            "recibido_por_nombre",
        ]

    def get_recibido_por_nombre(self, item: PrestamoItem) -> str:
        return nombre_usuario(item.recibido_por)


class PrestamoSerializer(serializers.ModelSerializer):
    solicitante_nombre = serializers.SerializerMethodField()
    solicitante_foto = serializers.SerializerMethodField()
    entregado_por_nombre = serializers.SerializerMethodField()
    pendientes = serializers.IntegerField()
    vencido = serializers.SerializerMethodField()
    items = PrestamoItemSerializer(many=True)

    class Meta:
        model = Prestamo
        fields = [
            "id",
            "solicitante",
            "solicitante_nombre",
            "solicitante_foto",
            "fecha_prestamo",
            "fecha_limite",
            "observaciones",
            "entregado_por_nombre",
            "pendientes",
            "vencido",
            "items",
        ]

    def get_solicitante_nombre(self, prestamo: Prestamo) -> str:
        return nombre_usuario(prestamo.solicitante)

    def get_solicitante_foto(self, prestamo: Prestamo) -> str | None:
        return foto_de(prestamo.solicitante)

    def get_entregado_por_nombre(self, prestamo: Prestamo) -> str:
        return nombre_usuario(prestamo.entregado_por)

    def get_vencido(self, prestamo: Prestamo) -> bool:
        return prestamo.pendientes > 0 and prestamo.fecha_limite < timezone.now()


class HistorialBienSerializer(serializers.ModelSerializer):
    prestamo = serializers.IntegerField(source="prestamo_id")
    solicitante_nombre = serializers.SerializerMethodField()
    fecha_prestamo = serializers.DateTimeField(source="prestamo.fecha_prestamo")
    fecha_limite = serializers.DateTimeField(source="prestamo.fecha_limite")
    vencido = serializers.SerializerMethodField()

    class Meta:
        model = PrestamoItem
        fields = [
            "prestamo",
            "solicitante_nombre",
            "fecha_prestamo",
            "fecha_limite",
            "devuelto_en",
            "estado_devolucion",
            "novedad",
            "vencido",
        ]

    def get_solicitante_nombre(self, item: PrestamoItem) -> str:
        return nombre_usuario(item.prestamo.solicitante)

    def get_vencido(self, item: PrestamoItem) -> bool:
        return item.devuelto_en is None and item.prestamo.fecha_limite < timezone.now()


class SolicitanteSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre = serializers.SerializerMethodField()
    foto = serializers.SerializerMethodField()

    def get_foto(self, usuario) -> str | None:
        return foto_de(usuario)

    def get_nombre(self, usuario) -> str:
        return nombre_usuario(usuario)
