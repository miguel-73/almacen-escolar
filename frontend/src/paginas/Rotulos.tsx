import { useState } from 'react'
import type { CSSProperties } from 'react'
import { useMarca } from '../marca'
import { FileDown, Printer, QrCode } from 'lucide-react'
import type { FormEvent } from 'react'
import { api } from '../api/cliente'
import type { Entrada, Pagina, Ubicacion } from '../api/tipos'
import {
  Alerta,
  Boton,
  CampoArea,
  CampoSelector,
  CampoTexto,
  Encabezado,
  EstadoCarga,
  OpcionesRadio,
  Rejilla,
  Tarjeta,
} from '../componentes/ui'
import { descargarRotulos, guardarPapel, PAPELES, papelGuardado } from '../rotulos'
import type { Papel, SolicitudRotulos } from '../rotulos'
import { formatear, opcionesDe, useCarga } from '../utilidades'

type Criterio = 'entrada' | 'ubicacion' | 'codigos'

const CRITERIOS: { valor: Criterio; nombre: string }[] = [
  { valor: 'entrada', nombre: 'Toda una entrada' },
  { valor: 'ubicacion', nombre: 'Todo lo de una ubicación' },
  { valor: 'codigos', nombre: 'Códigos sueltos (reimpresión)' },
]

/** QR de muestra: mismo aspecto que el real (esquinas de posición y módulos), solo para la vista previa. */
function QrMuestra({ texto }: { texto: string }) {
  const n = 21
  let semilla = [...texto].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7)
  const azar = () => ((semilla = (semilla * 1103515245 + 12345) >>> 0) / 2 ** 32)
  const esquina = (f: number, c: number) => [[0, 0], [0, n - 7], [n - 7, 0]].some(([y, x]) => f >= y && f < y + 7 && c >= x && c < x + 7)
  const modulos: [number, number][] = []
  for (let f = 0; f < n; f++) for (let c = 0; c < n; c++) if (!esquina(f, c) && azar() > 0.52) modulos.push([c, f])
  return (
    <svg viewBox={`-1 -1 ${n + 2} ${n + 2}`} className="rotulo-qr" aria-hidden>
      <rect x={-1} y={-1} width={n + 2} height={n + 2} fill="#fff" />
      {[[0, 0], [n - 7, 0], [0, n - 7]].map(([x, y]) => (
        <g key={`${x}-${y}`}>
          <rect x={x} y={y} width={7} height={7} fill="#000" />
          <rect x={x + 1} y={y + 1} width={5} height={5} fill="#fff" />
          <rect x={x + 2} y={y + 2} width={3} height={3} fill="#000" />
        </g>
      ))}
      {modulos.map(([x, y]) => (
        <rect key={`${x}-${y}`} x={x} y={y} width={1.02} height={1.02} fill="#000" />
      ))}
    </svg>
  )
}

/** El rótulo dibujado a su tamaño real en milímetros (en pantalla, aproximado). */
function VistaRotulo({ papel, codigo, nombre, lugar }: { papel: Papel; codigo: string; nombre: string; lugar: string }) {
  const { institucion } = useMarca()
  const { ancho, alto } = PAPELES.find((p) => p.valor === papel)!
  const k = alto / 25.4
  return (
    <div className="rotulo-vista" style={{ width: `${ancho}mm`, height: `${alto}mm`, fontSize: `${k * 2.4}mm` }}>
      <QrMuestra texto={codigo} />
      <div className="rotulo-vista-texto">
        <small>{institucion?.nombre ?? 'Institución educativa'}</small>
        <strong style={{ '--letras': codigo.length } as CSSProperties}>{codigo}</strong>
        <span>{nombre}</span>
        <small>{lugar}</small>
      </div>
    </div>
  )
}

