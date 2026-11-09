from rest_framework.routers import DefaultRouter

from .views import BajaViewSet

router = DefaultRouter()
router.register("", BajaViewSet, basename="baja")

urlpatterns = router.urls
