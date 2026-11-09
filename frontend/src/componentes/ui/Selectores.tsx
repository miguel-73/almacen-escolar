import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, ReactNode, RefObject } from 'react'
import { createPortal } from 'react-dom'
import { CalendarDays, Check, ChevronDown, ChevronLeft, ChevronRight, Clock, Search, X } from 'lucide-react'
import type { Opcion } from './Campos'

/* ---------------------------------------------------------------- panel flotante */

/** Panel que se abre pegado a un botón. Va en un portal para que ninguna tarjeta ni diálogo lo recorte. */
function Flotante({
  ancla,
  alCerrar,
  ancho,
  children,
}: {
  ancla: RefObject<HTMLElement | null>
  alCerrar: () => void
  ancho?: number
  children: ReactNode
}) {
  const panel = useRef<HTMLDivElement>(null)
  const [estilo, setEstilo] = useState<CSSProperties>({ top: -9999, left: -9999 })
  const cerrar = useRef(alCerrar)
  useEffect(() => {
    cerrar.current = alCerrar
  })

  useLayoutEffect(() => {
    function ubicar() {
      const caja = ancla.current?.getBoundingClientRect()
      const alto = panel.current?.offsetHeight ?? 0
      if (!caja) return
      const w = Math.max(ancho ?? 0, caja.width)
      const izquierda = Math.max(8, Math.min(caja.left, window.innerWidth - w - 8))
      const abajo = window.innerHeight - caja.bottom
      const arriba = abajo < alto + 12 && caja.top > abajo
      setEstilo({
        left: izquierda,
        width: w,
        ...(arriba ? { bottom: window.innerHeight - caja.top + 6 } : { top: caja.bottom + 6 }),
      })
    }
    ubicar()
    window.addEventListener('resize', ubicar)
    window.addEventListener('scroll', ubicar, true)
    return () => {
      window.removeEventListener('resize', ubicar)
      window.removeEventListener('scroll', ubicar, true)
    }
  }, [ancla, ancho])

  useEffect(() => {
    function afuera(e: MouseEvent) {
      const t = e.target as Node
      if (!panel.current?.contains(t) && !ancla.current?.contains(t)) cerrar.current()
    }
    document.addEventListener('mousedown', afuera)
    return () => document.removeEventListener('mousedown', afuera)
  }, [ancla])

  return createPortal(
    <div ref={panel} className="flotante" style={estilo} onMouseDown={(e) => e.stopPropagation()}>
      {children}
    </div>,
    document.body,
  )
}

/** Sin acentos ni mayúsculas, para buscar "educacion" y encontrar "Educación". */
const plano = (texto: string) =>
  texto
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()

/* ---------------------------------------------------------------- selector de opciones */

type PropsSelector = {
  id?: string
  value: string | number | readonly string[] | undefined
  opciones: Opcion[]
  /** Opción vacía al principio, por ejemplo "Todas" o "Seleccione". */
  vacia?: string
  alCambiar: (valor: string) => void
  disabled?: boolean
  required?: boolean
  name?: string
  className?: string
  'aria-label'?: string
  'aria-describedby'?: string
  'aria-invalid'?: boolean
}

