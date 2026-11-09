import { useId, useRef, useState } from 'react'
import type { MouseEvent, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  ChartArea,
  ChartBar,
  ChartColumn,
  ChartLine,
  ChartPie,
  Gauge,
  ImageDown,
  LayoutGrid,
  Maximize2,
  MousePointerClick,
  Table2,
} from 'lucide-react'
import type { Grafica } from '../api/tipos'
import { useAncho, useInterpolado } from '../animacion'
import { descargarPng } from '../exportarImagen'
import { corto } from '../formatoGraficas'
import { formatear } from '../utilidades'
import { Tarjeta, Vacio } from './ui'

export type Vista = 'dona' | 'barras' | 'columnas' | 'medidor' | 'arbol' | 'area' | 'linea'

const VISTAS: Record<Vista, { nombre: string; icono: LucideIcon }> = {
  barras: { nombre: 'Barras', icono: ChartBar },
  dona: { nombre: 'Dona', icono: ChartPie },
  arbol: { nombre: 'Mapa de bloques', icono: LayoutGrid },
  medidor: { nombre: 'Medidor', icono: Gauge },
  columnas: { nombre: 'Columnas', icono: ChartColumn },
  area: { nombre: 'Área', icono: ChartArea },
  linea: { nombre: 'Línea', icono: ChartLine },
}

/** Qué otras formas tienen sentido para estos datos. */
function alternativas(grafica: Grafica): Vista[] {
  if (grafica.tipo === 'medidor') return ['medidor', 'dona', 'barras']
  if (grafica.series.length > 1) return grafica.tipo === 'columnas' ? ['columnas', 'linea'] : [grafica.tipo]
  if (grafica.tipo === 'columnas') return ['columnas', 'linea', 'area', 'barras']
  return ['barras', 'linea', 'dona', 'arbol']
}

/* ---------------------------------------------------------------- colores y formato */

/** Estados con su color reservado; nunca se usan como "serie 4". */
const ESTADOS: Record<string, string> = {
  Bueno: 'var(--bueno)',
  Buenos: 'var(--bueno)',
  Regular: 'var(--regular)',
  Regulares: 'var(--regular)',
  Dañado: 'var(--danado)',
  Dañados: 'var(--danado)',
  'Paz y salvo': 'var(--bueno)',
  Pendiente: 'var(--regular)',
  Agotado: 'var(--danado)',
  'Bajo el mínimo': 'var(--regular)',
  'En el mínimo': 'var(--info)',
}

function colorDe(grafica: Grafica, nombre: string, indice: number): string {
  if (nombre === 'Otros') return 'var(--serie-otros)'
  if (grafica.estado) return ESTADOS[nombre] ?? 'var(--serie-otros)'
  return `var(--serie-${(indice % 5) + 1})`
}

const completo = (valor: number, formato: Grafica['formato']) =>
  formato === 'pesos' ? formatear.pesos(Math.round(valor)) : formatear.numero(Math.round(valor))

const suma = (valores: number[]) => valores.reduce((s, v) => s + v, 0)

function recortar(texto: string, ancho: number, tamano = 13): string {
  const caben = Math.max(4, Math.floor(ancho / (tamano * 0.56)))
  return texto.length <= caben ? texto : `${texto.slice(0, caben - 1)}…`
}

function tope(valor: number): number {
  if (valor <= 0) return 1
  const magnitud = 10 ** Math.floor(Math.log10(valor))
  return (Math.ceil((valor / magnitud) * 2) / 2) * magnitud
}

/* ---------------------------------------------------------------- piezas comunes */

type Globo = { x: number; y: number; contenido: ReactNode }

/** Globo de ayuda que sigue al puntero dentro de la gráfica. */
function useGlobo() {
  const marco = useRef<HTMLDivElement>(null)
  const [globo, setGlobo] = useState<Globo | null>(null)
  const mostrar = (evento: MouseEvent, contenido: ReactNode) => {
    const caja = marco.current?.getBoundingClientRect()
    if (caja) setGlobo({ x: evento.clientX - caja.left, y: evento.clientY - caja.top, contenido })
  }
  const nodo = globo && (
    <div className="grafica-globo" style={{ left: globo.x, top: globo.y }} role="tooltip">
      {globo.contenido}
    </div>
  )
  return { marco, mostrar, ocultar: () => setGlobo(null), nodo }
}

function Detalle({ grafica, nombre, valores }: { grafica: Grafica; nombre: string; valores: number[] }) {
  return (
    <>
      <strong>{nombre}</strong>
      {grafica.series.map((s, i) => (
        <span key={s.clave} className="grafica-globo-linea">
          {grafica.series.length > 1 && (
            <span className="grafica-muestra" style={{ background: colorDe(grafica, s.nombre, i) }} />
          )}
          {grafica.series.length > 1 ? `${s.nombre}: ` : ''}
          {completo(valores[i], grafica.formato)}
        </span>
      ))}
    </>
  )
}

type PropsDibujo = {
  grafica: Grafica
  ancho: number
  alto: number
  alElegir?: (nombre: string) => void
  elegible?: (nombre: string) => boolean
}

const destinoDe = (grafica: Grafica) => Object.fromEntries(grafica.puntos.map((p) => [p.nombre, p.valores]))

/* ---------------------------------------------------------------- dona */

