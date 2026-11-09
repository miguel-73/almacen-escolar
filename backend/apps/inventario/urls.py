from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("categorias", views.CategoriaViewSet)
router.register("marcas", views.MarcaViewSet)
router.register("sedes", views.SedeViewSet)
router.register("ubicaciones", views.UbicacionViewSet)
router.register("bienes", views.BienViewSet, basename="bien")
router.register("entradas", views.EntradaViewSet, basename="entrada")

urlpatterns = [
    path("resumen/", views.ResumenView.as_view(), name="resumen"),
    path("rotulos/", views.RotulosView.as_view(), name="rotulos"),
    path("traslados/", views.TrasladoView.as_view(), name="traslados"),
    *router.urls,
]
