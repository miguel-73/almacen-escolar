import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from './api/cliente'
import type { Institucion } from './api/tipos'
import { fijarColores } from './colorMarca'

type ContextoMarca = { institucion: Institucion | null; recargar: () => void }

const Contexto = createContext<ContextoMarca>({ institucion: null, recargar: () => undefined })

/** Carga los datos del colegio una vez (también sin sesión) y aplica su color. */
export function ProveedorMarca({ children }: { children: ReactNode }) {
  const [institucion, setInstitucion] = useState<Institucion | null>(null)
  const recargar = useCallback(() => {
    api
      .get<Institucion>('/api/institucion/')
      .then((datos) => {
        setInstitucion(datos)
        fijarColores({ colegio: datos.color })
        if (datos.nombre) document.title = `Almacén Escolar · ${datos.nombre}`
      })
      .catch(() => setInstitucion(null))
  }, [])
  useEffect(recargar, [recargar])
  return <Contexto.Provider value={{ institucion, recargar }}>{children}</Contexto.Provider>
}

export const useMarca = (): ContextoMarca => useContext(Contexto)
