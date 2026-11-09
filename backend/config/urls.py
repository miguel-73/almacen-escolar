from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.core.auth import EntrarView
from apps.core.views import ArchivoView, HealthView, InstitucionView
from apps.usuarios.views import AparienciaView, FotoPropiaView, UsuarioActualView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/institucion/", InstitucionView.as_view(), name="institucion"),
    path("api/archivos/<str:token>/", ArchivoView.as_view(), name="archivo"),
    path("api/auth/entrar/", EntrarView.as_view(), name="entrar"),
    path("api/auth/renovar/", TokenRefreshView.as_view(), name="renovar"),
    path("api/auth/yo/", UsuarioActualView.as_view(), name="yo"),
    path("api/auth/yo/foto/", FotoPropiaView.as_view(), name="foto-propia"),
    path("api/auth/yo/apariencia/", AparienciaView.as_view(), name="apariencia"),
    path("api/inventario/", include("apps.inventario.urls")),
    path("api/prestamos/", include("apps.prestamos.urls")),
    path("api/usuarios/", include("apps.usuarios.urls")),
    path("api/reportes/", include("apps.reportes.urls")),
    path("api/consumibles/", include("apps.consumibles.urls")),
    path("api/bajas/", include("apps.bajas.urls")),
    path("api/asignaciones/", include("apps.asignaciones.urls")),
    path("api/mantenimientos/", include("apps.mantenimientos.urls")),
    path("api/firmas/", include("apps.firmas.urls")),
]
