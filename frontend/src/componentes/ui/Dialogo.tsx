import { useEffect, useRef } from 'react'
import type { FormEventHandler, ReactNode } from 'react'
import { createPortal } from 'react-dom'
import type { LucideIcon } from 'lucide-react'
import { X } from 'lucide-react'

type Props = {
  titulo: string
  icono?: LucideIcon
  subtitulo?: ReactNode
  alCerrar: () => void
  /** Si se pasa, el diálogo es un formulario (Enter envía). */
  alEnviar?: FormEventHandler<HTMLFormElement>
  /** Botones del pie. */
  acciones?: ReactNode
  children: ReactNode
}

/** Ventana sobre la pantalla para una tarea corta. Se cierra con Esc o tocando afuera. */
export function Dialogo({ titulo, icono: Icono, subtitulo, alCerrar, alEnviar, acciones, children }: Props) {
  const caja = useRef<HTMLDivElement>(null)
  // Se guarda en una referencia: así el efecto corre una sola vez y el foco no salta al escribir.
  const cerrar = useRef(alCerrar)
  useEffect(() => {
    cerrar.current = alCerrar
  })

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => e.key === 'Escape' && cerrar.current()
    window.addEventListener('keydown', tecla)
    caja.current?.querySelector<HTMLElement>('input, select, textarea, button:not(.dialogo-cerrar)')?.focus()
    document.body.classList.add('sin-desplazamiento')
    return () => {
      window.removeEventListener('keydown', tecla)
      document.body.classList.remove('sin-desplazamiento')
    }
  }, [])

  const contenido = (
    <>
      <header className="dialogo-cabeza">
        {Icono && (
          <span className="dialogo-icono">
            <Icono size={20} aria-hidden />
          </span>
        )}
        <div>
          <h2>{titulo}</h2>
          {subtitulo && <p className="tenue">{subtitulo}</p>}
        </div>
        <button type="button" className="dialogo-cerrar" onClick={alCerrar} aria-label="Cerrar">
          <X size={20} aria-hidden />
        </button>
      </header>
      <div className="dialogo-cuerpo">{children}</div>
      {acciones && <footer className="dialogo-pie">{acciones}</footer>}
    </>
  )

  return createPortal(
    <div className="dialogo-velo" onMouseDown={alCerrar}>
      <div ref={caja} className="dialogo" role="dialog" aria-modal="true" aria-label={titulo} onMouseDown={(e) => e.stopPropagation()}>
        {alEnviar ? <form onSubmit={alEnviar}>{contenido}</form> : contenido}
      </div>
    </div>,
    document.body,
  )
}
