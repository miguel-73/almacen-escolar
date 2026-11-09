from django.contrib import admin

from .models import Mantenimiento


@admin.register(Mantenimiento)
class MantenimientoAdmin(admin.ModelAdmin):
    list_display = ["bien", "tipo", "estado", "fecha_programada", "tecnico", "costo"]
    list_filter = ["tipo", "estado"]
    search_fields = ["bien__codigo", "descripcion", "tecnico"]
