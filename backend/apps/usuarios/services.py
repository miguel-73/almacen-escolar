"""Casos de uso de usuarios: crear, modificar, asignar rol y cambiar clave."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser, Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils.text import slugify

from apps.core.exceptions import ReglaDeNegocio

from .models import Perfil, PermisosRol
from .roles import NOMBRES_ROL, PREDETERMINADAS, Rol, completar, es_administrador, es_rol


def _validar_clave(clave: str, usuario: AbstractBaseUser) -> None:
    try:
        validate_password(clave, usuario)
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages), "clave") from error


def _proteger_administradores(por: AbstractBaseUser, objetivo: AbstractBaseUser) -> None:
    if es_administrador(objetivo) and not por.is_superuser:
        raise ReglaDeNegocio("Los administradores del sistema solo los modifica un superusuario.")


def grupo_de_rol(rol: Rol | str) -> Group:
    """El grupo del rol. Los roles base se crean si faltan; los demás deben existir."""
    clave = rol.value if isinstance(rol, Rol) else rol
    if clave in Rol._value2member_map_:
        return Group.objects.get_or_create(name=clave)[0]
    grupo = Group.objects.filter(name=clave, permisos_rol__isnull=False).first()
    if grupo is None:
        raise ReglaDeNegocio("Ese rol no existe.", "rol")
    return grupo


def asignar_rol(usuario: AbstractBaseUser, rol: Rol | str) -> None:
    """Deja al usuario con un solo rol: quita los demás grupos de rol y pone el nuevo."""
    grupo = grupo_de_rol(rol)
    usuario.groups.remove(*[g for g in usuario.groups.all() if es_rol(g)])
    usuario.groups.add(grupo)


def _capacidades_validas(capacidades: list[str]) -> list[str]:
    desconocidas = sorted(set(capacidades) - set(completar(set(capacidades))))
    if desconocidas:
        raise ReglaDeNegocio(f"Permisos desconocidos: {', '.join(desconocidas)}.", "capacidades")
    return sorted(completar(set(capacidades)))


@transaction.atomic
def crear_rol(*, nombre: str, capacidades: list[str], descripcion: str = "") -> PermisosRol:
    nombre = nombre.strip()
    clave = slugify(nombre).replace("-", "_")[:140]
    if not clave:
        raise ReglaDeNegocio("Escriba el nombre del rol.", "nombre")
    if (
        PermisosRol.objects.filter(nombre__iexact=nombre).exists()
        or Group.objects.filter(name=clave).exists()
        or nombre.lower() in {n.lower() for n in NOMBRES_ROL.values()}
    ):
        raise ReglaDeNegocio("Ya existe un rol con ese nombre.", "nombre")
    grupo = Group.objects.create(name=clave)
    return PermisosRol.objects.create(
        grupo=grupo,
        nombre=nombre,
        descripcion=descripcion.strip(),
        capacidades=_capacidades_validas(capacidades),
    )


def asegurar_roles_base() -> None:
    """Los cuatro roles base existen siempre, con sus permisos predeterminados si no los tienen."""
    for rol in Rol:
        permisos_de(Group.objects.get_or_create(name=rol.value)[0])


def permisos_de(grupo: Group) -> PermisosRol:
    """Los permisos guardados del rol; si es un rol base sin guardar, sus predeterminados."""
    existente = PermisosRol.objects.filter(grupo=grupo).first()
    if existente:
        return existente
    rol = Rol(grupo.name)
    return PermisosRol.objects.create(
        grupo=grupo,
        nombre=NOMBRES_ROL[rol],
        capacidades=sorted(PREDETERMINADAS[rol]),
        base=True,
    )


@transaction.atomic
def actualizar_rol(
    *,
    grupo: Group,
    nombre: str | None = None,
    capacidades: list[str] | None = None,
    descripcion: str | None = None,
) -> PermisosRol:
    permisos = permisos_de(grupo)
    if nombre is not None and nombre.strip() != permisos.nombre:
        if PermisosRol.objects.filter(nombre__iexact=nombre.strip()).exclude(pk=grupo.pk).exists():
            raise ReglaDeNegocio("Ya existe un rol con ese nombre.", "nombre")
        permisos.nombre = nombre.strip()
    if descripcion is not None:
        permisos.descripcion = descripcion.strip()
    if capacidades is not None:
        permisos.capacidades = _capacidades_validas(capacidades)
    permisos.save()
    return permisos


@transaction.atomic
def borrar_rol(*, grupo: Group) -> None:
    if grupo.name in Rol._value2member_map_:
        raise ReglaDeNegocio("Los roles base no se pueden borrar; puede cambiar sus permisos.")
    if grupo.user_set.exists():
        raise ReglaDeNegocio("El rol tiene usuarios. Páselos a otro rol antes de borrarlo.")
    grupo.delete()


def cambiar_apariencia(*, usuario: AbstractBaseUser, **cambios: object) -> Perfil:
    """Color, tema y menú de la persona. Solo cambia lo que ella ve."""
    perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
    for campo, valor in cambios.items():
        setattr(perfil, campo, valor.lower() if campo == "color" else valor)
    perfil.save(update_fields=list(cambios) or None)
    return perfil


@transaction.atomic
def cambiar_foto_propia(*, usuario: AbstractBaseUser, foto: UploadedFile | None) -> None:
    """Pone, cambia o quita (`foto=None`) la foto del usuario; el archivo anterior se borra."""
    perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
    anterior = perfil.foto.name if perfil.foto else ""
    perfil.foto = foto or ""
    perfil.save(update_fields=["foto"])
    if anterior:
        storage = perfil.foto.storage
        transaction.on_commit(lambda: storage.delete(anterior))


@transaction.atomic
def crear_usuario(
    *,
    por: AbstractBaseUser,
    usuario: str,
    nombres: str,
    apellidos: str,
    rol: Rol | str,
    correo: str = "",
    clave: str | None = None,
    activo: bool = True,
) -> AbstractBaseUser:
    """Crea el usuario con su rol.

    Sin clave queda sin acceso: sirve para docentes que solo piden prestado.
    """
    modelo = get_user_model()
    usuario = usuario.strip().lower()
    if modelo.objects.filter(username__iexact=usuario).exists():
        raise ReglaDeNegocio("Ya existe un usuario con ese nombre.", "usuario")
    nuevo = modelo(
        username=usuario,
        first_name=nombres.strip(),
        last_name=apellidos.strip(),
        email=correo.strip(),
        is_active=activo,
    )
    if clave:
        _validar_clave(clave, nuevo)
        nuevo.set_password(clave)
    else:
        nuevo.set_unusable_password()
    nuevo.save()
    asignar_rol(nuevo, rol)
    return nuevo


@transaction.atomic
def actualizar_usuario(
    *,
    por: AbstractBaseUser,
    objetivo: AbstractBaseUser,
    nombres: str | None = None,
    apellidos: str | None = None,
    correo: str | None = None,
    rol: Rol | str | None = None,
    activo: bool | None = None,
) -> AbstractBaseUser:
    _proteger_administradores(por, objetivo)
    if objetivo.pk == por.pk and (activo is False or rol is not None):
        raise ReglaDeNegocio("No puede cambiar su propio rol ni desactivarse.")
    campos = {"first_name": nombres, "last_name": apellidos, "email": correo, "is_active": activo}
    for campo, valor in campos.items():
        if valor is not None:
            setattr(objetivo, campo, valor.strip() if isinstance(valor, str) else valor)
    objetivo.save()
    if rol is not None:
        asignar_rol(objetivo, rol)
    return objetivo


def cambiar_clave(*, por: AbstractBaseUser, objetivo: AbstractBaseUser, clave: str) -> None:
    """Pone una clave nueva. También sirve para dar acceso a quien no lo tenía."""
    _proteger_administradores(por, objetivo)
    _validar_clave(clave, objetivo)
    objetivo.set_password(clave)
    objetivo.save(update_fields=["password"])
