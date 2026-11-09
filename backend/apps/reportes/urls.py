from django.urls import path

from .views import CatalogoReportesView, ReporteView, TableroView

urlpatterns = [
    path("", CatalogoReportesView.as_view(), name="reportes"),
    path("tablero/", TableroView.as_view(), name="tablero"),
    path("<slug:clave>/", ReporteView.as_view(), name="reporte"),
]