function punto(cx: number, cy: number, r: number, angulo: number): [number, number] {
  return [cx + r * Math.sin(angulo), cy - r * Math.cos(angulo)]
}

function arco(cx: number, cy: number, r0: number, r1: number, a0: number, a1: number): string {
  const fin = Math.min(a1, a0 + Math.PI * 2 - 0.0001)
  const grande = fin - a0 > Math.PI ? 1 : 0
  const [x0, y0] = punto(cx, cy, r1, a0)
  const [x1, y1] = punto(cx, cy, r1, fin)
  const [x2, y2] = punto(cx, cy, r0, fin)
  const [x3, y3] = punto(cx, cy, r0, a0)
  return `M${x0},${y0} A${r1},${r1} 0 ${grande} 1 ${x1},${y1} L${x2},${y2} A${r0},${r0} 0 ${grande} 0 ${x3},${y3} Z`
}

function Dona({ grafica, ancho, alto, alElegir, elegible }: PropsDibujo) {
  const { marco, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<string | null>(null)
  const vivo = useInterpolado(destinoDe(grafica))
  const puntos = grafica.puntos.map((p, i) => ({
    nombre: p.nombre,
    valor: vivo[p.nombre]?.[0] ?? 0,
    final: p.valores[0],
    color: colorDe(grafica, p.nombre, i),
  }))
  const totalFinal = suma(puntos.map((p) => p.final))
  const denominador = Math.max(totalFinal, suma(puntos.map((p) => p.valor))) || 1
  const alLado = ancho >= 440
  const diametro = Math.max(120, Math.min(alto, alLado ? ancho * 0.44 : ancho - 24))
  const r1 = diametro / 2
  const r0 = r1 * 0.62
  const cx = alLado ? r1 + 10 : ancho / 2
  const cy = r1 + 10
  const fila = 28
  const leyendaX = alLado ? cx + r1 + 28 : 8
  const leyendaY = alLado ? Math.max(14, cy - (puntos.length * fila) / 2 + 14) : cy + r1 + 34
  const leyendaAncho = ancho - leyendaX - 4
  const altoSvg = alLado ? Math.max(diametro + 20, leyendaY + puntos.length * fila) : leyendaY + puntos.length * fila
  const enfocado = puntos.find((p) => p.nombre === foco)

  const tramos = puntos.map((p) => (p.valor / denominador) * Math.PI * 2)
  const porciones = puntos.map((p, i) => ({
    ...p,
    inicio: suma(tramos.slice(0, i)),
    tramo: tramos[i],
    relleno: puntos.length > 1 ? Math.min(0.012, tramos[i] / 4) : 0,
  }))

  const tocar = (nombre: string) => elegible?.(nombre) && alElegir?.(nombre)

  return (
    <div className="grafica-lienzo" ref={marco}>
      <svg width={ancho} height={altoSvg} viewBox={`0 0 ${ancho} ${altoSvg}`} role="img" aria-label={grafica.titulo}>
        {porciones.map((p) => {
          const medio = p.inicio + p.tramo / 2
          const salto = foco === p.nombre ? 7 : 0
          return (
            <path
              key={p.nombre}
              d={arco(cx, cy, r0, r1, p.inicio + p.relleno, p.inicio + p.tramo - p.relleno)}
              transform={`translate(${Math.sin(medio) * salto} ${-Math.cos(medio) * salto})`}
              className={`grafica-porcion ${foco && foco !== p.nombre ? 'apagada' : ''} ${elegible?.(p.nombre) ? 'elegible' : ''}`}
              style={{ fill: p.color }}
              onMouseEnter={() => setFoco(p.nombre)}
              onMouseMove={(e) =>
                mostrar(
                  e,
                  <>
                    <strong>{p.nombre}</strong>
                    <span className="grafica-globo-linea">
                      {completo(p.final, grafica.formato)} · {Math.round((p.final / (totalFinal || 1)) * 100)}%
                    </span>
                  </>,
                )
              }
              onMouseLeave={() => {
                setFoco(null)
                ocultar()
              }}
              onClick={() => tocar(p.nombre)}
            />
          )
        })}
        <text x={cx} y={cy - 2} className="grafica-centro-valor" style={{ fontSize: Math.max(16, r0 * 0.36) }}>
          {enfocado ? `${Math.round((enfocado.final / (totalFinal || 1)) * 100)}%` : corto(suma(puntos.map((p) => p.valor)), grafica.formato)}
        </text>
        <text x={cx} y={cy + Math.max(14, r0 * 0.3)} className="grafica-centro-etiqueta">
          {enfocado
            ? recortar(enfocado.nombre, r0 * 1.7, 11)
            : grafica.formato === 'pesos'
              ? 'Valor total'
              : grafica.series[0].nombre}
        </text>
        {porciones.map((p, i) => {
          const y = leyendaY + i * fila
          return (
            <g
              key={p.nombre}
              className={`grafica-leyenda-fila ${foco && foco !== p.nombre ? 'apagada' : ''} ${elegible?.(p.nombre) ? 'elegible' : ''}`}
              onMouseEnter={() => setFoco(p.nombre)}
              onMouseLeave={() => setFoco(null)}
              onClick={() => tocar(p.nombre)}
            >
              <rect x={leyendaX - 4} y={y - 16} width={leyendaAncho + 4} height={fila - 4} rx={8} className="grafica-fondo-fila" />
              <rect x={leyendaX + 2} y={y - 9} width={10} height={10} rx={3} style={{ fill: p.color }} />
              <text x={leyendaX + 20} y={y} className="grafica-texto">
                {recortar(p.nombre, leyendaAncho - 120)}
              </text>
              <text x={leyendaX + leyendaAncho - 44} y={y} className="grafica-texto fuerte" textAnchor="end">
                {corto(p.valor, grafica.formato)}
              </text>
              <text x={leyendaX + leyendaAncho - 4} y={y} className="grafica-texto tenue" textAnchor="end">
                {Math.round((p.final / (totalFinal || 1)) * 100)}%
              </text>
            </g>
          )
        })}
      </svg>
      {nodo}
    </div>
  )
}

/* ---------------------------------------------------------------- medidor */

function Medidor({ grafica, ancho, alto, alElegir, elegible }: PropsDibujo) {
  const id = useId().replace(/:/g, '')
  const vivo = useInterpolado(destinoDe(grafica), { duracion: 1300 })
  const total = suma(grafica.puntos.map((p) => p.valores[0])) || 1
  const parteFinal = suma(grafica.puntos.filter((p) => p.nombre === grafica.destacar).map((p) => p.valores[0]))
  const parte = grafica.destacar ? (vivo[grafica.destacar]?.[0] ?? 0) : 0
  const proporcion = Math.min(1, parte / total)
  const color = colorDe(grafica, grafica.destacar ?? '', 0)
  const r = Math.max(70, Math.min(ancho / 2 - 24, alto * 0.62))
  const grosor = r * 0.2
  const cx = ancho / 2
  const cy = r + grosor / 2 + 8
  const [ix, iy] = punto(cx, cy, r, -Math.PI / 2)
  const [fx, fy] = punto(cx, cy, r, Math.PI / 2)
  const [vx, vy] = punto(cx, cy, r, -Math.PI / 2 + Math.PI * proporcion)
  const chipY = cy + 46
  const anchoChip = Math.min(150, (ancho - 16) / grafica.puntos.length)
  const inicioChips = cx - (anchoChip * grafica.puntos.length) / 2

  return (
    <div className="grafica-lienzo">
      <svg width={ancho} height={chipY + 24} viewBox={`0 0 ${ancho} ${chipY + 24}`} role="img" aria-label={grafica.titulo}>
        <defs>
          <linearGradient id={`medidor-${id}`} x1="0" x2="1">
            <stop offset="0" style={{ stopColor: color, stopOpacity: 0.45 }} />
            <stop offset="1" style={{ stopColor: color, stopOpacity: 1 }} />
          </linearGradient>
        </defs>
        <path d={`M${ix},${iy} A${r},${r} 0 0 1 ${fx},${fy}`} className="grafica-medidor-pista" style={{ strokeWidth: grosor }} />
        {[0, 0.25, 0.5, 0.75, 1].map((m) => {
          const [ax, ay] = punto(cx, cy, r + grosor / 2 + 5, -Math.PI / 2 + Math.PI * m)
          const [bx, by] = punto(cx, cy, r + grosor / 2 + 11, -Math.PI / 2 + Math.PI * m)
          return <line key={m} x1={ax} y1={ay} x2={bx} y2={by} className="grafica-marca" />
        })}
        {proporcion > 0.001 && (
          <path
            d={`M${ix},${iy} A${r},${r} 0 0 1 ${vx},${vy}`}
            className="grafica-medidor-valor"
            style={{ strokeWidth: grosor, stroke: `url(#medidor-${id})` }}
          />
        )}
        <circle cx={vx} cy={vy} r={grosor / 2 + 3} className="grafica-medidor-perilla" style={{ stroke: color }} />
        <text x={cx} y={cy - r * 0.12} className="grafica-centro-valor" style={{ fontSize: Math.max(26, r * 0.4) }}>
          {Math.round(proporcion * 100)}%
        </text>
        <text x={cx} y={cy + 12} className="grafica-centro-etiqueta">
          {corto(parteFinal, grafica.formato)} de {corto(total, grafica.formato)} {grafica.series[0].nombre.toLowerCase()}
        </text>
        {grafica.puntos.map((p, i) => {
          const x = inicioChips + i * anchoChip
          const elegir = elegible?.(p.nombre)
          return (
            <g key={p.nombre} className={`grafica-leyenda-fila ${elegir ? 'elegible' : ''}`} onClick={() => elegir && alElegir?.(p.nombre)}>
              <rect x={x + 3} y={chipY - 14} width={anchoChip - 6} height={22} rx={11} className="grafica-fondo-fila visible" />
              <circle cx={x + 15} cy={chipY - 3} r={4.5} style={{ fill: colorDe(grafica, p.nombre, i) }} />
              <text x={x + 25} y={chipY + 1} className="grafica-texto pequeno">
                {recortar(p.nombre, anchoChip - 30 - corto(p.valores[0], grafica.formato).length * 7, 11.5)}{' '}
                <tspan className="fuerte">{corto(vivo[p.nombre]?.[0] ?? 0, grafica.formato)}</tspan>
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

/* ---------------------------------------------------------------- barras horizontales */

function Barras({ grafica, ancho, alElegir, elegible }: PropsDibujo) {
  const { marco, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<string | null>(null)
  const vivo = useInterpolado(destinoDe(grafica))
  const varias = grafica.series.length > 1
  const agrupadas = varias && !grafica.apilada
  const leyenda = varias ? 30 : 0
  const grueso = agrupadas ? 8 : 12
  const fila = 26 + (agrupadas ? grafica.series.length * (grueso + 3) : grueso) + 10
  const maximo = tope(
    Math.max(
      1,
      ...(grafica.apilada ? grafica.puntos.map((p) => suma(p.valores)) : grafica.puntos.flatMap((p) => p.valores)),
    ),
  )
  const util = ancho - 2
  const alto = leyenda + grafica.puntos.length * fila

  const anchosLeyenda = grafica.series.map((serie) => 26 + serie.nombre.length * 7.2)
  return (
    <div className="grafica-lienzo" ref={marco}>
      <svg width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={grafica.titulo}>
        {varias &&
          grafica.series.map((s, i) => {
            const x = suma(anchosLeyenda.slice(0, i))
            return (
              <g key={s.clave}>
                <rect x={x} y={6} width={10} height={10} rx={3} style={{ fill: colorDe(grafica, s.nombre, i) }} />
                <text x={x + 16} y={15} className="grafica-texto tenue pequeno">
                  {s.nombre}
                </text>
              </g>
            )
          })}
        {grafica.puntos.map((p, i) => {
          const y = leyenda + i * fila
          const valores = vivo[p.nombre] ?? p.valores.map(() => 0)
          const elegir = elegible?.(p.nombre)
          const largos = valores.map((v) => (v / maximo) * util)
          return (
            <g
              key={p.nombre}
              className={`grafica-barra-fila ${foco && foco !== p.nombre ? 'apagada' : ''} ${elegir ? 'elegible' : ''}`}
              onMouseEnter={() => setFoco(p.nombre)}
              onMouseMove={(e) => mostrar(e, <Detalle grafica={grafica} nombre={p.nombre} valores={p.valores} />)}
              onMouseLeave={() => {
                setFoco(null)
                ocultar()
              }}
              onClick={() => elegir && alElegir?.(p.nombre)}
            >
              <rect x={-4} y={y} width={ancho + 8} height={fila - 4} rx={10} className="grafica-fondo-fila" />
              <text x={0} y={y + 18} className="grafica-texto">
                {recortar(p.nombre, ancho - 110)}
              </text>
              <text x={ancho} y={y + 18} className="grafica-texto fuerte" textAnchor="end">
                {agrupadas ? valores.map((v) => corto(v, grafica.formato)).join(' / ') : corto(suma(valores), grafica.formato)}
              </text>
              {agrupadas ? (
                valores.map((v, k) => (
                  <g key={k}>
                    <rect x={0} y={y + 26 + k * (grueso + 3)} width={util} height={grueso} rx={grueso / 2} className="grafica-pista" />
                    <rect
                      x={0}
                      y={y + 26 + k * (grueso + 3)}
                      width={Math.max(0, (v / maximo) * util)}
                      height={grueso}
                      rx={grueso / 2}
                      style={{ fill: colorDe(grafica, grafica.series[k].nombre, k) }}
                    />
                  </g>
                ))
              ) : (
                <>
                  <rect x={0} y={y + 26} width={util} height={grueso} rx={grueso / 2} className="grafica-pista" />
                  {largos.map((largo, k) => {
                    const x = suma(largos.slice(0, k))
                    if (largo < 0.5) return null
                    const ultimo = valores.slice(k + 1).every((r) => r <= 0)
                    return (
                      <rect
                        key={k}
                        x={x}
                        y={y + 26}
                        width={Math.max(0, largo - (ultimo ? 0 : 2))}
                        height={grueso}
                        rx={grueso / 2}
                        style={{ fill: colorDe(grafica, varias ? grafica.series[k].nombre : p.nombre, varias ? k : 0) }}
                      />
                    )
                  })}
                </>
              )}
            </g>
          )
        })}
      </svg>
      {nodo}
    </div>
  )
}

/* ---------------------------------------------------------------- columnas y área (en el tiempo) */

function useMarcoTiempo(grafica: Grafica, ancho: number, alto: number, todasLasSeries = false) {
  const izquierda = 58
  const arriba = 30
  const abajo = 30
  const interno = { w: Math.max(40, ancho - izquierda - 8), h: Math.max(80, alto - arriba - abajo) }
  const finales = grafica.puntos.map((p) => p.valores[0])
  const maximo = tope(Math.max(1, ...(todasLasSeries ? grafica.puntos.flatMap((p) => p.valores) : finales)))
  const promedio = finales.length ? suma(finales) / finales.length : 0
  const yDe = (v: number) => arriba + interno.h - (v / maximo) * interno.h
  return { izquierda, arriba, interno, maximo, promedio, yDe, base: arriba + interno.h }
}

function Ejes({ grafica, marco, ancho, xs }: { grafica: Grafica; marco: ReturnType<typeof useMarcoTiempo>; ancho: number; xs: number[] }) {
  return (
    <>
      {[0, 0.5, 1].map((g) => (
        <g key={g}>
          <line x1={marco.izquierda} x2={ancho - 4} y1={marco.yDe(marco.maximo * g)} y2={marco.yDe(marco.maximo * g)} className="grafica-guia" />
          <text x={marco.izquierda - 8} y={marco.yDe(marco.maximo * g) + 4} className="grafica-texto tenue pequeno" textAnchor="end">
            {corto(marco.maximo * g, grafica.formato)}
          </text>
        </g>
      ))}
      {grafica.puntos.map((p, i) => (
        <text key={p.nombre} x={xs[i]} y={marco.base + 20} className="grafica-texto tenue pequeno" textAnchor="middle">
          <title>{p.nombre}</title>
          {recortar(p.nombre, xs.length > 1 ? Math.abs(xs[1] - xs[0]) - 6 : marco.interno.w, 11)}
        </text>
      ))}
    </>
  )
}

/** Línea punteada del promedio; va encima de las barras para que su etiqueta se lea. */
function Promedio({ grafica, marco, ancho }: { grafica: Grafica; marco: ReturnType<typeof useMarcoTiempo>; ancho: number }) {
  return (
    <>
      {marco.promedio > 0 && grafica.puntos.length > 1 && (
        <g className="grafica-promedio">
          <line x1={marco.izquierda} x2={ancho - 4} y1={marco.yDe(marco.promedio)} y2={marco.yDe(marco.promedio)} />
          <text x={ancho - 6} y={marco.yDe(marco.promedio) - 6} textAnchor="end">
            Promedio{' '}
            {grafica.formato === 'pesos'
              ? corto(marco.promedio, grafica.formato)
              : marco.promedio.toLocaleString('es-CO', { maximumFractionDigits: 1 })}
          </text>
        </g>
      )}
    </>
  )
}

function Columnas({ grafica, ancho, alto }: PropsDibujo) {
  const id = useId().replace(/:/g, '')
  const { marco: caja, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<string | null>(null)
  const vivo = useInterpolado(destinoDe(grafica), { duracion: 1000 })
  const marco = useMarcoTiempo(grafica, ancho, alto)
  const banda = marco.interno.w / Math.max(1, grafica.puntos.length)
  const grueso = Math.min(banda * 0.62, 52)
  const xs = grafica.puntos.map((_, i) => marco.izquierda + banda * i + banda / 2)
  const mayor = grafica.puntos.reduce((m, p, i, t) => (p.valores[0] > t[m].valores[0] ? i : m), 0)

  return (
    <div className="grafica-lienzo" ref={caja}>
      <svg width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={grafica.titulo}>
        <defs>
          <linearGradient id={`columna-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" className="grafica-degradado-claro" />
            <stop offset="1" className="grafica-degradado-fuerte" />
          </linearGradient>
        </defs>
        <Ejes grafica={grafica} marco={marco} ancho={ancho} xs={xs} />
        {grafica.puntos.map((p, i) => {
          const v = vivo[p.nombre]?.[0] ?? 0
          const y = marco.yDe(v)
          const alturaBarra = marco.base - y
          const x = xs[i] - grueso / 2
          const radio = Math.min(6, grueso / 2, alturaBarra)
          const forma =
            alturaBarra <= 0.5
              ? ''
              : `M${x},${marco.base} L${x},${y + radio} Q${x},${y} ${x + radio},${y} L${x + grueso - radio},${y} Q${x + grueso},${y} ${x + grueso},${y + radio} L${x + grueso},${marco.base} Z`
          return (
            <g
              key={p.nombre}
              className={`grafica-columna ${foco && foco !== p.nombre ? 'apagada' : ''}`}
              onMouseEnter={() => setFoco(p.nombre)}
              onMouseMove={(e) => mostrar(e, <Detalle grafica={grafica} nombre={p.nombre} valores={p.valores} />)}
              onMouseLeave={() => {
                setFoco(null)
                ocultar()
              }}
            >
              <rect x={xs[i] - banda / 2} y={marco.arriba} width={banda} height={marco.interno.h} className="grafica-zona" />
              {forma && <path d={forma} style={{ fill: `url(#columna-${id})` }} />}
              {(i === mayor || foco === p.nombre) && (
                <text x={xs[i]} y={y - 8} className="grafica-texto fuerte pequeno" textAnchor="middle">
                  {corto(v, grafica.formato)}
                </text>
              )}
            </g>
          )
        })}
        <Promedio grafica={grafica} marco={marco} ancho={ancho} />
      </svg>
      {nodo}
    </div>
  )
}

/**
 * Curva suave que pasa por todos los puntos sin pasarse de ellos (cúbica monótona de
 * Fritsch-Carlson): entre dos meses iguales la línea queda plana, no inventa un pico.
 */
function curva(puntos: [number, number][]): string {
  const n = puntos.length
  if (n < 2) return n ? `M${puntos[0][0]},${puntos[0][1]}` : ''
  const pendientes = puntos.slice(0, -1).map(([x, y], i) => (puntos[i + 1][1] - y) / (puntos[i + 1][0] - x || 1))
  const m = puntos.map((_, i) =>
    i === 0
      ? pendientes[0]
      : i === n - 1
        ? pendientes[n - 2]
        : pendientes[i - 1] * pendientes[i] <= 0
          ? 0
          : (pendientes[i - 1] + pendientes[i]) / 2,
  )
  pendientes.forEach((d, i) => {
    if (d === 0) {
      m[i] = 0
      m[i + 1] = 0
      return
    }
    const a = m[i] / d
    const b = m[i + 1] / d
    const largo = a * a + b * b
    if (largo > 9) {
      const t = 3 / Math.sqrt(largo)
      m[i] = t * a * d
      m[i + 1] = t * b * d
    }
  })
  return puntos.reduce((d, [x, y], i) => {
    if (i === 0) return `M${x},${y}`
    const [x0, y0] = puntos[i - 1]
    const h = (x - x0) / 3
    return `${d} C${x0 + h},${y0 + m[i - 1] * h} ${x - h},${y - m[i] * h} ${x},${y}`
  }, '')
}

function Area({ grafica, ancho, alto }: PropsDibujo) {
  const id = useId().replace(/:/g, '')
  const { marco: caja, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<number | null>(null)
  const vivo = useInterpolado(destinoDe(grafica), { duracion: 1100 })
  const marco = useMarcoTiempo(grafica, ancho, alto)
  const n = grafica.puntos.length
  const paso = n > 1 ? marco.interno.w / (n - 1) : 0
  const xs = grafica.puntos.map((_, i) => (n > 1 ? marco.izquierda + paso * i : marco.izquierda + marco.interno.w / 2))
  const coordenadas = grafica.puntos.map((p, i) => [xs[i], marco.yDe(vivo[p.nombre]?.[0] ?? 0)] as [number, number])
  const linea = curva(coordenadas)
  const relleno = n ? `${linea} L${xs[n - 1]},${marco.base} L${xs[0]},${marco.base} Z` : ''

  function mover(evento: MouseEvent<SVGRectElement>) {
    const caja2 = evento.currentTarget.getBoundingClientRect()
    const x = evento.clientX - caja2.left + marco.izquierda
    const i = Math.max(0, Math.min(n - 1, Math.round((x - marco.izquierda) / (paso || 1))))
    setFoco(i)
    const p = grafica.puntos[i]
    mostrar(evento, <Detalle grafica={grafica} nombre={p.nombre} valores={p.valores} />)
  }

  return (
    <div className="grafica-lienzo" ref={caja}>
      <svg width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={grafica.titulo}>
        <defs>
          <linearGradient id={`area-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" className="grafica-area-arriba" />
            <stop offset="1" className="grafica-area-abajo" />
          </linearGradient>
        </defs>
        <Ejes grafica={grafica} marco={marco} ancho={ancho} xs={xs} />
        <path d={relleno} style={{ fill: `url(#area-${id})` }} />
        <path d={linea} className="grafica-area-linea" />
        <Promedio grafica={grafica} marco={marco} ancho={ancho} />
        {foco !== null && <line x1={xs[foco]} x2={xs[foco]} y1={marco.arriba} y2={marco.base} className="grafica-cruz" />}
        {coordenadas.map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={foco === i ? 7 : 4.5} className="grafica-area-punto" />
        ))}
        <rect
          x={marco.izquierda}
          y={marco.arriba}
          width={marco.interno.w}
          height={marco.interno.h}
          fill="transparent"
          onMouseMove={mover}
          onMouseLeave={() => {
            setFoco(null)
            ocultar()
          }}
        />
      </svg>
      {nodo}
    </div>
  )
}

/** Líneas: una por serie, con sus puntos; sirve para meses y para categorías. */
function Linea({ grafica, ancho, alto, alElegir, elegible }: PropsDibujo) {
  const { marco: caja, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<number | null>(null)
  const vivo = useInterpolado(destinoDe(grafica), { duracion: 1100 })
  const marco = useMarcoTiempo(grafica, ancho, alto, true)
  const n = grafica.puntos.length
  const margen = n > 1 ? 0 : marco.interno.w / 2
  const paso = n > 1 ? marco.interno.w / (n - 1) : 0
  const xs = grafica.puntos.map((_, i) => marco.izquierda + margen + paso * i)
  const series = grafica.series.length > 1 ? grafica.series : [grafica.series[0]]

  function mover(evento: MouseEvent<SVGRectElement>) {
    const lado = evento.currentTarget.getBoundingClientRect()
    const i = Math.max(0, Math.min(n - 1, Math.round((evento.clientX - lado.left) / (paso || 1))))
    setFoco(i)
    const p = grafica.puntos[i]
    mostrar(evento, <Detalle grafica={grafica} nombre={p.nombre} valores={p.valores} />)
  }

  return (
    <div className="grafica-lienzo" ref={caja}>
      <svg width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={grafica.titulo}>
        <Ejes grafica={grafica} marco={marco} ancho={ancho} xs={xs} />
        {series.length === 1 && <Promedio grafica={grafica} marco={marco} ancho={ancho} />}
        {foco !== null && <line x1={xs[foco]} x2={xs[foco]} y1={marco.arriba} y2={marco.base} className="grafica-cruz" />}
        {series.map((serie, s) => {
          const color = series.length > 1 ? `var(--serie-${(s % 5) + 1})` : 'var(--primario)'
          const puntos = grafica.puntos.map((p, i) => [xs[i], marco.yDe(vivo[p.nombre]?.[s] ?? 0)] as [number, number])
          return (
            <g key={serie?.clave ?? s} style={{ color }}>
              <path d={curva(puntos)} className="grafica-linea" />
              {puntos.map(([x, y], i) => (
                <circle key={i} cx={x} cy={y} r={foco === i ? 6.5 : 4} className="grafica-linea-punto" />
              ))}
            </g>
          )
        })}
        <rect
          x={marco.izquierda}
          y={marco.arriba}
          width={marco.interno.w}
          height={marco.interno.h}
          fill="transparent"
          style={{ cursor: alElegir ? 'pointer' : undefined }}
          onMouseMove={mover}
          onMouseLeave={() => {
            setFoco(null)
            ocultar()
          }}
          onClick={() => {
            const nombre = foco !== null ? grafica.puntos[foco]?.nombre : undefined
            if (nombre && alElegir && (elegible?.(nombre) ?? true)) alElegir(nombre)
          }}
        />
      </svg>
      {series.length > 1 && (
        <ul className="grafica-leyenda">
          {series.map((serie, s) => (
            <li key={serie.clave}>
              <span style={{ background: `var(--serie-${(s % 5) + 1})` }} aria-hidden />
              {serie.nombre}
            </li>
          ))}
        </ul>
      )}
      {nodo}
    </div>
  )
}

/* ---------------------------------------------------------------- mapa de bloques */

type Bloque = { nombre: string; valor: number; x: number; y: number; w: number; h: number }

/** Reparte el rectángulo en bloques proporcionales lo más cuadrados posible (squarified). */
function repartir(items: { nombre: string; valor: number }[], ancho: number, alto: number): Bloque[] {
  const total = suma(items.map((i) => i.valor)) || 1
  const escala = (ancho * alto) / total
  const areas = items.map((i) => ({ ...i, area: i.valor * escala }))
  const peor = (fila: number[], lado: number) => {
    const s = suma(fila)
    return Math.max((lado * lado * Math.max(...fila)) / (s * s), (s * s) / (lado * lado * Math.min(...fila)))
  }
  const salida: Bloque[] = []
  let [x, y, w, h] = [0, 0, ancho, alto]
  let i = 0
  while (i < areas.length) {
    const lado = Math.min(w, h)
    const fila = [areas[i]]
    let j = i + 1
    while (j < areas.length && peor([...fila, areas[j]].map((a) => a.area), lado) <= peor(fila.map((a) => a.area), lado)) {
      fila.push(areas[j])
      j++
    }
    const s = suma(fila.map((a) => a.area))
    if (w >= h) {
      const columna = s / h
      let cy = y
      for (const a of fila) {
        salida.push({ nombre: a.nombre, valor: a.valor, x, y: cy, w: columna, h: a.area / columna })
        cy += a.area / columna
      }
      x += columna
      w -= columna
    } else {
      const renglon = s / w
      let cx = x
      for (const a of fila) {
        salida.push({ nombre: a.nombre, valor: a.valor, x: cx, y, w: a.area / renglon, h: renglon })
        cx += a.area / renglon
      }
      y += renglon
      h -= renglon
    }
    i = j
  }
  return salida
}

function Arbol({ grafica, ancho, alto, alElegir, elegible }: PropsDibujo) {
  const { marco, mostrar, ocultar, nodo } = useGlobo()
  const [foco, setFoco] = useState<string | null>(null)
  const items = grafica.puntos
    .map((p) => ({ nombre: p.nombre, valor: p.valores[0] }))
    .filter((p) => p.valor > 0)
    .sort((a, b) => b.valor - a.valor)
  const total = suma(items.map((i) => i.valor)) || 1
  const bloques = repartir(items, ancho, alto)
  const vivo = useInterpolado(Object.fromEntries(bloques.map((b) => [b.nombre, [b.x, b.y, b.w, b.h]])), {
    duracion: 900,
    inicial: (_, [x, y, w, h]) => [x + w / 2, y + h / 2, 0, 0],
  })
  const tono = (i: number) => (items.length > 1 ? 1 - (i / (items.length - 1)) * 0.55 : 1)

  return (
    <div className="grafica-lienzo" ref={marco}>
      <svg width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={grafica.titulo}>
        {bloques.map((b, i) => {
          const [x, y, w, h] = vivo[b.nombre] ?? [0, 0, 0, 0]
          const otros = b.nombre === 'Otros'
          const opacidad = otros ? 1 : tono(i)
          const claro = !otros && opacidad >= 0.72
          const elegir = elegible?.(b.nombre)
          return (
            <g
              key={b.nombre}
              className={`grafica-bloque ${foco && foco !== b.nombre ? 'apagada' : ''} ${elegir ? 'elegible' : ''}`}
              onMouseEnter={() => setFoco(b.nombre)}
              onMouseMove={(e) =>
                mostrar(
                  e,
                  <>
                    <strong>{b.nombre}</strong>
                    <span className="grafica-globo-linea">
                      {completo(b.valor, grafica.formato)} · {Math.round((b.valor / total) * 100)}%
                    </span>
                  </>,
                )
              }
              onMouseLeave={() => {
                setFoco(null)
                ocultar()
              }}
              onClick={() => elegir && alElegir?.(b.nombre)}
            >
              <rect
                x={x + 2}
                y={y + 2}
                width={Math.max(0, w - 4)}
                height={Math.max(0, h - 4)}
                rx={8}
                style={{ fill: otros ? 'var(--serie-otros)' : 'var(--serie-1)', fillOpacity: opacidad }}
              />
              {w > 84 && h > 46 && (
                <text x={x + 12} y={y + 24} className={`grafica-texto fuerte ${claro ? 'sobre-color' : ''}`}>
                  {recortar(b.nombre.split(' · ').at(-1) ?? b.nombre, w - 22, 12.5)}
                </text>
              )}
              {w > 56 && h > 30 && (
                <text
                  x={x + 12}
                  y={w > 84 && h > 46 ? y + 42 : y + 21}
                  className={`grafica-texto pequeno ${claro ? 'sobre-color' : ''}`}
                >
                  {corto(b.valor, grafica.formato)} · {Math.round((b.valor / total) * 100)}%
                </text>
              )}
            </g>
          )
        })}
      </svg>
      {nodo}
    </div>
  )
}

/* ---------------------------------------------------------------- tarjeta */

function TablaGrafica({ grafica }: { grafica: Grafica }) {
  return (
    <div className="tabla-contenedor grafica-tabla">
      <table>
        <thead>
          <tr>
            <th />
            {grafica.series.map((s) => (
              <th key={s.clave} className="derecha">
                {s.nombre}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {grafica.puntos.map((p) => (
            <tr key={p.nombre}>
              <td>{p.nombre}</td>
              {p.valores.map((v, i) => (
                <td key={i} className="derecha">
                  {completo(v, grafica.formato)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const DIBUJOS: Record<Vista, (p: PropsDibujo) => ReactNode> = {
  dona: Dona,
  medidor: Medidor,
  barras: Barras,
  columnas: Columnas,
  area: Area,
  linea: Linea,
  arbol: Arbol,
}

type PropsTarjeta = {
  grafica: Grafica
  alto?: number
  alElegir?: (nombre: string) => void
  elegible?: (nombre: string) => boolean
  alAmpliar?: () => void
  /** Sin tarjeta ni herramientas: para el modo presentación. */
  desnuda?: boolean
  /** Forma con la que arranca, si no es la del catálogo. */
  vistaInicial?: Vista
}

/** Una gráfica con sus herramientas: cambiar de forma, ver los datos, descargarla y presentarla. */
export function TarjetaGrafica({ grafica, alto = 250, alElegir, elegible, alAmpliar, desnuda, vistaInicial }: PropsTarjeta) {
  const opciones = alternativas(grafica)
  const [vista, setVista] = useState<Vista>(vistaInicial ?? grafica.tipo)
  const [tabla, setTabla] = useState(false)
  const [lienzo, ancho] = useAncho<HTMLDivElement>()
  const vacia = !grafica.puntos.some((p) => p.valores.some(Boolean))
  const Dibujo = DIBUJOS[vista]

  async function descargar() {
    const svg = lienzo.current?.querySelector('svg')
    if (svg) await descargarPng(svg, grafica.titulo, `${grafica.titulo}.png`)
  }

  const cuerpo = (
    <div className="grafica-cuerpo" ref={lienzo}>
      {vacia ? (
        <Vacio>Sin datos para graficar.</Vacio>
      ) : tabla ? (
        <TablaGrafica grafica={grafica} />
      ) : (
        ancho > 0 && (
          <div key={vista} className="grafica-entrada">
            <Dibujo grafica={grafica} ancho={ancho} alto={alto} alElegir={alElegir} elegible={elegible} />
          </div>
        )
      )}
    </div>
  )
  if (desnuda) return cuerpo

  const herramientas = (
    <div className="grafica-herramientas">
      {opciones.length > 1 && !tabla && (
        <div className="grafica-vistas" role="group" aria-label="Forma de la gráfica">
          {opciones.map((o) => {
            const Icono = VISTAS[o].icono
            return (
              <button
                key={o}
                type="button"
                className={vista === o ? 'activa' : undefined}
                aria-pressed={vista === o}
                title={VISTAS[o].nombre}
                onClick={() => setVista(o)}
              >
                <Icono size={15} aria-hidden />
              </button>
            )
          })}
        </div>
      )}
      <button type="button" className={`grafica-boton ${tabla ? 'activa' : ''}`} aria-pressed={tabla} title="Ver los datos" onClick={() => setTabla(!tabla)}>
        <Table2 size={15} aria-hidden />
      </button>
      <button type="button" className="grafica-boton" title="Descargar imagen" onClick={descargar} disabled={tabla || vacia}>
        <ImageDown size={15} aria-hidden />
      </button>
      {alAmpliar && (
        <button type="button" className="grafica-boton" title="Presentar" onClick={alAmpliar}>
          <Maximize2 size={15} aria-hidden />
        </button>
      )}
    </div>
  )

  return (
    <Tarjeta titulo={grafica.titulo} className="grafica" acciones={herramientas}>
      {grafica.filtro && !tabla && !vacia && (
        <p className="grafica-ayuda">
          <MousePointerClick size={13} aria-hidden /> Haga clic en la gráfica para filtrar el reporte
        </p>
      )}
      {cuerpo}
    </Tarjeta>
  )
}

type PropsGraficas = {
  graficas: Grafica[]
  alElegir: (grafica: Grafica, nombre: string) => void
  elegible: (grafica: Grafica, nombre: string) => boolean
  alAmpliar: (indice: number) => void
}

export function Graficas({ graficas, alElegir, elegible, alAmpliar }: PropsGraficas) {
  if (!graficas.length) return null
  return (
    <section className={`graficas graficas-${graficas.length}`}>
      {graficas.map((g, i) => (
        <TarjetaGrafica
          key={g.titulo}
          grafica={g}
          alElegir={(n) => alElegir(g, n)}
          elegible={(n) => elegible(g, n)}
          alAmpliar={() => alAmpliar(i)}
        />
      ))}
    </section>
  )
}
