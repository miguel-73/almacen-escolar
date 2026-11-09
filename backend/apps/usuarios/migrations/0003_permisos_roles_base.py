"""Carga los permisos de los cuatro roles base, iguales a los que tenían fijos en el código.

Los valores van escritos aquí (no importados) para que la migración haga siempre lo mismo.
"""

from django.db import migrations

ROLES_BASE = {
    "rectoria": (
        "Rectoría",
        [
            "actividad.ver",
            "asignaciones.ver",
            "bajas.ver",
            "configuracion.editar",
            "consumibles.ver",
            "inventario.ver",
            "mantenimientos.ver",
            "prestamos.ver",
            "prestamos.ver_todos",
            "reportes.ver",
            "usuarios.editar",
        ],
    ),
    "almacenista": (
        "Almacenista",
        [
            "asignaciones.editar",
            "asignaciones.ver",
            "bajas.editar",
            "bajas.ver",
            "configuracion.editar",
            "consumibles.editar",
            "consumibles.eliminar",
            "consumibles.ver",
            "inventario.editar",
            "inventario.eliminar",
            "inventario.ver",
            "mantenimientos.editar",
            "mantenimientos.eliminar",
            "mantenimientos.ver",
            "prestamos.editar",
            "prestamos.ver",
            "prestamos.ver_todos",
            "reportes.ver",
        ],
    ),
    "docente": (
        "Docente",
        [
            "asignaciones.ver",
            "bajas.ver",
            "consumibles.ver",
            "inventario.ver",
            "mantenimientos.ver",
            "prestamos.ver",
        ],
    ),
    "control_interno": (
        "Control interno",
        [
            "actividad.ver",
            "asignaciones.ver",
            "bajas.ver",
            "consumibles.ver",
            "inventario.ver",
            "mantenimientos.ver",
            "prestamos.ver",
            "prestamos.ver_todos",
            "reportes.ver",
        ],
    ),
}


def cargar(apps, schema_editor) -> None:
    Group = apps.get_model("auth", "Group")
    PermisosRol = apps.get_model("usuarios", "PermisosRol")
    for clave, (nombre, capacidades) in ROLES_BASE.items():
        grupo, _ = Group.objects.get_or_create(name=clave)
        PermisosRol.objects.get_or_create(
            grupo=grupo, defaults={"nombre": nombre, "capacidades": capacidades, "base": True}
        )


def quitar(apps, schema_editor) -> None:
    apps.get_model("usuarios", "PermisosRol").objects.filter(base=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("usuarios", "0002_perfil_permisosrol"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(cargar, quitar)]
