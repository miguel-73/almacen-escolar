from rest_framework.routers import DefaultRouter

from .views import ConsumibleViewSet, SolicitudViewSet

router = DefaultRouter()
router.register("solicitudes", SolicitudViewSet, basename="solicitud")
router.register("", ConsumibleViewSet, basename="consumible")

urlpatterns = router.urls
