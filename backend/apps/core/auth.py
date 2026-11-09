from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView


class EntrarSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        peticion = self.context["request"]._request
        # Para que el registro de actividad sepa quién inició sesión o lo intentó.
        peticion.usuario_intentado = str(attrs.get(self.username_field, ""))
        datos = super().validate(attrs)
        peticion.usuario_api = self.user
        return datos


class EntrarView(TokenObtainPairView):
    """Usuario y clave a cambio del par de tokens. Limitado a 10 intentos por minuto."""

    serializer_class = EntrarSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
