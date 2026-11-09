#!/usr/bin/env bash
# Construcción en Render: dependencias, estáticos del admin, migraciones y primer administrador.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py preparar_produccion
