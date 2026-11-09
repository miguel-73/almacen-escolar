from django.urls import path

from . import views

urlpatterns = [
    path("verificar/<str:codigo>/", views.VerificarFirmaView.as_view(), name="verificar-firma"),
    path("mi-firma/", views.MiFirmaView.as_view(), name="mi-firma"),
    path("<str:tipo>/<int:pk>/", views.FirmasDocumentoView.as_view(), name="firmas-documento"),
]
