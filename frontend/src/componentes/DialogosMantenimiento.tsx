import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Ban, CalendarPlus, CircleCheck, Repeat, ShieldCheck, Wrench } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import type { EstadoBien, Mantenimiento, TipoMantenimiento } from '../api/tipos'
import { ESTADOS } from '../api/tipos'
import { hoyISO } from '../utilidades'
import { Alerta, Boton, CampoArea, CampoSelector, CampoTexto, Dialogo } from './ui'

function mensaje(e: unknown): string {
  return e instanceof ErrorApi ? Object.values(e.campos).flat().join(' ') : (e as Error).message
}

/** Envía y avisa; el error queda dentro del diálogo para corregir sin perder lo escrito. */
function useEnvio<T>(enviar: () => Promise<T>, alGuardar: (respuesta: T) => void) {
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  async function alEnviar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      alGuardar(await enviar())
    } catch (e) {
      setError(mensaje(e))
    } finally {
      setEnviando(false)
    }
  }
  return { error, enviando, alEnviar }
}

const TIPOS: { valor: TipoMantenimiento; nombre: string; ayuda: string; icono: typeof Wrench }[] = [
  { valor: 'preventivo', nombre: 'Preventivo', ayuda: 'Revisión o limpieza para que no falle', icono: ShieldCheck },
  { valor: 'correctivo', nombre: 'Correctivo', ayuda: 'Arreglar algo que ya falló', icono: Wrench },
]

const REPETIR = [
  { valor: '', nombre: 'Una sola vez' },
  { valor: '3', nombre: 'Cada 3 meses' },
  { valor: '6', nombre: 'Cada 6 meses' },
  { valor: '12', nombre: 'Cada año' },
]

