import { useState } from 'react'
import type { FormEvent } from 'react'
import { BadgeCheck, CircleAlert, FileText, PackageCheck } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import type { Asignacion, EstadoBien, PazYSalvo, Solicitante } from '../api/tipos'
import { ESTADOS } from '../api/tipos'
import { abrirPdf } from '../descargas'
import { useSesion } from '../sesion'
import { useCarga } from '../utilidades'
import { Alerta, Boton, CampoSelector, Casilla, Codigo, Dialogo, EstadoCarga, Selector } from './ui'

const GRAVEDAD: Record<EstadoBien, number> = { bueno: 0, regular: 1, danado: 2 }

type Recepcion = { recibir: boolean; estado: EstadoBien; novedad: string }

/** Recibir los bienes que la persona tenía a cargo: todos o algunos, con el estado en que llegan. */
export function DialogoRecibir({ asignacion, alCerrar, alGuardar }: { asignacion: Asignacion; alCerrar: () => void; alGuardar: () => void }) {
  const pendientes = asignacion.items.filter((i) => !i.devuelto_en)
  const [datos, setDatos] = useState<Record<string, Recepcion>>(() =>
    Object.fromEntries(pendientes.map((i) => [i.codigo, { recibir: true, estado: i.estado_entrega, novedad: '' }])),
  )
  const [error, setError] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)
  const elegidos = pendientes.filter((i) => datos[i.codigo]?.recibir)
  const cambiar = (codigo: string, cambio: Partial<Recepcion>) => setDatos({ ...datos, [codigo]: { ...datos[codigo], ...cambio } })

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      await api.post(`/api/asignaciones/${asignacion.id}/recibir/`, {
        items: elegidos.map((i) => ({ codigo: i.codigo, estado: datos[i.codigo].estado, novedad: datos[i.codigo].novedad })),
      })
      alGuardar()
    } catch (e) {
      setError(e instanceof ErrorApi ? Object.values(e.campos).flat().join(' ') : (e as Error).message)
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Dialogo
      titulo={`Recibir de ${asignacion.persona_nombre}`}
      icono={PackageCheck}
      subtitulo={`${asignacion.numero} · marque lo que devuelve y cómo llega`}
      alCerrar={alCerrar}
      alEnviar={guardar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cancelar</Boton>
          <Boton type="submit" variante="primario" icono={PackageCheck} cargando={guardando && 'Recibiendo…'} disabled={!elegidos.length}>
            Recibir {elegidos.length} de {pendientes.length}
          </Boton>
        </>
      }
    >
      <ul className="recibir-lista">
        {pendientes.map((i) => {
          const d = datos[i.codigo]
          const peor = GRAVEDAD[d.estado] > GRAVEDAD[i.estado_entrega]
          return (
            <li key={i.codigo} className={d.recibir ? '' : 'apagada'}>
              <div className="recibir-cabeza">
                <Casilla etiqueta="" marcada={d.recibir} alCambiar={(m) => cambiar(i.codigo, { recibir: m })} />
                <Codigo valor={i.codigo} />
                <span className="recibir-nombre">{i.nombre}</span>
                <Selector
                  value={d.estado}
                  disabled={!d.recibir}
                  opciones={ESTADOS}
                  alCambiar={(v) => cambiar(i.codigo, { estado: v as EstadoBien })}
                  aria-label={`Estado en que llega ${i.codigo}`}
                />
              </div>
              {d.recibir && peor && (
                <input
                  className="recibir-novedad"
                  required
                  placeholder={`Se entregó ${i.estado_entrega_nombre.toLowerCase()}: ¿qué pasó?`}
                  value={d.novedad}
                  onChange={(e) => cambiar(i.codigo, { novedad: e.target.value })}
                />
              )}
            </li>
          )
        })}
      </ul>
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}

/** Paz y salvo de una persona: qué debe todavía y el certificado para imprimir. */
export function DialogoPazYSalvo({ alCerrar }: { alCerrar: () => void }) {
  const { usuario } = useSesion()
  const opera = usuario?.capacidades.includes('asignaciones.editar') ?? false
  const [persona, setPersona] = useState(opera ? '' : String(usuario?.id ?? ''))
  const personas = useCarga(() => (opera ? api.get<Solicitante[]>('/api/prestamos/solicitantes/') : Promise.resolve([])), [opera])
  const estado = useCarga(
    () => (persona ? api.get<PazYSalvo>(`/api/asignaciones/paz-y-salvo/${persona}/`) : Promise.resolve(null)),
    [persona],
  )
  const [error, setError] = useState<string | null>(null)

  async function certificado() {
    setError(null)
    try {
      await abrirPdf(api.descargar(`/api/asignaciones/paz-y-salvo/${persona}/`, { formato: 'pdf' }), 'paz-y-salvo.pdf')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <Dialogo
      titulo="Paz y salvo"
      icono={BadgeCheck}
      subtitulo="Para el cierre de año o el retiro de una persona."
      alCerrar={alCerrar}
      acciones={
        <>
          <Boton onClick={alCerrar}>Cerrar</Boton>
          <Boton variante="primario" icono={FileText} onClick={certificado} disabled={!estado.datos}>
            Certificado PDF
          </Boton>
        </>
      }
    >
      {opera && (
        <CampoSelector
          etiqueta="Persona"
          vacia="Seleccione"
          opciones={(personas.datos ?? []).map((p) => ({ valor: p.id, nombre: p.nombre }))}
          value={persona}
          onChange={(e) => setPersona(e.target.value)}
        />
      )}
      <EstadoCarga cargando={estado.cargando && Boolean(persona)} error={estado.error} />
      {estado.datos &&
        (estado.datos.paz_y_salvo ? (
          <div className="paz-ok">
            <BadgeCheck size={40} aria-hidden />
            <strong>A paz y salvo</strong>
            <span className="tenue">No tiene bienes a cargo ni préstamos pendientes.</span>
          </div>
        ) : (
          <>
            <Alerta tipo="aviso" icono={CircleAlert}>
              Tiene {estado.datos.pendientes.length} {estado.datos.pendientes.length === 1 ? 'bien pendiente' : 'bienes pendientes'} por devolver.
            </Alerta>
            <ul className="consumo-pedido">
              {estado.datos.pendientes.map((p) => (
                <li key={p.codigo}>
                  <span>
                    <strong>{p.nombre}</strong>
                    <span className="tenue">
                      {p.codigo} · {p.documento}
                    </span>
                  </span>
                  <span className={p.situacion === 'Prestado' ? 'chip chip-regular' : 'chip chip-info'}>{p.situacion}</span>
                </li>
              ))}
            </ul>
          </>
        ))}
      {error && <Alerta tipo="error">{error}</Alerta>}
    </Dialogo>
  )
}
