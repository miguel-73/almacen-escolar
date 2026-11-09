from rest_framework import serializers

from .models import Baja, BajaItem


class BajaItemSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(source="bien.codigo")
    nombre = serializers.CharField(source="bien.nombre")
    categoria = serializers.CharField(source="bien.categoria.nombre")
    ubicacion = serializers.CharField(source="bien.ubicacion.__str__")
    estado_nombre = serializers.CharField(source="get_estado_display")

    class Meta:
        model = BajaItem
        fields = ["codigo", "nombre", "categoria", "ubicacion", "estado", "estado_nombre", "valor"]


class BajaSerializer(serializers.ModelSerializer):
    numero = serializers.CharField(read_only=True)
    motivo_nombre = serializers.CharField(source="get_motivo_display", read_only=True)
    registrada_por_nombre = serializers.SerializerMethodField()
    total_bienes = serializers.IntegerField(read_only=True)
    valor = serializers.DecimalField(max_digits=16, decimal_places=2, read_only=True)
    items = BajaItemSerializer(many=True, read_only=True)

    class Meta:
        model = Baja
        fields = [
            "id",
            "numero",
            "fecha",
            "motivo",
            "motivo_nombre",
            "descripcion",
            "autorizada_por",
            "soporte",
            "registrada_por_nombre",
            "creada",
            "total_bienes",
            "valor",
            "items",
        ]

    def get_registrada_por_nombre(self, baja: Baja) -> str:
        u = baja.registrada_por
        return u.get_full_name() or u.get_username()


class BajaCrearSerializer(serializers.Serializer):
    fecha = serializers.DateField()
    motivo = serializers.ChoiceField(choices=Baja.Motivo.choices)
    descripcion = serializers.CharField(max_length=2000)
    autorizada_por = serializers.CharField(max_length=200)
    codigos = serializers.ListField(child=serializers.CharField(max_length=20), max_length=500)

    def validate_codigos(self, codigos: list[str]) -> list[str]:
        return [c.strip().upper() for c in codigos if c.strip()]


class FiltroBajasSerializer(serializers.Serializer):
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)
    motivo = serializers.ChoiceField(choices=Baja.Motivo.choices, required=False, default="")
