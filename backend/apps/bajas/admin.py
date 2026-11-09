from django.contrib import admin

from .models import Baja


@admin.register(Baja)
class BajaAdmin(admin.ModelAdmin):
    """Solo lectura: una baja no se edita ni se borra."""

    list_display = ["numero", "fecha", "motivo", "autorizada_por", "registrada_por"]
    list_filter = ["motivo"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