/** Lista desplegable propia: se busca escribiendo, se navega con el teclado y marca la opción elegida. */
export function Selector({ id, value, opciones, vacia, alCambiar, disabled, required, name, className, ...aria }: PropsSelector) {
  const boton = useRef<HTMLButtonElement>(null)
  const lista = useRef<HTMLUListElement>(null)
  const [abierto, setAbierto] = useState(false)
  const [filtro, setFiltro] = useState('')
  const [activa, setActiva] = useState(0)
  const actual = String(value ?? '')
  const todas = useMemo(() => [...(vacia !== undefined ? [{ valor: '', nombre: vacia }] : []), ...opciones], [opciones, vacia])
  const visibles = filtro ? todas.filter((o) => plano(o.nombre).includes(plano(filtro))) : todas
  const elegida = todas.find((o) => String(o.valor) === actual)
  const buscable = opciones.length > 7

  function abrir() {
    if (disabled) return
    setFiltro('')
    setActiva(Math.max(0, todas.findIndex((o) => String(o.valor) === actual)))
    setAbierto(true)
  }

  function elegir(o: Opcion) {
    alCambiar(String(o.valor))
    setAbierto(false)
    boton.current?.focus()
  }

  useEffect(() => {
    if (abierto) lista.current?.querySelector<HTMLElement>(`[data-indice="${activa}"]`)?.scrollIntoView({ block: 'nearest' })
  }, [abierto, activa])

  function teclas(e: KeyboardEvent) {
    if (!abierto) {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) {
        e.preventDefault()
        abrir()
      }
      return
    }
    if (e.key === 'Escape') {
      e.preventDefault()
      e.stopPropagation()
      setAbierto(false)
      boton.current?.focus()
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActiva((a) => Math.min(visibles.length - 1, a + 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActiva((a) => Math.max(0, a - 1))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (visibles[activa]) elegir(visibles[activa])
    } else if (e.key === 'Tab') {
      setAbierto(false)
    } else if (!buscable && e.key.length === 1) {
      // Sin buscador: saltar a la primera opción que empieza con esa letra.
      const i = visibles.findIndex((o) => plano(o.nombre).startsWith(plano(e.key)))
      if (i >= 0) setActiva(i)
    }
  }

  return (
    <div className={`selector ${className ?? ''}`}>
      <button
        ref={boton}
        id={id}
        type="button"
        className={`selector-boton ${elegida && elegida.valor !== '' ? '' : 'sin-valor'}`}
        aria-haspopup="listbox"
        aria-expanded={abierto}
        disabled={disabled}
        onClick={() => (abierto ? setAbierto(false) : abrir())}
        onKeyDown={teclas}
        {...aria}
      >
        <span>{elegida?.nombre ?? vacia ?? 'Seleccione'}</span>
        <ChevronDown size={16} aria-hidden className="selector-flecha" />
      </button>
      {/* El navegador valida "obligatorio" sobre este campo invisible. */}
      <input className="campo-oculto" tabIndex={-1} aria-hidden name={name} required={required} value={actual} onChange={() => undefined} />
      {abierto && (
        <Flotante ancla={boton} alCerrar={() => setAbierto(false)}>
          {buscable && (
            <label className="selector-buscar">
              <Search size={15} aria-hidden />
              <input
                autoFocus
                placeholder="Buscar…"
                value={filtro}
                onChange={(e) => {
                  setFiltro(e.target.value)
                  setActiva(0)
                }}
                onKeyDown={teclas}
              />
            </label>
          )}
          <ul ref={lista} className="selector-lista" role="listbox" tabIndex={-1} onKeyDown={teclas}>
            {visibles.map((o, i) => {
              const marcada = String(o.valor) === actual
              return (
                <li
                  key={`${o.valor}`}
                  role="option"
                  data-indice={i}
                  aria-selected={marcada}
                  className={`${i === activa ? 'activa' : ''} ${marcada ? 'marcada' : ''} ${o.valor === '' ? 'tenue' : ''}`}
                  onMouseEnter={() => setActiva(i)}
                  onClick={() => elegir(o)}
                >
                  <span>{o.nombre}</span>
                  {marcada && <Check size={15} aria-hidden />}
                </li>
              )
            })}
            {!visibles.length && <li className="selector-nada">Nada coincide</li>}
          </ul>
        </Flotante>
      )}
    </div>
  )
}

/* ---------------------------------------------------------------- fecha */

const DIAS = ['L', 'M', 'M', 'J', 'V', 'S', 'D']
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
const HORAS = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18]
const MINUTOS = [0, 15, 30, 45]

