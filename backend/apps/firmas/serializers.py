from rest_framework import serializers


class GuardarFirmaSerializer(serializers.Serializer):
    """Firma dibujada (data URL PNG) o archivo con la foto o el escaneo de la firma."""

    clave = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    imagen = serializers.CharField(required=False, default="", allow_blank=True, max_length=700_000)
    archivo = serializers.ImageField(required=False)

    def validate(self, datos: dict) -> dict:
        if not datos.get("imagen") and not datos.get("archivo"):
            raise serializers.ValidationError({"imagen": ["Dibuje su firma o suba una imagen."]})
        return datos


class FirmarSerializer(serializers.Serializer):
    papel = serializers.CharField(max_length=30)
    clave = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    imagen = serializers.CharField(required=False, default="", allow_blank=True, max_length=700_000)
    usar_guardada = serializers.BooleanField(default=False)
    guardar = serializers.BooleanField(default=False)
