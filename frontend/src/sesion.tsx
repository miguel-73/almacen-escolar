import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import { api, entrar as entrarApi, restaurarSesion, tokens } from './api/cliente'
import type { Usuario } from './api/tipos'
import { Logo } from './componentes/Marca'

type Sesion = {
  usuario: Usuario | null
  entrar: (usuario: string, clave: string) => Promise<void>
  salir: () => void
  /** Pone los datos nuevos del usuario conectado (por ejemplo, después de cambiar su foto). */
  actualizar: (usuario: Usuario) => void
}

const Contexto = createContext<Sesion | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [listo, setListo] = useState(false)

  const salir = useCallback(() => {
    tokens.limpiar()
    setUsuario(null)
  }, [])

  useEffect(() => {
    tokens.alCerrarSesion(() => setUsuario(null))
    restaurarSesion()
      .then((ok) => (ok ? api.get<Usuario>('/api/auth/yo/').then(setUsuario) : undefined))
      .catch(() => tokens.limpiar())
      .finally(() => setListo(true))
  }, [])

  const entrar = useCallback(async (nombreUsuario: string, clave: string) => {
    await entrarApi(nombreUsuario, clave)
    setUsuario(await api.get<Usuario>('/api/auth/yo/'))
  }, [])

  const valor = useMemo(() => ({ usuario, entrar, salir, actualizar: setUsuario }), [usuario, entrar, salir])
  if (!listo)
    return (
      <div className="cargando-pantalla" role="status">
        <Logo tamano={48} />
        Cargando…
      </div>
    )
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

export function useSesion(): Sesion {
  const sesion = useContext(Contexto)
  if (!sesion) throw new Error('useSesion fuera de ProveedorSesion')
  return sesion
}

/** Si no hay sesión manda a entrar y, al volver, regresa a la página pedida (por ejemplo la del QR). */
export function RutaPrivada({ children }: { children: ReactNode }) {
  const { usuario } = useSesion()
  const ubicacion = useLocation()
  if (!usuario) {
    const siguiente = encodeURIComponent(ubicacion.pathname + ubicacion.search)
    return <Navigate to={`/entrar?siguiente=${siguiente}`} replace />
  }
  return children
}