const dos = (n: number) => String(n).padStart(2, '0')
const iso = (d: Date) => `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`
const leer = (texto: string): Date | null => {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(texto)
  return m ? new Date(+m[1], +m[2] - 1, +m[3], +(m[4] ?? 12), +(m[5] ?? 0)) : null
}
const largo = new Intl.DateTimeFormat('es-CO', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
const hora = new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit' })

type PropsFecha = {
  id?: string
  value: string
  alCambiar: (valor: string) => void
  min?: string
  max?: string
  required?: boolean
  disabled?: boolean
  /** Fecha y hora (el valor queda como "2026-11-07T14:30"). */
  conHora?: boolean
  placeholder?: string
  'aria-describedby'?: string
  'aria-invalid'?: boolean
}

/** Calendario propio en español: semana desde el lunes, hoy resaltado, límites y hora si se pide. */
export function SelectorFecha({ id, value, alCambiar, min, max, required, disabled, conHora, placeholder, ...aria }: PropsFecha) {
  const boton = useRef<HTMLButtonElement>(null)
  const rejilla = useRef<HTMLDivElement>(null)
  const elegida = leer(value)
  const [hoy] = useState(() => new Date())
  const [abierto, setAbierto] = useState(false)
  const [mes, setMes] = useState(() => new Date((elegida ?? hoy).getFullYear(), (elegida ?? hoy).getMonth(), 1))
  const [foco, setFoco] = useState(() => elegida ?? hoy)
  const minimo = min ? min.slice(0, 10) : null
  const maximo = max ? max.slice(0, 10) : null
  const permitido = (d: Date) => (!minimo || iso(d) >= minimo) && (!maximo || iso(d) <= maximo)

  function abrir() {
    if (disabled) return
    const base = elegida ?? hoy
    setMes(new Date(base.getFullYear(), base.getMonth(), 1))
    setFoco(base)
    setAbierto(true)
  }

  function poner(d: Date, h = elegida?.getHours() ?? 8, m = elegida?.getMinutes() ?? 0) {
    alCambiar(conHora ? `${iso(d)}T${dos(h)}:${dos(m)}` : iso(d))
    if (!conHora) {
      setAbierto(false)
      boton.current?.focus()
    }
  }

  function mover(dias: number) {
    const d = new Date(foco.getFullYear(), foco.getMonth(), foco.getDate() + dias)
    setFoco(d)
    if (d.getMonth() !== mes.getMonth() || d.getFullYear() !== mes.getFullYear()) setMes(new Date(d.getFullYear(), d.getMonth(), 1))
  }

  useEffect(() => {
    if (abierto) rejilla.current?.querySelector<HTMLElement>(`[data-dia="${iso(foco)}"]`)?.focus()
  }, [abierto, foco])

  function teclas(e: KeyboardEvent) {
    const pasos: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }
    if (e.key in pasos) {
      e.preventDefault()
      mover(pasos[e.key])
    } else if (e.key === 'PageUp' || e.key === 'PageDown') {
      e.preventDefault()
      const d = new Date(foco.getFullYear(), foco.getMonth() + (e.key === 'PageUp' ? -1 : 1), foco.getDate())
      setFoco(d)
      setMes(new Date(d.getFullYear(), d.getMonth(), 1))
    } else if (e.key === 'Escape') {
      e.preventDefault()
      e.stopPropagation()
      setAbierto(false)
      boton.current?.focus()
    }
  }

  // Seis semanas desde el lunes anterior al día 1.
  const inicio = new Date(mes.getFullYear(), mes.getMonth(), 1 - ((mes.getDay() + 6) % 7))
  const dias = Array.from({ length: 42 }, (_, i) => new Date(inicio.getFullYear(), inicio.getMonth(), inicio.getDate() + i))
  const texto = elegida ? `${largo.format(elegida)}${conHora ? ` · ${hora.format(elegida)}` : ''}` : (placeholder ?? (conHora ? 'Elegir fecha y hora' : 'Elegir fecha'))

  return (
    <div className="selector selector-fecha">
      <button
        ref={boton}
        id={id}
        type="button"
        className={`selector-boton ${elegida ? '' : 'sin-valor'}`}
        aria-haspopup="dialog"
        aria-expanded={abierto}
        disabled={disabled}
        onClick={() => (abierto ? setAbierto(false) : abrir())}
        {...aria}
      >
        <CalendarDays size={16} aria-hidden className="selector-icono" />
        <span>{texto}</span>
        {elegida && !required && !disabled && (
          <span
            role="button"
            tabIndex={-1}
            className="selector-limpiar"
            aria-label="Quitar la fecha"
            onClick={(e) => {
              e.stopPropagation()
              alCambiar('')
            }}
          >
            <X size={14} aria-hidden />
          </span>
        )}
      </button>
      <input className="campo-oculto" tabIndex={-1} aria-hidden required={required} value={value} onChange={() => undefined} />
      {abierto && (
        <Flotante ancla={boton} alCerrar={() => setAbierto(false)} ancho={conHora ? 330 : 300}>
          <div className="calendario" role="dialog" aria-label="Elegir fecha" onKeyDown={teclas}>
            <header>
              <button type="button" aria-label="Mes anterior" onClick={() => setMes(new Date(mes.getFullYear(), mes.getMonth() - 1, 1))}>
                <ChevronLeft size={17} />
              </button>
              <strong>
                {MESES[mes.getMonth()]} <span>{mes.getFullYear()}</span>
              </strong>
              <button type="button" aria-label="Mes siguiente" onClick={() => setMes(new Date(mes.getFullYear(), mes.getMonth() + 1, 1))}>
                <ChevronRight size={17} />
              </button>
            </header>
            <div className="calendario-dias" ref={rejilla} role="grid">
              {DIAS.map((d, i) => (
                <span key={i} className="calendario-semana" aria-hidden>
                  {d}
                </span>
              ))}
              {dias.map((d) => {
                const clave = iso(d)
                const clases = [
                  d.getMonth() !== mes.getMonth() && 'fuera',
                  clave === iso(hoy) && 'hoy',
                  elegida && clave === iso(elegida) && 'elegido',
                  d.getDay() === 0 && 'domingo',
                ]
                return (
                  <button
                    key={clave}
                    type="button"
                    data-dia={clave}
                    tabIndex={clave === iso(foco) ? 0 : -1}
                    className={clases.filter(Boolean).join(' ')}
                    disabled={!permitido(d)}
                    aria-label={largo.format(d)}
                    aria-pressed={Boolean(elegida && clave === iso(elegida))}
                    onClick={() => poner(d)}
                  >
                    {d.getDate()}
                  </button>
                )
              })}
            </div>
            {conHora && (
              <div className="calendario-hora">
                <span className="tenue">
                  <Clock size={13} aria-hidden /> Hora
                </span>
                <div className="calendario-chips">
                  {HORAS.map((h) => (
                    <button
                      key={h}
                      type="button"
                      className={elegida?.getHours() === h ? 'elegido' : undefined}
                      onClick={() => poner(elegida ?? foco, h, elegida?.getMinutes() ?? 0)}
                    >
                      {h > 12 ? h - 12 : h}
                      <small>{h < 12 ? 'am' : 'pm'}</small>
                    </button>
                  ))}
                </div>
                <div className="calendario-chips minutos">
                  {MINUTOS.map((m) => (
                    <button
                      key={m}
                      type="button"
                      className={elegida?.getMinutes() === m ? 'elegido' : undefined}
                      onClick={() => poner(elegida ?? foco, elegida?.getHours() ?? 8, m)}
                    >
                      :{dos(m)}
                    </button>
                  ))}
                </div>
              </div>
            )}
            <footer>
              {permitido(hoy) && (
                <button type="button" onClick={() => poner(hoy, hoy.getHours(), Math.ceil(hoy.getMinutes() / 15) * 15 % 60)}>
                  Hoy
                </button>
              )}
              {conHora && (
                <button type="button" className="listo" onClick={() => setAbierto(false)}>
                  Listo
                </button>
              )}
            </footer>
          </div>
        </Flotante>
      )}
    </div>
  )
}
