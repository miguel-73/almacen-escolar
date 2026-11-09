import { useState } from 'react'
import { ArrowLeftRight, ClipboardCheck, PackageCheck } from 'lucide-react'
import type { FormEvent } from 'react'
import { useParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { EstadoBien, Prestamo, PrestamoItem } from '../api/tipos'
import { ESTADOS } from '../api/tipos'
import { EstadoPrestamo } from '../componentes/EstadoPrestamo'
import {
  Alerta,
  Avatar,
  Boton,
  Codigo,
  CampoSelector,
  CampoTexto,
  Campos,
  Casilla,
  Encabezado,
  EstadoCarga,
  EtiquetaEstado,
  Tabla,
  Tarjeta,
} from '../componentes/ui'
import type { Columna } from '../componentes/ui'
import { useSesion } from '../sesion'
import { formatear, useCarga } from '../utilidades'

type Revision = { marcado: boolean; estado: EstadoBien; piezas: number; novedad: string }

const GRAVEDAD: Record<EstadoBien, number> = { bueno: 0, regular: 1, danado: 2 }

const COLUMNAS: Columna<PrestamoItem>[] = [
  {
    titulo: 'Código',
    celda: (i) => <Codigo valor={i.codigo} a />,
  },
  { titulo: 'Bien', celda: (i) => i.nombre },
  {
    titulo: 'Salió',
    celda: (i) => (
      <>
        <EtiquetaEstado estado={i.estado_entrega} nombre={i.estado_entrega_nombre} />
        {i.piezas_entregadas > 1 && <span className="tenue bloque">{i.piezas_entregadas} piezas</span>}
      </>
    ),
  },
  {
    titulo: 'Volvió',
    celda: (i) =>
      i.devuelto_en ? (
        <>
          <EtiquetaEstado estado={i.estado_devolucion} nombre={i.estado_devolucion_nombre} />
          <span className="tenue bloque">
            {formatear.fechaHora(i.devuelto_en)} · {i.recibido_por_nombre}
          </span>
          {i.piezas_entregadas > 1 && <span className="tenue bloque">{i.piezas_devueltas} piezas</span>}
        </>
      ) : (
        <span className="tenue">Pendiente</span>
      ),
  },
  { titulo: 'Novedad', celda: (i) => i.novedad || '—' },
]

export default function PrestamoDetalle() {
  const { id = '' } = useParams()
  const { datos: prestamo, cargando, error, recargar } = useCarga(() => api.get<Prestamo>(`/api/prestamos/${id}/`), [id])
  const [revision, setRevision] = useState<Record<string, Revision>>({})
  const { usuario } = useSesion()
  const [errores, setErrores] = useState<string[]>([])
  const [enviando, setEnviando] = useState(false)

  const pendientes = prestamo?.items.filter((i) => !i.devuelto_en) ?? []
  const revisionDe = (item: PrestamoItem): Revision =>
    revision[item.codigo] ?? { marcado: true, estado: item.estado_entrega, piezas: item.piezas_entregadas, novedad: '' }
  const cambiar = (item: PrestamoItem, cambio: Partial<Revision>) =>
    setRevision({ ...revision, [item.codigo]: { ...revisionDe(item), ...cambio } })

  async function devolver(evento: FormEvent) {
    evento.preventDefault()
    const items = pendientes
      .filter((i) => revisionDe(i).marcado)
      .map((i) => {
        const { estado, piezas, novedad } = revisionDe(i)
        return { codigo: i.codigo, estado, piezas, novedad: novedad.trim() }
      })
    if (!items.length) return setErrores(['Marque al menos un bien que esté llegando.'])
    setEnviando(true)
    setErrores([])
    try {
      await api.post<Prestamo>(`/api/prestamos/${id}/devolucion/`, { items })
      setRevision({})
      recargar()
    } catch (e) {
      setErrores(e instanceof ErrorApi ? Object.values(e.campos).flat() : [(e as Error).message])
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <Encabezado titulo={`Préstamo #${id}`} icono={ArrowLeftRight} volver={{ a: '/prestamos', texto: 'Préstamos' }} />
      <EstadoCarga cargando={cargando && !prestamo} error={error} />
      {prestamo && (
        <>
          <Tarjeta
            titulo={
              <span className="persona">
                <Avatar nombre={prestamo.solicitante_nombre} foto={prestamo.solicitante_foto} tamano={34} />
                {prestamo.solicitante_nombre}
              </span>
            }
            acciones={<EstadoPrestamo prestamo={prestamo} />}
          >
            <p className="tenue sin-margen">
              Prestado {formatear.fechaHora(prestamo.fecha_prestamo)} por {prestamo.entregado_por_nombre} · devolver
              antes de {formatear.fechaHora(prestamo.fecha_limite)}
            </p>
            {prestamo.observaciones && <p className="sin-margen">{prestamo.observaciones}</p>}
          </Tarjeta>

          {pendientes.length > 0 && usuario?.capacidades.includes('prestamos.editar') && (
            <Tarjeta titulo="Recibir devolución" icono={ClipboardCheck} alEnviar={devolver}>
              <p className="tenue sin-margen">
                Revise cada bien. Si llegan menos piezas o en peor estado que como salió, escriba qué pasó.
              </p>
              {pendientes.map((item) => {
                const r = revisionDe(item)
                const pideNovedad = r.piezas < item.piezas_entregadas || GRAVEDAD[r.estado] > GRAVEDAD[item.estado_entrega]
                return (
                  <fieldset key={item.codigo} className={`revision ${r.marcado ? '' : 'apagado'}`}>
                    <legend>
                      <Casilla
                        marcada={r.marcado}
                        alCambiar={(marcado) => cambiar(item, { marcado })}
                        etiqueta={
                          <>
                            <Codigo valor={item.codigo} /> {item.nombre}
                          </>
                        }
                      />
                    </legend>
                    {r.marcado && (
                      <Campos>
                        <CampoSelector
                          etiqueta="Estado al llegar"
                          ayuda={`Salió en estado ${item.estado_entrega_nombre.toLowerCase()}.`}
                          opciones={ESTADOS}
                          value={r.estado}
                          onChange={(e) => cambiar(item, { estado: e.target.value as EstadoBien })}
                        />
                        {item.piezas_entregadas > 1 && (
                          <CampoTexto
                            etiqueta="Piezas que llegan"
                            ayuda={`Salieron ${item.piezas_entregadas}.`}
                            type="number"
                            min={0}
                            max={item.piezas_entregadas}
                            value={r.piezas}
                            onChange={(e) => cambiar(item, { piezas: Number(e.target.value) })}
                          />
                        )}
                        {pideNovedad && (
                          <CampoTexto
                            etiqueta="Novedad (obligatoria)"
                            placeholder="Se perdió un balón, pantalla rayada…"
                            ancho
                            maxLength={255}
                            value={r.novedad}
                            onChange={(e) => cambiar(item, { novedad: e.target.value })}
                            required
                          />
                        )}
                      </Campos>
                    )}
                  </fieldset>
                )
              })}
              {errores.length > 0 && <Alerta tipo="error">{errores.join(' ')}</Alerta>}
              <Boton type="submit" variante="primario" icono={ClipboardCheck} cargando={enviando && 'Registrando…'}>
                Registrar devolución
              </Boton>
            </Tarjeta>
          )}

          <Tarjeta titulo="Bienes del préstamo" icono={PackageCheck} sinRelleno>
            <Tabla columnas={COLUMNAS} filas={prestamo.items} clave={(i) => i.codigo} vacio="Sin bienes." />
          </Tarjeta>
        </>
      )}
    </>
  )
}
