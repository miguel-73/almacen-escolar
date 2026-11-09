import { useEffect } from 'react'
import type { FormEventHandler, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { ArrowLeft, ChevronRight, Inbox, QrCode } from 'lucide-react'
import { Link, useLocation } from 'react-router'
import { anotarTitulo, useVolver } from '../../navegacion'

type PropsTarjeta = {
  titulo?: ReactNode
  /** Ícono pequeño a la izquierda del título. */
  icono?: LucideIcon
  /** Botones o enlaces a la derecha del título. */
  acciones?: ReactNode
  /** `vidrio`: cristal fuerte para ir sobre el fondo de color (inicio de sesión). */
  variante?: 'normal' | 'vidrio'
  /** Sin relleno interior: para tablas que llegan al borde. */
  sinRelleno?: boolean
  /** Si se pasa, la tarjeta es un formulario. */
  alEnviar?: FormEventHandler<HTMLFormElement>
  className?: string
  children?: ReactNode
}

export function Tarjeta({
  titulo,
  icono: Icono,
  acciones,
  variante = 'normal',
  sinRelleno,
  alEnviar,
  className,
  children,
}: PropsTarjeta) {
  const clase = ['tarjeta', variante === 'vidrio' && 'vidrio', sinRelleno && 'sin-relleno', className]
    .filter(Boolean)
    .join(' ')
  const cabecera = (titulo || acciones) && (
    <div className="tarjeta-cabecera">
      {titulo && (
        <h2>
          {Icono && (
            <span className="tarjeta-icono">
              <Icono size={16} aria-hidden />
            </span>
          )}
          {titulo}
        </h2>
      )}
      {acciones && <div className="acciones">{acciones}</div>}
    </div>
  )
  if (alEnviar) {
    return (
      <form className={clase} onSubmit={alEnviar}>
        {cabecera}
        {children}
      </form>
    )
  }
  return (
    <section className={clase}>
      {cabecera}
      {children}
    </section>
  )
}

type PropsEncabezado = {
  titulo: string
  subtitulo?: ReactNode
  icono?: LucideIcon
  /** Enlace para volver, con su texto. */
  volver?: { a: string; texto: string }
  children?: ReactNode
}

/** Vuelve a la pantalla de la que se llegó; si se entró directo, a la ruta indicada. */
export function Volver({ a, texto, className = 'migas' }: { a: string; texto: string; className?: string }) {
  const volver = useVolver(a, texto)
  if (!volver.atras)
    return (
      <Link to={a} className={className}>
        {texto} <ChevronRight size={14} aria-hidden />
      </Link>
    )
  return (
    <button type="button" className={className} onClick={volver.ir}>
      <ArrowLeft size={14} aria-hidden /> {volver.texto}
    </button>
  )
}

/** Título de la pantalla con su ícono, una línea de contexto y las acciones principales. */
export function Encabezado({ titulo, subtitulo, icono: Icono, volver, children }: PropsEncabezado) {
  const { key } = useLocation()
  useEffect(() => anotarTitulo(key, titulo), [key, titulo])
  return (
    <header className="encabezado">
      <div className="encabezado-texto">
        {volver && <Volver a={volver.a} texto={volver.texto} />}
        <div className="encabezado-titulo">
          {Icono && (
            <span className="encabezado-icono">
              <Icono size={22} aria-hidden />
            </span>
          )}
          <div>
            <h1>{titulo}</h1>
            {subtitulo && <p className="encabezado-subtitulo">{subtitulo}</p>}
          </div>
        </div>
      </div>
      {children && <div className="acciones">{children}</div>}
    </header>
  )
}

/** Columnas que se acomodan solas: dos en escritorio, una en el celular. */
export function Rejilla({ children, ancha }: { children: ReactNode; ancha?: boolean }) {
  return <div className={`rejilla ${ancha ? 'rejilla-ancha' : ''}`}>{children}</div>
}

export function Acciones({ children }: { children: ReactNode }) {
  return <div className="acciones">{children}</div>
}

type TipoAlerta = 'error' | 'aviso' | 'exito' | 'info'

export function Alerta({ tipo = 'info', icono: Icono, children }: { tipo?: TipoAlerta; icono?: LucideIcon; children: ReactNode }) {
  return (
    <div className={`alerta alerta-${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>
      {Icono && <Icono size={18} aria-hidden className="alerta-icono" />}
      <div>{children}</div>
    </div>
  )
}

/** Muestra el esqueleto de carga o el error. No muestra nada cuando ya terminó bien. */
export function EstadoCarga({ cargando, error }: { cargando: boolean; error: string | null }) {
  if (error) return <Alerta tipo="error">{error}</Alerta>
  if (cargando)
    return (
      <div className="esqueleto" aria-label="Cargando" role="status">
        <span />
        <span />
        <span />
      </div>
    )
  return null
}

export function Vacio({ icono: Icono = Inbox, children }: { icono?: LucideIcon; children: ReactNode }) {
  return (
    <div className="vacio">
      <Icono size={28} aria-hidden />
      <p>{children}</p>
    </div>
  )
}

type Tono = 'bueno' | 'regular' | 'danado' | 'neutro' | 'info'

export function Chip({ tono = 'neutro', punto, children }: { tono?: Tono; punto?: boolean; children: ReactNode }) {
  return (
    <span className={`chip chip-${tono}`}>
      {punto && <span className="chip-punto" aria-hidden />}
      {children}
    </span>
  )
}

/** Estado físico de un bien: bueno, regular o dañado. */
export function EtiquetaEstado({ estado, nombre }: { estado: string; nombre: string }) {
  const tono: Tono = estado === 'bueno' || estado === 'regular' || estado === 'danado' ? estado : 'neutro'
  return (
    <Chip tono={tono} punto>
      {nombre}
    </Chip>
  )
}

/** Código de un bien con forma de rótulo. Si se pasa `a`, lleva a la ficha. */
export function Codigo({ valor, a }: { valor: string; a?: boolean }) {
  const contenido = (
    <>
      <QrCode size={13} aria-hidden />
      {valor}
    </>
  )
  return a ? (
    <Link to={`/bienes/${valor}`} className="codigo-rotulo">
      {contenido}
    </Link>
  ) : (
    <span className="codigo-rotulo">{contenido}</span>
  )
}

type TonoIndicador = 'primario' | 'info' | 'aviso' | 'peligro'

type PropsIndicador = {
  valor: ReactNode
  nombre: string
  icono: LucideIcon
  tono?: TonoIndicador
  detalle?: ReactNode
  a?: string
}

export function Indicador({ valor, nombre, icono: Icono, tono = 'primario', detalle, a }: PropsIndicador) {
  const contenido = (
    <>
      <span className={`indicador-icono tono-${tono}`}>
        <Icono size={20} aria-hidden />
      </span>
      <span className="indicador-valor">{valor}</span>
      <span className="indicador-nombre">{nombre}</span>
      {detalle && <span className="indicador-detalle">{detalle}</span>}
      {a && <ChevronRight className="indicador-flecha" size={18} aria-hidden />}
    </>
  )
  const clase = `tarjeta indicador indicador-${tono}`
  return a ? (
    <Link to={a} className={clase}>
      {contenido}
    </Link>
  ) : (
    <div className={clase}>{contenido}</div>
  )
}

export function Indicadores({ children }: { children: ReactNode }) {
  return <section className="indicadores">{children}</section>
}

export function Dato({ nombre, valor, icono: Icono }: { nombre: string; valor: ReactNode; icono?: LucideIcon }) {
  return (
    <div className="dato">
      <dt>
        {Icono && <Icono size={14} aria-hidden />}
        {nombre}
      </dt>
      <dd>{valor === '' || valor === null || valor === undefined ? '—' : valor}</dd>
    </div>
  )
}

export function Datos({ children }: { children: ReactNode }) {
  return <dl className="datos">{children}</dl>
}

/** Iniciales en un círculo de color estable según el nombre. */
export function Avatar({ nombre, tamano = 36, foto }: { nombre: string; tamano?: number; foto?: string | null }) {
  if (foto) return <img className="avatar avatar-foto" src={foto} alt="" width={tamano} height={tamano} />
  const iniciales = nombre
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join('')
  const matiz = [...nombre].reduce((suma, letra) => suma + letra.charCodeAt(0), 0) % 360
  return (
    <span
      className="avatar"
      style={{ width: tamano, height: tamano, background: `hsl(${matiz} 55% 42%)`, fontSize: tamano * 0.38 }}
      aria-hidden
    >
      {iniciales}
    </span>
  )
}
