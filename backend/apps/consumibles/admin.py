from django.contrib import admin

from .models import Consumible, MovimientoConsumible, Solicitud


@admin.register(Consumible)
class ConsumibleAdmin(admin.ModelAdmin):
    list_display = ["nombre", "unidad", "grupo", "ubicacion", "existencia", "minimo", "activo"]
    list_filter = ["grupo", "activo"]
    search_fields = ["nombre"]
    readonly_fields = ["existencia"]


@admin.register(MovimientoConsumible)
class MovimientoConsumibleAdmin(admin.ModelAdmin):
    """Solo lectura: el kardex no se edita."""

    list_display = ["fecha", "consumible", "tipo", "cantidad", "existencia", "usuario"]
    list_filter = ["tipo"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = ["id", "solicitante", "estado", "creada", "atendida_por"]
    list_filter = ["estado"]
