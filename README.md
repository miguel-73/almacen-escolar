# Almacén Escolar

Sistema de almacén e inventario para colegios: controla cada bien desde que llega hasta que se da de baja, con actas firmadas electrónicamente y rótulos con código QR.

**Demo:** https://almacen-escolar.netlify.app

![Django](https://img.shields.io/badge/Django%20REST-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Pruebas](https://img.shields.io/badge/pytest-151%20pruebas-2ea44f?logo=pytest&logoColor=white)

## Qué hace

| Módulo | Para qué sirve |
|---|---|
| Inventario | Ficha de cada bien con foto, ubicación, responsable e historial |
| Entradas | Registro de la llegada de bienes y consumibles |
| Préstamos y asignaciones | Quién tiene qué, desde cuándo y hasta cuándo |
| Firmas | Actas con firma electrónica y código de verificación |
| Rótulos | Etiquetas con código QR para imprimir y escanear con el celular |
| Mantenimientos | Seguimiento de reparaciones y revisiones de equipos |
| Consumibles | Papelería, aseo y laboratorio con existencias |
| Bajas | Retiro de bienes con su soporte |
| Reportes | Informes en PDF y Excel, y tablero con gráficas |
| Actividad | Registro de acciones con IP y dispositivo |

## Arquitectura

- `backend/`: Django 5.2 + Django REST Framework, PostgreSQL, autenticación JWT, archivos en almacenamiento S3. Un app por dominio (`inventario`, `prestamos`, `firmas`, `reportes`, ...).
- `frontend/`: React + TypeScript + Vite, instalable en el celular.
- Despliegue: API en Render y front en Netlify. Guía en [DESPLIEGUE.md](DESPLIEGUE.md); manual de uso en [MANUAL.md](MANUAL.md).

## Back

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver 8010
```

Pruebas y estilo:

```bash
.venv/bin/pytest
.venv/bin/ruff check --fix . && .venv/bin/ruff format .
```

## Front

```bash
cd frontend
pnpm install
cp .env.example .env
pnpm dev
```

`VITE_API_URL` apunta al back. Al desplegar se cambia por la URL pública.
