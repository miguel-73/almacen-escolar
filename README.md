# Almacén Escolar

Sistema de almacén e inventario para colegios.

- `backend/`: Django REST + PostgreSQL
- `frontend/`: React + TypeScript + Vite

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
