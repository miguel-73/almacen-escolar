import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { KeyboardEvent, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { ArrowLeftRight, ChartColumn, CornerDownLeft, PackagePlus, QrCode, Search } from 'lucide-react'
import { useNavigate } from 'react-router'
import { api } from '../api/cliente'
import type { BienLista, Capacidad, DefinicionReporte, Pagina } from '../api/tipos'
import { useSesion } from '../sesion'
import { IconoCategoria } from './IconoCategoria'
import { EtiquetaEstado } from './ui'

export type PaginaBuscable = { ruta: string; nombre: string; icono: LucideIcon }

type Resultado = { clave: string; grupo: string; titulo: string; detalle?: string; icono: ReactNode; extra?: ReactNode; ir: string }

const ACCIONES: { ruta: string; nombre: string; icono: LucideIcon; puede: Capacidad }[] = [
  { ruta: '/entradas/nueva', nombre: 'Registrar una entrada', icono: PackagePlus, puede: 'inventario.editar' },
  { ruta: '/prestamos/nuevo', nombre: 'Hacer un préstamo', icono: ArrowLeftRight, puede: 'prestamos.editar' },
  { ruta: '/rotulos', nombre: 'Imprimir rótulos', icono: QrCode, puede: 'inventario.editar' },
]

const normal = (texto: string) =>
  texto
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')

/** Buscador de todo el sistema (Ctrl+K): bienes por código o nombre, pantallas, acciones y reportes. */
export function Buscador({ paginas, alCerrar }: { paginas: PaginaBuscable[]; alCerrar: () => void }) {
  const { usuario } = useSesion()
  const navegar = useNavigate()
  const campo = useRef<HTMLInputElement>(null)
  const [texto, setTexto] = useState('')
  const [bienes, setBienes] = useState<BienLista[]>([])
  const [reportes, setReportes] = useState<DefinicionReporte[]>([])
  const [elegido, setElegido] = useState(0)
  const puede = (c: Capacidad) => usuario?.capacidades.includes(c) ?? false

  useEffect(() => {
    campo.current?.focus()
    if (usuario?.capacidades.includes('reportes.ver'))
      api.get<DefinicionReporte[]>('/api/reportes/').then(setReportes).catch(() => setReportes([]))
  }, [usuario])

  useEffect(() => {
    // Un lector de QR escribe la dirección de la ficha: se busca el código del final.
    const consulta = texto.trim().split('/').filter(Boolean).at(-1) ?? ''
    if (consulta.length < 2) return
    const espera = setTimeout(() => {
      api
        .get<Pagina<BienLista>>('/api/inventario/bienes/', { q: consulta })
        .then((p) => setBienes(p.results.slice(0, 6)))
        .catch(() => setBienes([]))
    }, 200)
    return () => clearTimeout(espera)
  }, [texto])

  const buscado = normal(texto.trim().split('/').filter(Boolean).at(-1) ?? '')
  const coincide = (t: string) => !buscado || normal(t).includes(buscado)
  const resultados: Resultado[] = [
    ...(buscado.length >= 2 ? bienes : []).map((b) => ({
      clave: `bien-${b.id}`,
      grupo: 'Bienes',
      titulo: `${b.codigo} · ${b.nombre}`,
      detalle: b.ubicacion_nombre,
      icono: b.foto ? <img src={b.foto} alt="" className="buscador-miniatura" /> : <IconoCategoria nombre={b.categoria_nombre} tamano={16} />,
      extra: <EtiquetaEstado estado={b.estado} nombre={b.estado_nombre} />,
      ir: `/bienes/${b.codigo}`,
    })),
    ...ACCIONES.filter((a) => puede(a.puede) && coincide(a.nombre)).map((a) => ({
      clave: a.ruta,
      grupo: 'Acciones',
      titulo: a.nombre,
      icono: <a.icono size={16} aria-hidden />,
      ir: a.ruta,
    })),
    ...paginas
      .filter((p) => coincide(p.nombre))
      .map((p) => ({ clave: `pagina-${p.ruta}`, grupo: 'Ir a', titulo: p.nombre, icono: <p.icono size={16} aria-hidden />, ir: p.ruta })),
    ...reportes
      .filter((r) => coincide(`${r.titulo} ${r.descripcion}`))
      .map((r) => ({
        clave: `reporte-${r.clave}`,
        grupo: 'Reportes',
        titulo: r.titulo,
        detalle: r.descripcion,
        icono: <ChartColumn size={16} aria-hidden />,
        ir: `/reportes/${r.clave}`,
      })),
  ].slice(0, 14)
  const actual = Math.min(elegido, Math.max(0, resultados.length - 1))

  function ir(resultado: Resultado | undefined) {
    if (!resultado) return
    alCerrar()
    navegar(resultado.ir)
  }

  function tecla(evento: KeyboardEvent) {
    if (evento.key === 'ArrowDown') {
      evento.preventDefault()
      setElegido((actual + 1) % Math.max(1, resultados.length))
    } else if (evento.key === 'ArrowUp') {
      evento.preventDefault()
      setElegido((actual - 1 + resultados.length) % Math.max(1, resultados.length))
    } else if (evento.key === 'Enter') {
      evento.preventDefault()
      ir(resultados[actual])
    } else if (evento.key === 'Escape') {
      alCerrar()
    }
  }

  return createPortal(
    <div className="buscador-velo" onMouseDown={alCerrar}>
      <div className="buscador" role="dialog" aria-modal="true" aria-label="Buscar en el sistema" onMouseDown={(e) => e.stopPropagation()}>
        <div className="buscador-campo">
          <Search size={20} aria-hidden />
          <input
            ref={campo}
            value={texto}
            onChange={(e) => {
              setTexto(e.target.value)
              setElegido(0)
            }}
            onKeyDown={tecla}
            placeholder="Busque un bien, una pantalla o un reporte…"
            aria-label="Buscar"
          />
          <kbd>Esc</kbd>
        </div>
        <ul className="buscador-resultados" role="listbox">
          {resultados.map((r, i) => (
            <li key={r.clave} role="option" aria-selected={i === actual}>
              {(i === 0 || resultados[i - 1].grupo !== r.grupo) && <span className="buscador-grupo">{r.grupo}</span>}
              <button
                type="button"
                className={i === actual ? 'activo' : undefined}
                onMouseEnter={() => setElegido(i)}
                onClick={() => ir(r)}
              >
                <span className="buscador-icono">{r.icono}</span>
                <span className="buscador-texto">
                  <strong>{r.titulo}</strong>
                  {r.detalle && <span>{r.detalle}</span>}
                </span>
                {r.extra}
                {i === actual && <CornerDownLeft size={15} aria-hidden className="buscador-enter" />}
              </button>
            </li>
          ))}
          {!resultados.length && <li className="buscador-vacio">Nada coincide con “{texto}”.</li>}
        </ul>
        <div className="buscador-pie">
          <span>
            <kbd>↑</kbd> <kbd>↓</kbd> moverse
          </span>
          <span>
            <kbd>Enter</kbd> abrir
          </span>
          <span>Escanee un rótulo o escriba un código</span>
        </div>
      </div>
    </div>,
    document.body,
  )
}
