from django.contrib import admin

from .models import Bien, Categoria, Entrada, Marca, Movimiento, Sede, Ubicacion


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "prefijo", "activo"]
    search_fields = ["nombre", "prefijo"]


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "activo"]
    search_fields = ["nombre"]


@admin.register(Sede)
class SedeAdmin(admin.ModelAdmin):
    list_display = ["nombre", "direccion", "activo"]


@admin.register(Ubicacion)
class UbicacionAdmin(admin.ModelAdmin):
    list_display = ["nombre", "sede", "tipo", "activo"]
    list_filter = ["sede", "tipo"]


class SoloLecturaAdmin(admin.ModelAdmin):
    """Bienes, entradas y kardex se escriben por los servicios, no a mano en el admin."""

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(Entrada)
class EntradaAdmin(SoloLecturaAdmin):
    list_display = ["id", "tipo", "fecha", "origen", "registrada_por"]
    list_filter = ["tipo"]


@admin.register(Bien)
class BienAdmin(SoloLecturaAdmin):
    list_display = ["codigo", "nombre", "categoria", "estado", "ubicacion", "activo"]
    list_filter = ["categoria", "estado", "ubicacion__sede"]
    search_fields = ["codigo", "nombre", "serial"]
    list_select_related = ["categoria", "ubicacion__sede"]


@admin.register(Movimiento)
class MovimientoAdmin(SoloLecturaAdmin):
    list_display = ["bien", "tipo", "fecha", "estado", "usuario"]
    list_filter = ["tipo"]
    list_select_related = ["bien", "usuario"]
