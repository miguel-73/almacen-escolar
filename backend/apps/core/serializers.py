from rest_framework import serializers

from .models import Institucion

LOGO_MAXIMO_MB = 2


class InstitucionSerializer(serializers.ModelSerializer):
    quitar_logo = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Institucion
        fields = ["nombre", "logo", "color", "quitar_logo", "actualizado"]
        read_only_fields = ["actualizado"]

    def validate_logo(self, logo):
        if logo and logo.size > LOGO_MAXIMO_MB * 1024 * 1024:
            raise serializers.ValidationError(f"El logo pesa más de {LOGO_MAXIMO_MB} MB.")
        return logo

    def validate_nombre(self, nombre: str) -> str:
        if not nombre.strip():
            raise serializers.ValidationError("Escriba el nombre del colegio.")
        return nombre.strip()
