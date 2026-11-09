from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AsignacionViewSet, PazYSalvoView

router = DefaultRouter()
router.register("", AsignacionViewSet, basename="asignacion")

urlpatterns = [
    path("paz-y-salvo/<int:persona_id>/", PazYSalvoView.as_view(), name="paz-y-salvo"),
    *router.urls,
]
