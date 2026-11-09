from django.contrib import admin

from apps.inventario.admin import SoloLecturaAdmin

from .models import Prestamo, PrestamoItem


class PrestamoItemInline(admin.TabularInline):
    model = PrestamoItem
    extra = 0
    can_delete = False
    readonly_fields = [f.name for f in PrestamoItem._meta.fields]


@admin.register(Prestamo)
class PrestamoAdmin(SoloLecturaAdmin):
    list_display = ["id", "solicitante", "fecha_prestamo", "fecha_limite", "entregado_por"]
    list_select_related = ["solicitante", "entregado_por"]
    inlines = [PrestamoItemInline]
