from django.contrib import admin

from .models import RegistroActividad


@admin.register(RegistroActividad)
class RegistroActividadAdmin(admin.ModelAdmin):
    list_display = ["fecha", "usuario", "descripcion", "codigo_respuesta", "ip"]
    list_filter = ["metodo"]
    search_fields = ["descripcion", "ruta", "usuario__username"]
    list_select_related = ["usuario"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
