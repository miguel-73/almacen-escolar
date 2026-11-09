# Publicar Almacén Escolar (gratis y sin fecha de vencimiento)

| Pieza | Servicio | Plan |
|---|---|---|
| Página web (front) | Netlify | Gratis |
| API (back Django) | Render | Gratis (se duerme tras 15 min sin uso) |
| Base de datos PostgreSQL | Neon | Gratis, 1 GB |
| Fotos, firmas y soportes | Cloudflare R2 | Gratis, 10 GB |

Use la misma cuenta de correo en los cuatro servicios. Donde lo ofrezcan, entre con **GitHub**:
así no hay que crear una clave por servicio.

Orden: GitHub → Neon → Cloudflare R2 → Render → Netlify → ajustar Render.

---

## 0. Subir el código a GitHub

1. Cree en github.com un repositorio **privado** llamado `almacen-escolar` (sin README).
2. En la terminal, desde la carpeta del proyecto:

```bash
cd ~/Documents/Git/almacen-escolar
```

```bash
git add .
```

```bash
git commit -m "Almacén Escolar: primera versión"
```

```bash
git remote add origin https://github.com/SU_USUARIO/almacen-escolar.git
```

```bash
git push -u origin main
```

Los archivos `.env` (claves locales), `media/` y `muestras/` no se suben: están en `.gitignore`.

## 1. Base de datos en Neon

1. Entre a neon.com → **Sign up**.
2. **Create project**: nombre `almacen-escolar`, Postgres 17, región **AWS US East (N. Virginia)**
   (la misma zona que Render; así responde más rápido).
3. En **Connect**, active **Connection pooling** y copie la cadena que empieza por
   `postgresql://...` y termina en `?sslmode=require`. Es el valor de `DATABASE_URL`.
   Guárdela en un lugar seguro: lleva la clave de la base.

## 2. Archivos en Cloudflare R2

1. Entre a dash.cloudflare.com → **Sign up**.
2. Menú **R2 Object Storage** → **Activar**. Cloudflare pide una tarjeta para activar R2 aunque
   no cobre dentro de los 10 GB gratis. Si no quiere poner tarjeta, avíseme y usamos otra opción.
3. **Create bucket**: nombre `almacen-escolar-archivos`, ubicación automática. Déjelo **privado**.
4. **Manage API tokens** → **Create API token**: permiso **Object Read & Write**, solo para ese bucket.
5. Copie tres datos (se muestran una sola vez):
   - **Access Key ID** → `R2_ACCESS_KEY_ID`
   - **Secret Access Key** → `R2_SECRET_ACCESS_KEY`
   - **Endpoint** (`https://<id>.r2.cloudflarestorage.com`) → `R2_ENDPOINT`

## 3. API en Render

1. Entre a render.com → **Sign up with GitHub** y autorice el repositorio `almacen-escolar`.
2. **New** → **Blueprint** → elija el repositorio. Render lee `render.yaml` y propone el servicio
   `almacen-escolar-api` (plan Free).
3. Llene las variables que pide:

| Variable | Valor |
|---|---|
| `DATABASE_URL` | La cadena de Neon (paso 1) |
| `ALLOWED_HOSTS` | `almacen-escolar-api.onrender.com` |
| `CORS_ALLOWED_ORIGINS` | Por ahora `https://almacen-escolar.netlify.app` (se ajusta en el paso 5) |
| `CSRF_TRUSTED_ORIGINS` | `https://almacen-escolar-api.onrender.com` |
| `FRONTEND_URL` | `https://almacen-escolar.netlify.app` |
| `R2_BUCKET` | `almacen-escolar-archivos` |
| `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Los del paso 2 |
| `ADMIN_USUARIO` | El usuario del administrador, por ejemplo `rectoria` |
| `ADMIN_CORREO` | Su correo |
| `ADMIN_CLAVE` | Una clave larga (mínimo 12 caracteres). No use `admin` |
| `CARGAR_DEMO` | `1` si quiere los datos de demostración para la presentación; `0` para un colegio real |
| `DEMO_CLAVE` | Clave del usuario `almacen.demo` (solo si `CARGAR_DEMO=1`) |

`SECRET_KEY` la genera Render solo.

4. **Apply**. El primer despliegue tarda unos 5 minutos: instala, migra la base, crea el
   administrador y, si lo pidió, la demostración. Al final la API queda en
   `https://almacen-escolar-api.onrender.com` (si Render le dio otro nombre, use ese en todo).
5. Compruebe: abra `https://almacen-escolar-api.onrender.com/api/health/`. Debe decir `{"status": "ok"}`.

## 4. Página web en Netlify

1. Entre a netlify.com → **Sign up with GitHub**.
2. **Add new project** → **Import an existing project** → GitHub → `almacen-escolar`.
   Netlify lee `netlify.toml`: carpeta `frontend`, comando y carpeta `dist` ya quedan puestos.
3. En **Environment variables** agregue:
   - `VITE_API_URL` = `https://almacen-escolar-api.onrender.com`
4. **Deploy**. Luego, en **Project configuration → Change project name**, póngale
   `almacen-escolar` (queda `https://almacen-escolar.netlify.app`). Si el nombre está ocupado,
   elija otro y úselo en el paso 5.

## 5. Ajustar Render con la dirección final

Si la dirección de Netlify quedó distinta de `https://almacen-escolar.netlify.app`, en Render →
`almacen-escolar-api` → **Environment** cambie `CORS_ALLOWED_ORIGINS` y `FRONTEND_URL` por la
dirección real y guarde (Render vuelve a desplegar solo).

`FRONTEND_URL` es la dirección que llevan los QR de los rótulos: defínala antes de imprimir.

## 6. Primera entrada

1. Abra la dirección de Netlify y entre con `ADMIN_USUARIO` y `ADMIN_CLAVE`.
2. **Configuración**: nombre y escudo del colegio, sedes, ubicaciones y categorías.
3. **Usuarios y roles**: cree a las personas del colegio.
4. Para un colegio real, cambie `CARGAR_DEMO` a `0` en Render si lo había puesto en `1`.

---

## Qué esperar del plan gratis

- **La primera visita después de un rato tarda 30 a 60 segundos**: Render apaga la API tras 15
  minutos sin uso y la vuelve a encender al primer pedido. Antes de una presentación, abra el
  sistema unos minutos antes.
- Para que no se duerma, se puede crear en uptimerobot.com (gratis) un monitor que visite
  `/api/health/` cada 10 minutos. Render da 750 horas gratis al mes: alcanza para tener un solo
  servicio encendido todo el mes.
- **Cada cambio publicado**: haga `git push` y Render y Netlify vuelven a desplegar solos.
- **Respaldos**: Neon guarda el historial de la base unas horas en el plan gratis. Para un colegio
  real conviene un respaldo propio periódico (se lo puedo programar).
- Cuando un colegio lo compre y lo use todos los días, pase la API de Render al plan pagado
  (unos 7 dólares al mes) para que no se duerma. Nada más cambia.
