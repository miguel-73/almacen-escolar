from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from .models import Bien, Categoria, Entrada, Marca, Movimiento, Sede, Ubicacion
from .rotulos import Formato, Papel


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre", "prefijo", "activo"]

    def validate_prefijo(self, valor: str) -> str:
        valor = valor.strip().upper()
        if not valor.isalnum():
            raise serializers.ValidationError("Solo letras y números.")
        if self.instance and self.instance.prefijo != valor and self.instance.bienes.exists():
            raise serializers.ValidationError("La categoría ya tiene bienes; su prefijo no cambia.")
        return valor


class MarcaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Marca
        fields = ["id", "nombre", "activo"]


class SedeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sede
        fields = ["id", "nombre", "direccion", "activo"]


class UbicacionSerializer(serializers.ModelSerializer):
    sede_nombre = serializers.CharField(source="sede.nombre", read_only=True)
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = Ubicacion
        fields = ["id", "sede", "sede_nombre", "nombre", "tipo", "tipo_nombre", "activo"]


class BienListaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre")
    marca_nombre = serializers.CharField(source="marca.nombre", default="")
    ubicacion_nombre = serializers.CharField(source="ubicacion.__str__")
    estado_nombre = serializers.CharField(source="get_estado_display")
    responsable_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Bien
        fields = [
            "id",
            "codigo",
            "nombre",
            "categoria",
            "categoria_nombre",
            "marca_nombre",
            "modelo",
            "serial",
            "estado",
            "estado_nombre",
            "ubicacion",
            "ubicacion_nombre",
            "responsable_nombre",
            "activo",
            "foto",
        ]

    def get_responsable_nombre(self, bien: Bien) -> str:
        return bien.responsable.get_full_name() if bien.responsable else ""


class BienDetalleSerializer(BienListaSerializer):
    entrada_tipo = serializers.CharField(source="entrada.get_tipo_display")
    baja = serializers.SerializerMethodField()
    entrada_fecha = serializers.DateField(source="entrada.fecha")
    entrada_origen = serializers.CharField(source="entrada.origen")

    class Meta(BienListaSerializer.Meta):
        fields = BienListaSerializer.Meta.fields + [
            "especificaciones",
            "valor",
            "piezas",
            "entrada",
            "entrada_tipo",
            "entrada_fecha",
            "entrada_origen",
            "creado",
            "baja",
        ]

    def get_baja(self, bien: Bien) -> dict | None:
        """Si el bien se dio de baja, con qué acta y por qué."""
        item = getattr(bien, "baja_item", None)
        if item is None:
            return None
        baja = item.baja
        return {
            "id": baja.id,
            "numero": baja.numero,
            "fecha": baja.fecha,
            "motivo": baja.get_motivo_display(),
        }


class MovimientoSerializer(serializers.ModelSerializer):
    tipo_nombre = serializers.CharField(source="get_tipo_display")
    estado_nombre = serializers.CharField(source="get_estado_display")
    ubicacion_origen_nombre = serializers.CharField(source="ubicacion_origen", default="")
    ubicacion_destino_nombre = serializers.CharField(source="ubicacion_destino", default="")
    usuario_nombre = serializers.CharField(source="usuario.get_username")

    class Meta:
        model = Movimiento
        fields = [
            "id",
            "fecha",
            "tipo",
            "tipo_nombre",
            "estado",
            "estado_nombre",
            "ubicacion_origen_nombre",
            "ubicacion_destino_nombre",
            "detalle",
            "usuario_nombre",
        ]


class BienFiltroSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, default="", max_length=100)
    categoria = serializers.IntegerField(required=False, min_value=1)
    ubicacion = serializers.IntegerField(required=False, min_value=1)
    sede = serializers.IntegerField(required=False, min_value=1)
    estado = serializers.ChoiceField(choices=Bien.Estado.choices, required=False, default="")
    incluir_inactivos = serializers.BooleanField(required=False, default=False)


class ItemEntradaSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150)
    categoria = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.all())
    ubicacion = serializers.PrimaryKeyRelatedField(queryset=Ubicacion.objects.all())
    cantidad = serializers.IntegerField(default=1)
    marca = serializers.PrimaryKeyRelatedField(
        queryset=Marca.objects.all(), required=False, allow_null=True, default=None
    )
    modelo = serializers.CharField(max_length=100, required=False, default="", allow_blank=True)
    especificaciones = serializers.CharField(required=False, default="", allow_blank=True)
    piezas = serializers.IntegerField(min_value=1, default=1)
    valor_unitario = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False, default=0
    )
    estado = serializers.ChoiceField(choices=Bien.Estado.choices, default=Bien.Estado.BUENO)
    seriales = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False, default=list
    )


class EntradaCrearSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=Entrada.Tipo.choices)
    fecha = serializers.DateField()
    origen = serializers.CharField(max_length=200)
    documento_referencia = serializers.CharField(
        max_length=100, required=False, default="", allow_blank=True
    )
    observaciones = serializers.CharField(required=False, default="", allow_blank=True)
    items = ItemEntradaSerializer(many=True, allow_empty=False)


class EntradaSerializer(serializers.ModelSerializer):
    tipo_nombre = serializers.CharField(source="get_tipo_display")
    registrada_por_nombre = serializers.CharField(source="registrada_por.get_username")
    total_bienes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Entrada
        fields = [
            "id",
            "tipo",
            "tipo_nombre",
            "fecha",
            "origen",
            "documento_referencia",
            "observaciones",
            "soporte",
            "registrada_por_nombre",
            "total_bienes",
            "creada",
        ]


class SoporteSerializer(serializers.Serializer):
    archivo = serializers.FileField(
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])]
    )

    def validate_archivo(self, archivo):
        if archivo.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("El archivo supera 10 MB.")
        return archivo


class RotulosSolicitudSerializer(serializers.Serializer):
    """Un solo criterio: códigos sueltos (reimpresión), una entrada o una ubicación."""

    codigos = serializers.ListField(
        child=serializers.CharField(max_length=20), required=False, max_length=1000
    )
    entrada = serializers.IntegerField(required=False, min_value=1)
    ubicacion = serializers.IntegerField(required=False, min_value=1)
    formato = serializers.ChoiceField(choices=[f.value for f in Formato], default=Formato.QR)
    inicio = serializers.IntegerField(min_value=1, max_value=30, default=1)
    papel = serializers.ChoiceField(choices=[p.value for p in Papel], default=Papel.CARTA_30)

    def validate(self, datos: dict) -> dict:
        criterios = [c for c in ("codigos", "entrada", "ubicacion") if datos.get(c)]
        if len(criterios) != 1:
            raise serializers.ValidationError("Indique solo uno: codigos, entrada o ubicacion.")
        return datos


class TrasladoSerializer(serializers.Serializer):
    codigos = serializers.ListField(
        child=serializers.CharField(max_length=20), allow_empty=False, max_length=500
    )
    destino = serializers.PrimaryKeyRelatedField(queryset=Ubicacion.objects.select_related("sede"))
    motivo = serializers.CharField(max_length=200, required=False, default="", allow_blank=True)


FOTO_MAXIMA_MB = 5


class FotoSerializer(serializers.Serializer):
    foto = serializers.ImageField()

    def validate_foto(self, foto):
        if foto.size > FOTO_MAXIMA_MB * 1024 * 1024:
            raise serializers.ValidationError(f"La foto pesa más de {FOTO_MAXIMA_MB} MB.")
        return foto