/** Programar un mantenimiento: preventivo (que se puede repetir) o una reparación. */
export function DialogoProgramar({ codigo: codigoInicial = '', alCerrar, alGuardar }: { codigo?: string; alCerrar: () => void; alGuardar: (m: Mantenimiento) => void }) {
  const [codigo, setCodigo] = useState(codigoInicial)
  const [tipo, setTipo] = useState<TipoMantenimiento>('preventivo')
  const [fecha, setFecha] = useState(hoyISO())
  const [descripcion, setDescripcion] = useState('')
  const [tecnico, setTecnico] = useState('')
  const [cada, setCada] = useState('')
  const { error, enviando, alEnviar } = useEnvio(
    () =>
      api.post<Mantenimiento>('/api/mantenimientos/', {
        codigo,
        tipo,
        fecha_programada: fecha,
        descripcion,
        tecnico,
        cada_meses: tipo === 'preventivo' && cada ? Number(cada) : null,
      }),
    alGuardar,
  )

  return (
    <Dialogo
      titulo="Programar mantenimiento"
      icono={CalendarPlus}
      subtitulo="Queda en la agenda y en la hoja de vida del equipo."
      alCerrar={alCerrar}
      alEnviar={alEnviar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" icono={CalendarPlus} cargando={enviando && 'Programando…'}>
            Programar
          </Boton>
        </>
      }
    >
      <div className="mant-tipos" role="radiogroup" aria-label="Tipo de mantenimiento">
        {TIPOS.map(({ valor, nombre, ayuda, icono: Icono }) => (
          <button
            key={valor}
            type="button"
            role="radio"
            aria-checked={tipo === valor}
            className={`mant-tipo tipo-${valor} ${tipo === valor ? 'activo' : ''}`}
            onClick={() => setTipo(valor)}
          >
            <Icono size={18} aria-hidden />
            <span>
              <strong>{nombre}</strong>
              <small>{ayuda}</small>
            </span>
          </button>
        ))}
      </div>
      <CampoTexto
        etiqueta="Código del bien"
        required
        placeholder="TEC-00012"
        value={codigo}
        readOnly={Boolean(codigoInicial)}
        onChange={(e) => setCodigo(e.target.value)}
      />
      <CampoTexto etiqueta="Fecha" type="date" required value={fecha} onChange={(e) => setFecha(e.target.value)} />
      <CampoArea
        etiqueta={tipo === 'preventivo' ? 'Qué hay que hacer' : 'Qué falla'}
        required
        maxLength={500}
        placeholder={tipo === 'preventivo' ? 'Limpieza interna y cambio de pasta térmica' : 'No enciende; el bombillo hace un chasquido'}
        value={descripcion}
        onChange={(e) => setDescripcion(e.target.value)}
      />
      <CampoTexto
        etiqueta="Técnico o empresa"
        maxLength={150}
        placeholder="Opcional"
        value={tecnico}
        onChange={(e) => setTecnico(e.target.value)}
      />
      {tipo === 'preventivo' && (
        <CampoSelector
          etiqueta="Repetir"
          ayuda="Al terminarlo, el siguiente queda programado solo."
          opciones={REPETIR}
          value={cada}
          onChange={(e) => setCada(e.target.value)}
        />
      )}
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/** Cerrar el mantenimiento: qué se hizo, cuánto costó y cómo queda el equipo. */
export function DialogoTerminar({ mantenimiento: m, alCerrar, alGuardar }: { mantenimiento: Mantenimiento; alCerrar: () => void; alGuardar: () => void }) {
  const [resultado, setResultado] = useState('')
  const [estado, setEstado] = useState<EstadoBien>('bueno')
  const [costo, setCosto] = useState('')
  const { error, enviando, alEnviar } = useEnvio(
    () => api.post(`/api/mantenimientos/${m.id}/terminar/`, { resultado, estado_final: estado, costo: costo || '0' }),
    () => alGuardar(),
  )
  return (
    <Dialogo
      titulo={`Terminar · ${m.codigo}`}
      icono={CircleCheck}
      subtitulo={`${m.bien_nombre} · ${m.descripcion}`}
      alCerrar={alCerrar}
      alEnviar={alEnviar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" icono={CircleCheck} cargando={enviando && 'Guardando…'}>
            Terminar
          </Boton>
        </>
      }
    >
      <CampoArea
        etiqueta="Qué se hizo"
        required
        maxLength={500}
        placeholder="Se cambió la fuente de poder y se probó durante una hora."
        value={resultado}
        onChange={(e) => setResultado(e.target.value)}
      />
      <CampoSelector
        etiqueta="Cómo queda el equipo"
        opciones={ESTADOS}
        value={estado}
        onChange={(e) => setEstado(e.target.value as EstadoBien)}
      />
      <CampoTexto
        etiqueta="Costo"
        type="number"
        min={0}
        step={100}
        inputMode="numeric"
        placeholder="0"
        value={costo}
        onChange={(e) => setCosto(e.target.value)}
      />
      {m.cada_meses && (
        <p className="mant-repite">
          <Repeat size={14} aria-hidden /> El siguiente queda programado en {m.cada_meses} {m.cada_meses === 1 ? 'mes' : 'meses'}.
        </p>
      )}
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/** Cancelar un mantenimiento que todavía no empieza. */
export function DialogoCancelar({ mantenimiento: m, alCerrar, alGuardar }: { mantenimiento: Mantenimiento; alCerrar: () => void; alGuardar: () => void }) {
  const [motivo, setMotivo] = useState('')
  const { error, enviando, alEnviar } = useEnvio(() => api.post(`/api/mantenimientos/${m.id}/cancelar/`, { motivo }), () => alGuardar())
  return (
    <Dialogo
      titulo={`Cancelar · ${m.codigo}`}
      icono={Ban}
      subtitulo={m.descripcion}
      alCerrar={alCerrar}
      alEnviar={alEnviar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Volver</Boton>
          <Boton type="submit" variante="peligro" icono={Ban} cargando={enviando && 'Cancelando…'}>
            Cancelar mantenimiento
          </Boton>
        </>
      }
    >
      <CampoArea etiqueta="Por qué" required maxLength={500} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/** Fecha corta con el día de la semana: "jue 12 nov". */
export function DiaAgenda({ fecha, children }: { fecha: string; children?: ReactNode }) {
  const d = new Date(`${fecha}T12:00`)
  return (
    <span className="mant-dia" aria-label={d.toLocaleDateString('es-CO', { dateStyle: 'full' })}>
      <small>{d.toLocaleDateString('es-CO', { month: 'short' }).replace('.', '')}</small>
      <strong>{d.getDate()}</strong>
      {children}
    </span>
  )
}
