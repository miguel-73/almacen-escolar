from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"

    def ready(self) -> None:
        # Todo FileField o ImageField de un ModelSerializer sale como enlace firmado.
        from django.db import models
        from rest_framework import serializers

        from .archivos import ArchivoPrivado, ImagenPrivada

        mapa = serializers.ModelSerializer.serializer_field_mapping
        mapa[models.FileField] = ArchivoPrivado
        mapa[models.ImageField] = ImagenPrivada
