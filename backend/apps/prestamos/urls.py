from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("", views.PrestamoViewSet, basename="prestamo")

urlpatterns = [
    path("solicitantes/", views.SolicitantesView.as_view(), name="solicitantes"),
    path("bien/<str:codigo>/", views.HistorialBienView.as_view(), name="historial-bien"),
    *router.urls,
]
