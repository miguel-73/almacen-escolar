from django.contrib import admin

from .models import Firma


@admin.register(Firma)
class FirmaAdmin(admin.ModelAdmin):
    """Solo lectura: una firma no se edita."""

    list_display = ["codigo", "documento", "documento_id", "papel", "nombre", "fecha"]
    list_filter = ["documento", "papel"]
    search_fields = ["codigo", "nombre"]
    readonly_fields = [f.name for f in Firma._meta.fields]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False
