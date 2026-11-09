from django.contrib import admin

from .models import Asignacion


@admin.register(Asignacion)
class AsignacionAdmin(admin.ModelAdmin):
    """Solo lectura: las actas no se editan; se reciben bienes desde el sistema."""

    list_display = ["numero", "persona", "fecha", "entregado_por"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
