from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.validators import RegexValidator
from rest_framework import serializers

from apps.core.archivos import url_firmada
from apps.usuarios.fotos import foto_de

from .models import Perfil, RegistroActividad
from .roles import MODULOS, capacidades_de, capacidades_de_rol, es_administrador, nombre_rol, rol_de


def nombre_de(usuario) -> str:
    return (usuario.get_full_name() or usuario.get_username()) if usuario else ""


class UsuarioSerializer(serializers.ModelSerializer):
    usuario = serializers.CharField(source="username")
    nombres = serializers.CharField(source="first_name")
    apellidos = serializers.CharField(source="last_name")
    correo = serializers.CharField(source="email")
    nombre = serializers.SerializerMethodField()
    rol = serializers.SerializerMethodField()
    rol_nombre = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source="is_active")
    es_administrador = serializers.SerializerMethodField()
    puede_entrar = serializers.SerializerMethodField()
    foto = serializers.SerializerMethodField()
    ultimo_ingreso = serializers.DateTimeField(source="last_login")
    creado = serializers.DateTimeField(source="date_joined")

    class Meta:
        model = get_user_model()
        fields = [
            "id",
            "usuario",
            "nombres",
            "apellidos",
            "nombre",
            "correo",
            "rol",
            "rol_nombre",
            "activo",
            "es_administrador",
            "puede_entrar",
            "foto",
            "ultimo_ingreso",
            "creado",
        ]

    def get_nombre(self, usuario) -> str:
        return nombre_de(usuario)

    def get_rol(self, usuario) -> str:
        grupo = rol_de(usuario)
        return grupo.name if grupo else ""

    def get_rol_nombre(self, usuario) -> str:
        if es_administrador(usuario):
            return "Administrador del sistema"
        grupo = rol_de(usuario)
        return nombre_rol(grupo) if grupo else "Sin rol"

    def get_es_administrador(self, usuario) -> bool:
        return es_administrador(usuario)

    def get_puede_entrar(self, usuario) -> bool:
        return usuario.has_usable_password()

    def get_foto(self, usuario) -> str | None:
        try:
            perfil = usuario.perfil
        except Perfil.DoesNotExist:
            return None
        if not perfil.foto:
            return None
        return url_firmada(self.context.get("request"), perfil.foto)


class UsuarioActualSerializer(UsuarioSerializer):
    capacidades = serializers.SerializerMethodField()
    apariencia = serializers.SerializerMethodField()

    def get_apariencia(self, usuario) -> dict:
        try:
            p = usuario.perfil
        except Perfil.DoesNotExist:
            return {"color": "", "tema": Perfil.Tema.AUTO, "menu_plegado": False}
        return {"color": p.color, "tema": p.tema, "menu_plegado": p.menu_plegado}

    class Meta(UsuarioSerializer.Meta):
        fields = [
            "id",
            "usuario",
            "nombre",
            "rol",
            "rol_nombre",
            "es_administrador",
            "capacidades",
            "foto",
            "apariencia",
        ]

    def get_capacidades(self, usuario) -> list[str]:
        return sorted(capacidades_de(usuario))


class UsuarioCrearSerializer(serializers.Serializer):
    usuario = serializers.CharField(
        max_length=150,
        validators=[RegexValidator(r"^[\w.@+-]+$", "Solo letras, números y . @ + - _")],
    )
    nombres = serializers.CharField(max_length=150)
    apellidos = serializers.CharField(max_length=150, required=False, default="", allow_blank=True)
    correo = serializers.EmailField(required=False, default="", allow_blank=True)
    rol = serializers.CharField(max_length=150)
    clave = serializers.CharField(
        max_length=128, required=False, allow_blank=True, default="", write_only=True
    )
    activo = serializers.BooleanField(default=True)


class UsuarioActualizarSerializer(serializers.Serializer):
    nombres = serializers.CharField(max_length=150, required=False)
    apellidos = serializers.CharField(max_length=150, required=False, allow_blank=True)
    correo = serializers.EmailField(required=False, allow_blank=True)
    rol = serializers.CharField(max_length=150, required=False)
    activo = serializers.BooleanField(required=False)


class ClaveSerializer(serializers.Serializer):
    clave = serializers.CharField(max_length=128, write_only=True)


class UsuarioFiltroSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, default="", max_length=100, allow_blank=True)
    rol = serializers.CharField(required=False, default="", max_length=150, allow_blank=True)
    activo = serializers.BooleanField(required=False, allow_null=True, default=None)


class ActividadFiltroSerializer(serializers.Serializer):
    usuario = serializers.IntegerField(required=False, min_value=1)
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)
    solo_rechazadas = serializers.BooleanField(required=False, default=False)
    accion = serializers.CharField(required=False, default="", max_length=120)


class ActividadSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.SerializerMethodField()
    usuario_foto = serializers.SerializerMethodField()
    exitosa = serializers.BooleanField(read_only=True)

    class Meta:
        model = RegistroActividad
        fields = [
            "id",
            "fecha",
            "usuario",
            "usuario_nombre",
            "usuario_foto",
            "descripcion",
            "metodo",
            "ruta",
            "codigo_respuesta",
            "exitosa",
            "ip",
            "dispositivo",
        ]

    def get_usuario_foto(self, registro: RegistroActividad) -> str | None:
        return foto_de(registro.usuario)

    def get_usuario_nombre(self, registro: RegistroActividad) -> str:
        return nombre_de(registro.usuario) or "Sin sesión"


class AparienciaSerializer(serializers.Serializer):
    color = serializers.RegexField(
        r"^(#[0-9a-fA-F]{6})?$", required=False, allow_blank=True, max_length=7
    )
    tema = serializers.ChoiceField(choices=Perfil.Tema.choices, required=False)
    menu_plegado = serializers.BooleanField(required=False)


class FotoPropiaSerializer(serializers.Serializer):
    foto = serializers.ImageField()

    def validate_foto(self, foto):
        if foto.size > 3 * 1024 * 1024:
            raise serializers.ValidationError("La foto pesa más de 3 MB.")
        return foto


class RolSerializer(serializers.ModelSerializer):
    """Un rol con sus permisos y cuántas personas lo tienen."""

    clave = serializers.CharField(source="name", read_only=True)
    nombre = serializers.SerializerMethodField()
    descripcion = serializers.SerializerMethodField()
    capacidades = serializers.SerializerMethodField()
    base = serializers.SerializerMethodField()
    usuarios = serializers.IntegerField(source="total_usuarios", read_only=True)

    class Meta:
        model = Group
        fields = ["id", "clave", "nombre", "descripcion", "capacidades", "base", "usuarios"]

    def get_nombre(self, grupo) -> str:
        return nombre_rol(grupo)

    def get_descripcion(self, grupo) -> str:
        return grupo.permisos_rol.descripcion if hasattr(grupo, "permisos_rol") else ""

    def get_capacidades(self, grupo) -> list[str]:
        return sorted(capacidades_de_rol(grupo))

    def get_base(self, grupo) -> bool:
        return not hasattr(grupo, "permisos_rol") or grupo.permisos_rol.base


class RolEscrituraSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=80)
    descripcion = serializers.CharField(
        max_length=200, required=False, default="", allow_blank=True
    )
    capacidades = serializers.ListField(child=serializers.CharField(max_length=40), max_length=60)


def catalogo_permisos() -> list[dict]:
    return [
        {
            "clave": m.clave,
            "nombre": m.nombre,
            "permisos": [
                {"capacidad": p.capacidad.value, "accion": p.accion, "descripcion": p.descripcion}
                for p in m.permisos
            ],
        }
        for m in MODULOS
    ]
