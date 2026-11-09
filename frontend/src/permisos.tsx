import type { ReactNode } from 'react'
import { ShieldX } from 'lucide-react'
import type { Capacidad } from './api/tipos'
import { BotonEnlace, Tarjeta, Vacio } from './componentes/ui'
import { useSesion } from './sesion'

/** Muestra el contenido solo si el usuario tiene la capacidad. Para botones y enlaces. */
export function Si({ puede, children }: { puede: Capacidad; children: ReactNode }) {
  const { usuario } = useSesion()
  return usuario?.capacidades.includes(puede) ? children : null
}

/** Protege una pantalla completa: sin la capacidad muestra el aviso en vez del contenido. */
export function ConPermiso({ puede, children }: { puede: Capacidad; children: ReactNode }) {
  const { usuario } = useSesion()
  if (usuario?.capacidades.includes(puede)) return children
  return (
    <Tarjeta>
      <Vacio icono={ShieldX}>
        Su rol no permite entrar a esta pantalla. Si la necesita, pídale a rectoría que ajuste su rol.
      </Vacio>
      <BotonEnlace a="/">Ir al tablero</BotonEnlace>
    </Tarjeta>
  )
}
