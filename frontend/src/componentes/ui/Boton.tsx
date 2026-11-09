import type { ButtonHTMLAttributes, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Link } from 'react-router'

type Variante = 'primario' | 'secundario' | 'peligro' | 'enlace' | 'claro'
type Tamano = 'normal' | 'pequeno'

function clases(variante: Variante, tamano: Tamano, extra?: string): string {
  return ['boton', `boton-${variante}`, tamano === 'pequeno' && 'boton-pequeno', extra].filter(Boolean).join(' ')
}

type PropsBoton = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: Variante
  tamano?: Tamano
  icono?: LucideIcon
  /** Deshabilita el botón y muestra este texto mientras dura la acción. */
  cargando?: string | false
}

/** Botón estándar. Por defecto es `type="button"`: el de enviar formulario se declara con `type="submit"`. */
export function Boton({
  variante = 'secundario',
  tamano = 'normal',
  icono: Icono,
  cargando = false,
  type = 'button',
  className,
  disabled,
  children,
  ...resto
}: PropsBoton) {
  return (
    <button
      type={type}
      className={clases(variante, tamano, className)}
      disabled={disabled || Boolean(cargando)}
      aria-busy={Boolean(cargando)}
      {...resto}
    >
      {cargando ? <span className="girando" aria-hidden /> : Icono && <Icono size={tamano === 'pequeno' ? 15 : 17} aria-hidden />}
      {cargando || children}
    </button>
  )
}

type PropsBotonEnlace = { a: string; variante?: Variante; tamano?: Tamano; icono?: LucideIcon; children: ReactNode }

/** Enlace a otra pantalla con apariencia de botón. */
export function BotonEnlace({ a, variante = 'secundario', tamano = 'normal', icono: Icono, children }: PropsBotonEnlace) {
  return (
    <Link to={a} className={clases(variante, tamano)}>
      {Icono && <Icono size={tamano === 'pequeno' ? 15 : 17} aria-hidden />}
      {children}
    </Link>
  )
}