export default function Rotulos() {
  const opciones = useCarga(
    () =>
      Promise.all([
        api.get<Pagina<Entrada>>('/api/inventario/entradas/'),
        api.get<Ubicacion[]>('/api/inventario/ubicaciones/'),
      ]),
    [],
  )
  const [entradas, ubicaciones] = opciones.datos ?? [null, []]
  const [criterio, setCriterio] = useState<Criterio>('entrada')
  const [entrada, setEntrada] = useState('')
  const [ubicacion, setUbicacion] = useState('')
  const [codigos, setCodigos] = useState('')
  const [inicio, setInicio] = useState(1)
  const [papel, setPapel] = useState<Papel>(papelGuardado)

  function elegirPapel(p: Papel) {
    setPapel(p)
    guardarPapel(p)
  }
  const [error, setError] = useState<string | null>(null)
  const [generando, setGenerando] = useState(false)

  async function generar(evento: FormEvent) {
    evento.preventDefault()
    setError(null)
    setGenerando(true)
    const solicitud: SolicitudRotulos = { papel, ...(papel === 'carta30' && { inicio }) }
    if (criterio === 'entrada') solicitud.entrada = Number(entrada)
    if (criterio === 'ubicacion') solicitud.ubicacion = Number(ubicacion)
    if (criterio === 'codigos') {
      solicitud.codigos = [
        ...new Set(
          codigos
            .split(/[\s,]+/)
            .map((c) => c.trim().toUpperCase())
            .filter(Boolean),
        ),
      ]
    }
    try {
      await descargarRotulos(solicitud)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setGenerando(false)
    }
  }

  return (
    <>
      <Encabezado titulo="Rótulos" icono={QrCode} subtitulo="PDF listo para la impresora de etiquetas (uno por página) o para hoja carta de 30." />
      <EstadoCarga cargando={opciones.cargando} error={opciones.error} />
      <form onSubmit={generar}>
        <Rejilla>
          <Tarjeta titulo="Qué rotular" icono={QrCode}>
            <OpcionesRadio etiqueta="Criterio" valor={criterio} opciones={CRITERIOS} alCambiar={setCriterio} />
            {criterio === 'entrada' && (
              <CampoSelector
                etiqueta="Entrada"
                vacia="Seleccione"
                opciones={(entradas?.results ?? []).map((e) => ({
                  valor: e.id,
                  nombre: `${formatear.fecha(e.fecha)} · ${e.tipo_nombre} · ${e.origen} (${e.total_bienes})`,
                }))}
                value={entrada}
                onChange={(e) => setEntrada(e.target.value)}
                required
              />
            )}
            {criterio === 'ubicacion' && (
              <CampoSelector
                etiqueta="Ubicación"
                vacia="Seleccione"
                opciones={opcionesDe(ubicaciones, (u) => `${u.sede_nombre} / ${u.nombre}`)}
                value={ubicacion}
                onChange={(e) => setUbicacion(e.target.value)}
                required
              />
            )}
            {criterio === 'codigos' && (
              <CampoArea
                etiqueta="Códigos"
                placeholder="TEC-00004, TEC-00011"
                rows={4}
                value={codigos}
                onChange={(e) => setCodigos(e.target.value)}
                required
              />
            )}
          </Tarjeta>
          <Tarjeta titulo="Cómo imprimir" icono={Printer}>
            <div className="rotulo-papeles" role="radiogroup" aria-label="Papel">
              {PAPELES.map((p) => (
                <button
                  key={p.valor}
                  type="button"
                  role="radio"
                  aria-checked={papel === p.valor}
                  className={`rotulo-papel ${papel === p.valor ? 'activo' : ''}`}
                  onClick={() => elegirPapel(p.valor)}
                >
                  <span className="rotulo-papel-forma" style={{ aspectRatio: `${p.ancho} / ${p.alto}` }} aria-hidden />
                  <strong>{p.nombre}</strong>
                  <small>{p.detalle}</small>
                </button>
              ))}
            </div>
            <div className="rotulo-mesa">
              <VistaRotulo
                papel={papel}
                codigo={criterio === 'codigos' && codigos.trim() ? codigos.trim().split(/[\s,]+/)[0].toUpperCase() : 'TEC-00012'}
                nombre="Portátil Lenovo ThinkPad"
                lugar="Sede principal / Sala de sistemas 1"
              />
              <span className="tenue">Tamaño real · al escanear el QR se abre la ficha del bien</span>
            </div>
            {papel === 'carta30' ? (
              <>
                <CampoTexto
                  etiqueta="Empezar en la casilla"
                  ayuda="Hoja carta de 30 rótulos (3 x 10). Sirve para aprovechar hojas ya usadas."
                  type="number"
                  min={1}
                  max={30}
                  value={inicio}
                  onChange={(e) => setInicio(Number(e.target.value))}
                />
                <div className="hoja-mini" aria-hidden>
                  {Array.from({ length: 30 }, (_, i) => (
                    <span key={i} className={i + 1 < inicio ? 'usada' : i + 1 === inicio ? 'inicio' : undefined} />
                  ))}
                </div>
              </>
            ) : (
              <p className="tenue rotulo-nota">
                Cada rótulo sale en su propia página del tamaño exacto de la etiqueta. En la impresora elija ese mismo tamaño de papel y escala al 100 %.
              </p>
            )}
            {error && <Alerta tipo="error">{error}</Alerta>}
            <Boton type="submit" variante="primario" icono={FileDown} cargando={generando && 'Generando…'}>
              Generar PDF
            </Boton>
          </Tarjeta>
        </Rejilla>
      </form>
    </>
  )
}
