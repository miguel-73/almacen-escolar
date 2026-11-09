from django.utils import timezone
from rest_framework import serializers

from apps.inventario.models import Bien

from .models import Mantenimiento


class MantenimientoSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(source="bien.codigo", read_only=True)
    bien_nombre = serializers.CharField(source="bien.nombre", read_only=True)
    categoria = serializers.CharField(source="bien.categoria.nombre", read_only=True)
    ubicacion = serializers.CharField(source="bien.ubicacion.__str__", read_only=True)
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    estado_final_nombre = serializers.CharField(source="get_estado_final_display", read_only=True)
    atrasado = serializers.SerializerMethodField()
    registrado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Mantenimiento
        fields = [
            "id",
            "codigo",
            "bien_nombre",
            "categoria",
            "ubicacion",
            "tipo",
            "tipo_nombre",
            "estado",
            "estado_nombre",
            "descripcion",
            "tecnico",
            "fecha_programada",
            "cada_meses",
            "iniciado_en",
            "terminado_en",
            "resultado",
            "costo",
            "estado_final",
            "estado_final_nombre",
            "atrasado",
            "registrado_por_nombre",
        ]

    def get_atrasado(self, m: Mantenimiento) -> bool:
        return (
            m.estado == Mantenimiento.Estado.PROGRAMADO
            and m.fecha_programada < timezone.localdate()
        )

    def get_registrado_por_nombre(self, m: Mantenimiento) -> str:
        return m.registrado_por.get_full_name() or m.registrado_por.get_username()


class ProgramarSerializer(serializers.Serializer):
    codigo = serializers.SlugRelatedField(
        slug_field="codigo", queryset=Bien.objects.all(), source="bien"
    )
    tipo = serializers.ChoiceField(choices=Mantenimiento.Tipo.choices)
    fecha_programada = serializers.DateField()
    descripcion = serializers.CharField(max_length=500)
    tecnico = serializers.CharField(required=False, default="", allow_blank=True, max_length=150)
    cada_meses = serializers.IntegerField(required=False, allow_null=True, default=None)

    def to_internal_value(self, datos):
        if isinstance(datos, dict) and isinstance(datos.get("codigo"), str):
            datos = {**datos, "codigo": datos["codigo"].strip().upper()}
        return super().to_internal_value(datos)


class TerminarSerializer(serializers.Serializer):
    resultado = serializers.CharField(max_length=500)
    estado_final = serializers.ChoiceField(choices=Bien.Estado.choices)
    costo = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, default=0)


class CancelarSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)


class FiltroSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(
        choices=["programado", "en_curso", "terminado", "cancelado", "atrasados"],
        required=False,
        default="",
    )
    bien = serializers.CharField(required=False, default="", max_length=20)
    tipo = serializers.ChoiceField(choices=Mantenimiento.Tipo.choices, required=False, default="")
    q = serializers.CharField(required=False, default="", max_length=100)
