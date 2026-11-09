from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.inventario.models import Bien
from apps.usuarios.fotos import foto_de

from .models import Asignacion, AsignacionItem


def _nombre(usuario) -> str:
    return (usuario.get_full_name() or usuario.get_username()) if usuario else ""


class AsignacionItemSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(source="bien.codigo")
    nombre = serializers.CharField(source="bien.nombre")
    categoria = serializers.CharField(source="bien.categoria.nombre")
    ubicacion = serializers.CharField(source="bien.ubicacion.__str__")
    estado_entrega_nombre = serializers.CharField(source="get_estado_entrega_display")
    estado_devolucion_nombre = serializers.CharField(source="get_estado_devolucion_display")
    recibido_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model = AsignacionItem
        fields = [
            "codigo",
            "nombre",
            "categoria",
            "ubicacion",
            "estado_entrega",
            "estado_entrega_nombre",
            "devuelto_en",
            "estado_devolucion",
            "estado_devolucion_nombre",
            "recibido_por_nombre",
            "novedad",
        ]

    def get_recibido_por_nombre(self, item: AsignacionItem) -> str:
        return _nombre(item.recibido_por)


class AsignacionSerializer(serializers.ModelSerializer):
    numero = serializers.CharField(read_only=True)
    persona_nombre = serializers.SerializerMethodField()
    persona_foto = serializers.SerializerMethodField()
    entregado_por_nombre = serializers.SerializerMethodField()
    total_bienes = serializers.IntegerField(read_only=True)
    pendientes = serializers.IntegerField(read_only=True)
    items = AsignacionItemSerializer(many=True, read_only=True)

    class Meta:
        model = Asignacion
        fields = [
            "id",
            "numero",
            "persona",
            "persona_nombre",
            "persona_foto",
            "fecha",
            "entregado_por_nombre",
            "observaciones",
            "creada",
            "total_bienes",
            "pendientes",
            "items",
        ]

    def get_persona_nombre(self, a: Asignacion) -> str:
        return _nombre(a.persona)

    def get_persona_foto(self, a: Asignacion) -> str | None:
        return foto_de(a.persona)

    def get_entregado_por_nombre(self, a: Asignacion) -> str:
        return _nombre(a.entregado_por)


class AsignacionCrearSerializer(serializers.Serializer):
    persona = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())
    codigos = serializers.ListField(child=serializers.CharField(max_length=20), max_length=500)
    fecha = serializers.DateField(required=False)
    observaciones = serializers.CharField(
        required=False, default="", allow_blank=True, max_length=255
    )

    def validate_codigos(self, codigos: list[str]) -> list[str]:
        return [c.strip().upper() for c in codigos if c.strip()]


class RecibidoSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=20)
    estado = serializers.ChoiceField(choices=Bien.Estado.choices)
    novedad = serializers.CharField(required=False, default="", allow_blank=True, max_length=255)


class RecepcionSerializer(serializers.Serializer):
    items = RecibidoSerializer(many=True)


class FiltroAsignacionesSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=["vigentes", "cerradas"], required=False, default="")
    persona = serializers.IntegerField(required=False, min_value=1)
