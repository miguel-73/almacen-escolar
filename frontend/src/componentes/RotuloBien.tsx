import { useState } from 'react'
import type { CSSProperties } from 'react'
import { Printer } from 'lucide-react'
import { api } from '../api/cliente'
import { descargarRotulos, PAPELES, papelGuardado } from '../rotulos'
import { useCarga } from '../utilidades'

type DatosRotulo = { codigo: string; nombre: string; ubicacion: string; institucion: string; url: string; qr: string[] }

/** El QR tal cual se imprime: los mismos módulos que el PDF, con su margen blanco. */
function Qr({ filas }: { filas: string[] }) {
  const n = filas.length
  const oscuros = filas.flatMap((fila, y) => [...fila].flatMap((m, x) => (m === '1' ? [`M${x} ${y}h1v1h-1z`] : [])))
  return (
    <svg viewBox={`-2 -2 ${n + 4} ${n + 4}`} className="rotulo-qr" role="img" aria-label="Código QR del rótulo" shapeRendering="crispEdges">
      <rect x={-2} y={-2} width={n + 4} height={n + 4} fill="#fff" />
      <path d={oscuros.join('')} fill="#000" />
    </svg>
  )
}

/** El rótulo de este bien, como queda pegado en el artículo. Al tocarlo se reimprime. */
export function RotuloBien({ codigo, puedeImprimir }: { codigo: string; puedeImprimir: boolean }) {
  const datos = useCarga(() => api.get<DatosRotulo>(`/api/inventario/bienes/${encodeURIComponent(codigo)}/rotulo/`), [codigo])
  const [imprimiendo, setImprimiendo] = useState(false)
  const papel = PAPELES.find((p) => p.valor === papelGuardado()) ?? PAPELES[0]
  const d = datos.datos
  if (!d) return <div className="ficha-rotulo ficha-rotulo-cargando" aria-hidden />

  async function imprimir() {
    setImprimiendo(true)
    await descargarRotulos({ codigos: [codigo] }).catch(() => undefined)
    setImprimiendo(false)
  }

  const etiqueta = (
    <div className="rotulo-vista ficha-rotulo-etiqueta" style={{ aspectRatio: `${papel.ancho} / ${papel.alto}` }}>
      <Qr filas={d.qr} />
      <div className="rotulo-vista-texto">
        <small>{d.institucion}</small>
        <strong style={{ '--letras': d.codigo.length } as CSSProperties}>{d.codigo}</strong>
        <span>{d.nombre}</span>
        <small>{d.ubicacion}</small>
      </div>
    </div>
  )

  return (
    <figure className="ficha-rotulo">
      {puedeImprimir ? (
        <button type="button" className="ficha-rotulo-boton" onClick={imprimir} disabled={imprimiendo} title="Reimprimir este rótulo">
          {etiqueta}
        </button>
      ) : (
        etiqueta
      )}
      <figcaption>
        {puedeImprimir && <Printer size={13} aria-hidden />}
        Rótulo · {papel.nombre}
        {puedeImprimir && (imprimiendo ? ' · abriendo…' : ' · toque para reimprimir')}
      </figcaption>
    </figure>
  )
}
