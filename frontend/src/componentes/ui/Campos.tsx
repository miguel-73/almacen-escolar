import { useId } from 'react'
import type { ChangeEvent, InputHTMLAttributes, ReactNode, Ref, SelectHTMLAttributes, TextareaHTMLAttributes } from 'react'
import { Selector, SelectorFecha } from './Selectores'

/** Los selectores propios avisan con el valor; los formularios esperan un evento como el nativo. */
function evento<T extends HTMLInputElement | HTMLSelectElement>(valor: string): ChangeEvent<T> {
  const destino = { value: valor } as T
  return { target: destino, currentTarget: destino } as ChangeEvent<T>
}

type Base = {
  etiqueta: string
  ayuda?: ReactNode
  error?: string
  /** Ocupa todo el ancho de la rejilla de campos. */
  ancho?: boolean
}

function Envoltura({
  id,
  etiqueta,
  ayuda,
  error,
  ancho,
  children,
}: Base & { id: string; children: ReactNode }) {
  return (
    <div className={`campo ${ancho ? 'campo-ancho' : ''} ${error ? 'campo-con-error' : ''}`}>
      <label htmlFor={id}>{etiqueta}</label>
      {children}
      {error ? (
        <span className="campo-error" id={`${id}-error`}>
          {error}
        </span>
      ) : (
        ayuda && (
          <span className="campo-ayuda" id={`${id}-ayuda`}>
            {ayuda}
          </span>
        )
      )}
    </div>
  )
}

function describir(id: string, error?: string, ayuda?: ReactNode) {
  return {
    'aria-invalid': error ? true : undefined,
    'aria-describedby': error ? `${id}-error` : ayuda ? `${id}-ayuda` : undefined,
  }
}

export function CampoTexto({
  etiqueta,
  ayuda,
  error,
  ancho,
  id,
  ref,
  ...resto
}: Base & InputHTMLAttributes<HTMLInputElement> & { ref?: Ref<HTMLInputElement> }) {
  const generado = useId()
  const idCampo = id ?? generado
  const { type, value, onChange, min, max, required, disabled, placeholder } = resto
  if (type === 'date' || type === 'datetime-local')
    return (
      <Envoltura id={idCampo} etiqueta={etiqueta} ayuda={ayuda} error={error} ancho={ancho}>
        <SelectorFecha
          id={idCampo}
          {...describir(idCampo, error, ayuda)}
          conHora={type === 'datetime-local'}
          value={String(value ?? '')}
          min={min === undefined ? undefined : String(min)}
          max={max === undefined ? undefined : String(max)}
          required={required}
          disabled={disabled}
          placeholder={placeholder}
          alCambiar={(v) => onChange?.(evento<HTMLInputElement>(v))}
        />
      </Envoltura>
    )
  return (
    <Envoltura id={idCampo} etiqueta={etiqueta} ayuda={ayuda} error={error} ancho={ancho}>
      <input id={idCampo} ref={ref} {...describir(idCampo, error, ayuda)} {...resto} />
    </Envoltura>
  )
}

export type Opcion = { valor: string | number; nombre: string }

type PropsSelector = Base &
  SelectHTMLAttributes<HTMLSelectElement> & {
    opciones: Opcion[]
    /** Primera opción vacía, por ejemplo "Seleccione" o "Todas". */
    vacia?: string
  }

export function CampoSelector({ etiqueta, ayuda, error, ancho, id, opciones, vacia, ...resto }: PropsSelector) {
  const generado = useId()
  const idCampo = id ?? generado
  return (
    <Envoltura id={idCampo} etiqueta={etiqueta} ayuda={ayuda} error={error} ancho={ancho}>
      <Selector
        id={idCampo}
        {...describir(idCampo, error, ayuda)}
        value={resto.value}
        opciones={opciones}
        vacia={vacia}
        name={resto.name}
        required={resto.required}
        disabled={resto.disabled}
        alCambiar={(v) => resto.onChange?.(evento<HTMLSelectElement>(v))}
      />
    </Envoltura>
  )
}

export function CampoArea({ etiqueta, ayuda, error, ancho = true, id, ...resto }: Base & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const generado = useId()
  const idCampo = id ?? generado
  return (
    <Envoltura id={idCampo} etiqueta={etiqueta} ayuda={ayuda} error={error} ancho={ancho}>
      <textarea id={idCampo} rows={2} {...describir(idCampo, error, ayuda)} {...resto} />
    </Envoltura>
  )
}

/** Rejilla que acomoda los campos en columnas según el ancho disponible. */
export function Campos({ children }: { children: ReactNode }) {
  return <div className="campos">{children}</div>
}

type PropsOpcionesRadio<T extends string> = {
  etiqueta: string
  valor: T
  opciones: { valor: T; nombre: ReactNode }[]
  alCambiar: (valor: T) => void
}

export function OpcionesRadio<T extends string>({ etiqueta, valor, opciones, alCambiar }: PropsOpcionesRadio<T>) {
  const nombre = useId()
  return (
    <fieldset className="opciones-radio">
      <legend>{etiqueta}</legend>
      {opciones.map((o) => (
        <label key={o.valor} className="opcion-marcable">
          <input type="radio" name={nombre} checked={valor === o.valor} onChange={() => alCambiar(o.valor)} />
          {o.nombre}
        </label>
      ))}
    </fieldset>
  )
}

export function Casilla({
  etiqueta,
  marcada,
  alCambiar,
}: {
  etiqueta: ReactNode
  marcada: boolean
  alCambiar: (marcada: boolean) => void
}) {
  return (
    <label className="opcion-marcable">
      <input type="checkbox" checked={marcada} onChange={(e) => alCambiar(e.target.checked)} />
      {etiqueta}
    </label>
  )
}
