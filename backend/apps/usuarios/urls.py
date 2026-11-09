from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("actividad", views.ActividadView, basename="actividad")
router.register("roles", views.RolViewSet, basename="rol")
router.register("", views.UsuarioViewSet, basename="usuario")

urlpatterns = router.urls
