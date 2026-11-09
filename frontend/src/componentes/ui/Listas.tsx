import type { ReactNode } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Boton } from './Boton'
import { Vacio } from './Contenedores'
import { formatear } from '../../utilidades'

export type Columna<T> = {
  titulo: string
  celda: (fila: T) => ReactNode
  alinear?: 'derecha'
}

type PropsTabla<T> = {
  columnas: Columna<T>[]
  filas: T[]
  clave: (fila: T) => string | number
  vacio: string
  /** Resalta filas, por ejemplo los préstamos vencidos. */
  alerta?: (fila: T) => boolean
}

/** Tabla estándar: se desplaza de lado en pantallas angostas en vez de romper la página. */
export function Tabla<T>({ columnas, filas, clave, vacio, alerta }: PropsTabla<T>) {
  if (!filas.length) return <Vacio>{vacio}</Vacio>
  return (
    <div className="tabla-contenedor">
      {/* Unas 130 px por columna: en pantallas angostas la tabla se desplaza en vez de apretarse. */}
      <table style={{ minWidth: columnas.length * 130 }}>
        <thead>
          <tr>
            {columnas.map((c) => (
              <th key={c.titulo} className={c.alinear}>
                {c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((fila) => (
            <tr key={clave(fila)} className={alerta?.(fila) ? 'fila-alerta' : undefined}>
              {columnas.map((c) => (
                <td key={c.titulo} className={c.alinear}>
                  {c.celda(fila)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

type PropsPaginacion = {
  pagina: number
  /** Total de registros, si la API lo informa. */
  total?: number
  tamano?: number
  hayAnterior: boolean
  haySiguiente: boolean
  alCambiar: (pagina: number) => void
}

export function Paginacion({ pagina, total, tamano = 20, hayAnterior, haySiguiente, alCambiar }: PropsPaginacion) {
  if (!hayAnterior && !haySiguiente) return null
  const paginas = total !== undefined ? Math.max(1, Math.ceil(total / tamano)) : undefined
  return (
    <nav className="paginacion" aria-label="Paginación">
      <Boton tamano="pequeno" icono={ChevronLeft} disabled={!hayAnterior} onClick={() => alCambiar(pagina - 1)}>
        Anterior
      </Boton>
      <span>
        Página <strong>{pagina}</strong>
        {paginas && ` de ${paginas}`}
      </span>
      <Boton tamano="pequeno" disabled={!haySiguiente} onClick={() => alCambiar(pagina + 1)}>
        Siguiente <ChevronRight size={15} aria-hidden />
      </Boton>
    </nav>
  )
}

type PropsPestanas<T extends string> = {
  opciones: { valor: T; nombre: string; cuenta?: number }[]
  valor: T
  alCambiar: (valor: T) => void
}

export function Pestanas<T extends string>({ opciones, valor, alCambiar }: PropsPestanas<T>) {
  return (
    <div className="pestanas" role="tablist">
      {opciones.map((o) => (
        <button
          key={o.valor}
          type="button"
          role="tab"
          aria-selected={valor === o.valor}
          className={valor === o.valor ? 'activa' : undefined}
          onClick={() => alCambiar(o.valor)}
        >
          {o.nombre}
          {o.cuenta !== undefined && <span className="pestana-cuenta">{o.cuenta}</span>}
        </button>
      ))}
    </div>
  )
}

type FilaBarra = { nombre: string; total: number; tono?: 'bueno' | 'regular' | 'danado' }

/** Barras horizontales para comparar cantidades. */
export function ListaBarras({ filas, vacio = 'Sin datos todavía.' }: { filas: FilaBarra[]; vacio?: string }) {
  if (!filas.length) return <Vacio>{vacio}</Vacio>
  const maximo = Math.max(1, ...filas.map((f) => f.total))
  return (
    <ul className="barras">
      {filas.map((f) => (
        <li key={f.nombre}>
          <div className="barras-fila">
            <span className="barras-nombre">{f.nombre}</span>
            <span className="barras-total">{formatear.numero(f.total)}</span>
          </div>
          <span className="barras-pista">
            <span
              className={`barras-relleno ${f.tono ? `relleno-${f.tono}` : ''}`}
              style={{ width: `${(f.total / maximo) * 100}%` }}
            />
          </span>
        </li>
      ))}
    </ul>
  )
}

type Porcion = { nombre: string; total: number; tono: 'bueno' | 'regular' | 'danado' }

/** Dona de proporciones con su leyenda. El total va en el centro. */
export function Dona({ porciones, etiquetaTotal }: { porciones: Porcion[]; etiquetaTotal: string }) {
  const total = porciones.reduce((s, p) => s + p.total, 0)
  if (!total) return <Vacio>Sin datos todavía.</Vacio>
  const radio = 52
  const circunferencia = 2 * Math.PI * radio
  const visibles = porciones.filter((p) => p.total)
  const largos = visibles.map((p) => (p.total / total) * circunferencia)
  const inicios = largos.map((_, i) => largos.slice(0, i).reduce((s, l) => s + l, 0))
  return (
    <div className="dona">
      <svg viewBox="0 0 140 140" role="img" aria-label={porciones.map((p) => `${p.nombre}: ${p.total}`).join(', ')}>
        <circle cx="70" cy="70" r={radio} className="dona-pista" />
        {visibles.map((p, i) => (
          <circle
            key={p.nombre}
            cx="70"
            cy="70"
            r={radio}
            className={`dona-porcion trazo-${p.tono}`}
            strokeDasharray={`${Math.max(largos[i] - 2, 0.5)} ${circunferencia}`}
            strokeDashoffset={-inicios[i]}
          />
        ))}
        <text x="70" y="68" className="dona-total">
          {formatear.numero(total)}
        </text>
        <text x="70" y="88" className="dona-etiqueta">
          {etiquetaTotal}
        </text>
      </svg>
      <ul className="dona-leyenda">
        {porciones.map((p) => (
          <li key={p.nombre}>
            <span className={`dona-muestra fondo-${p.tono}`} aria-hidden />
            <span>{p.nombre}</span>
            <strong>{formatear.numero(p.total)}</strong>
            <span className="tenue">{Math.round((p.total / total) * 100)}%</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** Lista de renglones con contenido a la izquierda y acción o dato a la derecha. */
export function ListaSimple({ children, vacio }: { children: ReactNode; vacio?: string }) {
  const sinElementos = Array.isArray(children) && children.length === 0
  if (sinElementos && vacio) return <Vacio>{vacio}</Vacio>
  return <ul className="lista-simple">{children}</ul>
}

type PropsRenglon = { children: ReactNode; extremo?: ReactNode; problema?: boolean; inicio?: ReactNode }

export function Renglon({ children, extremo, problema, inicio }: PropsRenglon) {
  return (
    <li className={problema ? 'con-problema' : undefined}>
      {inicio}
      <span className="renglon-cuerpo">{children}</span>
      {extremo}
    </li>
  )
}
