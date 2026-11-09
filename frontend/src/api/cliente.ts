const API_URL = import.meta.env.VITE_API_URL
const CLAVE_REFRESH = 'almacen.refresh'

/** Error de la API con los mensajes por campo que devuelve el back. */
export class ErrorApi extends Error {
  readonly estado: number
  readonly campos: Record<string, string[]>

  constructor(estado: number, cuerpo: unknown) {
    const campos = normalizar(cuerpo)
    super(Object.values(campos).flat().join(' ') || `Error ${estado}`)
    this.estado = estado
    this.campos = campos
  }
}

function normalizar(cuerpo: unknown): Record<string, string[]> {
  if (!cuerpo || typeof cuerpo !== 'object') return {}
  const salida: Record<string, string[]> = {}
  for (const [campo, valor] of Object.entries(cuerpo)) {
    if (Array.isArray(valor)) {
      salida[campo] = valor.map((v) => (typeof v === 'string' ? v : JSON.stringify(v)))
    } else if (typeof valor === 'string') {
      salida[campo] = [valor]
    } else if (valor && typeof valor === 'object') {
      salida[campo] = Object.values(normalizar(valor)).flat()
    }
  }
  return salida
}

let access: string | null = null
let alCerrarSesion: () => void = () => {}

// ponytail: el refresh vive en localStorage; pasar a cookie httpOnly si se exige más blindaje.
export const tokens = {
  guardar(nuevoAccess: string, refresh?: string) {
    access = nuevoAccess
    if (refresh) localStorage.setItem(CLAVE_REFRESH, refresh)
  },
  limpiar() {
    access = null
    localStorage.removeItem(CLAVE_REFRESH)
  },
  hayRefresh: () => localStorage.getItem(CLAVE_REFRESH) !== null,
  alCerrarSesion(fn: () => void) {
    alCerrarSesion = fn
  },
}

let renovando: Promise<boolean> | null = null

async function renovar(): Promise<boolean> {
  const refresh = localStorage.getItem(CLAVE_REFRESH)
  if (!refresh) return false
  renovando ??= fetch(`${API_URL}/api/auth/renovar/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  })
    .then(async (r) => {
      if (!r.ok) return false
      tokens.guardar((await r.json()).access)
      return true
    })
    .catch(() => false)
    .finally(() => {
      renovando = null
    })
  return renovando
}

type Opciones = { metodo?: string; cuerpo?: unknown; parametros?: Record<string, unknown> }

async function pedir(ruta: string, { metodo = 'GET', cuerpo, parametros }: Opciones = {}) {
  const url = new URL(`${API_URL}${ruta}`)
  for (const [clave, valor] of Object.entries(parametros ?? {})) {
    if (valor !== undefined && valor !== null && valor !== '') url.searchParams.set(clave, String(valor))
  }
  const esFormulario = cuerpo instanceof FormData
  const enviar = () =>
    fetch(url, {
      method: metodo,
      headers: {
        ...(cuerpo !== undefined && !esFormulario ? { 'Content-Type': 'application/json' } : {}),
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
      },
      body: esFormulario ? cuerpo : cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
    })

  let respuesta = await enviar()
  if (respuesta.status === 401 && (await renovar())) respuesta = await enviar()
  if (respuesta.status === 401) {
    tokens.limpiar()
    alCerrarSesion()
  }
  if (!respuesta.ok) {
    const cuerpoError = await respuesta.json().catch(() => null)
    throw new ErrorApi(respuesta.status, cuerpoError)
  }
  return respuesta
}

export const api = {
  get: async <T>(ruta: string, parametros?: Record<string, unknown>): Promise<T> =>
    (await pedir(ruta, { parametros })).json(),
  post: async <T>(ruta: string, cuerpo: unknown): Promise<T> =>
    (await pedir(ruta, { metodo: 'POST', cuerpo })).json(),
  patch: async <T>(ruta: string, cuerpo: unknown): Promise<T> =>
    (await pedir(ruta, { metodo: 'PATCH', cuerpo })).json(),
  /** POST multipart para subir archivos. */
  subir: async <T>(ruta: string, formulario: FormData): Promise<T> =>
    (await pedir(ruta, { metodo: 'POST', cuerpo: formulario })).json(),
  /** DELETE; devuelve lo que responda el back (por ejemplo el bien sin foto). */
  borrar: async <T>(ruta: string): Promise<T> => (await pedir(ruta, { metodo: 'DELETE' })).json(),
  /** DELETE que no devuelve nada (204). */
  eliminar: async (ruta: string): Promise<void> => {
    await pedir(ruta, { metodo: 'DELETE' })
  },
  /** PATCH multipart, para formularios con archivos. */
  subirCambios: async <T>(ruta: string, formulario: FormData): Promise<T> =>
    (await pedir(ruta, { metodo: 'PATCH', cuerpo: formulario })).json(),
  /** GET que devuelve un archivo (Excel o PDF de un reporte). */
  descargar: async (ruta: string, parametros?: Record<string, unknown>): Promise<Blob> =>
    (await pedir(ruta, { parametros })).blob(),
  /** POST que devuelve un archivo (por ejemplo el PDF de rótulos). */
  archivo: async (ruta: string, cuerpo: unknown): Promise<Blob> =>
    (await pedir(ruta, { metodo: 'POST', cuerpo })).blob(),
}

export async function entrar(usuario: string, clave: string): Promise<void> {
  const respuesta = await fetch(`${API_URL}/api/auth/entrar/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: usuario, password: clave }),
  })
  if (respuesta.status === 401) throw new Error('Usuario o clave incorrectos.')
  if (respuesta.status === 429) throw new Error('Demasiados intentos. Espere un minuto.')
  if (!respuesta.ok) throw new Error('No fue posible entrar. Intente de nuevo.')
  const { access: nuevoAccess, refresh } = await respuesta.json()
  tokens.guardar(nuevoAccess, refresh)
}

export async function restaurarSesion(): Promise<boolean> {
  return tokens.hayRefresh() && renovar()
}
