import { useState } from 'react'
import { AlarmClock, Ban, CalendarClock, CalendarPlus, CircleCheck, Play, Repeat, Search, ShieldCheck, Wallet, Wrench } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Mantenimiento, Pagina, ResumenMantenimientos } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { DialogoCancelar, DiaAgenda, DialogoProgramar, DialogoTerminar } from '../componentes/DialogosMantenimiento'
import { Alerta, Boton, Chip, Encabezado, EstadoCarga, Indicador, Indicadores, Paginacion, Pestanas, Tarjeta, Vacio } from '../componentes/ui'
import { Si } from '../permisos'
import { useSesion } from '../sesion'
import { formatear, relativo, useCarga } from '../utilidades'

type Vista = 'programado' | 'atrasados' | 'en_curso' | 'terminado' | 'cancelado'

const TONO_FINAL = { bueno: 'bueno', regular: 'regular', danado: 'danado' } as const

function TarjetaMantenimiento({
  m,
  indice,
  opera,
  puedeCancelar,
  alIniciar,
  alTerminar,
  alCancelar,
}: {
  m: Mantenimiento
  indice: number
  opera: boolean
  puedeCancelar: boolean
  alIniciar: () => void
  alTerminar: () => void
  alCancelar: () => void
}) {
  const Icono = m.tipo === 'preventivo' ? ShieldCheck : Wrench
  const clase = m.atrasado ? 'atrasado' : m.estado
  return (
    <article className={`mant-tarjeta mant-${clase}`} style={{ animationDelay: `${Math.min(indice, 12) * 40}ms` }}>
      <DiaAgenda fecha={m.fecha_programada} />
      <div className="mant-cuerpo">
        <header>
          <span className={`mant-icono tipo-${m.tipo}`}>
            <Icono size={15} aria-hidden />
          </span>
          <Link to={`/bienes/${m.codigo}`} className="mant-bien">
            <strong>{m.bien_nombre}</strong>
            <span className="tenue">
              {m.codigo} · {m.ubicacion}
            </span>
          </Link>
          {m.atrasado ? (
            <Chip tono="danado" punto>
              Atrasado
            </Chip>
          ) : m.estado === 'en_curso' ? (
            <Chip tono="info" punto>
              En curso
            </Chip>
          ) : m.estado === 'terminado' && m.estado_final ? (
            <Chip tono={TONO_FINAL[m.estado_final]} punto>
              Quedó {m.estado_final_nombre.toLowerCase()}
            </Chip>
          ) : (
            <Chip tono="neutro">{m.estado_nombre}</Chip>
          )}
        </header>
        <p className="mant-trabajo">{m.descripcion}</p>
        {m.resultado && <p className="mant-resultado">{m.resultado}</p>}
        <div className="mant-datos tenue">
          <span>{m.tipo_nombre}</span>
          {m.tecnico && <span>{m.tecnico}</span>}
          {m.cada_meses && (
            <span>
              <Repeat size={12} aria-hidden /> cada {m.cada_meses} {m.cada_meses === 1 ? 'mes' : 'meses'}
            </span>
          )}
          {m.estado === 'programado' && <span>{relativo(`${m.fecha_programada}T12:00`)}</span>}
          {m.iniciado_en && m.estado === 'en_curso' && <span>entró {relativo(m.iniciado_en)}</span>}
          {m.estado === 'terminado' && Number(m.costo) > 0 && <strong className="mant-costo">{formatear.pesos(m.costo)}</strong>}
        </div>
        {opera && (m.estado === 'programado' || m.estado === 'en_curso') && (
          <footer>
            {m.estado === 'programado' ? (
              <>
                <Boton variante="primario" tamano="pequeno" icono={Play} onClick={alIniciar}>
                  Recibir el equipo
                </Boton>
                {puedeCancelar && (
                  <Boton variante="enlace" tamano="pequeno" icono={Ban} onClick={alCancelar}>
                    Cancelar
                  </Boton>
                )}
              </>
            ) : (
              <Boton variante="primario" tamano="pequeno" icono={CircleCheck} onClick={alTerminar}>
                Terminar
              </Boton>
            )}
          </footer>
        )}
      </div>
    </article>
  )
}

/** Agenda de mantenimientos: lo atrasado, lo que viene, lo que está en el taller y lo hecho. */
export default function Mantenimientos() {
  const { usuario } = useSesion()
  const opera = usuario?.capacidades.includes('mantenimientos.editar') ?? false
  const [parametros, setParametros] = useSearchParams()
  const vista = (parametros.get('estado') ?? 'programado') as Vista
  const pagina = Number(parametros.get('page') ?? 1)
  const q = parametros.get('q') ?? ''
  const [borrador, setBorrador] = useState(q)
  const [programando, setProgramando] = useState(false)
  const [terminando, setTerminando] = useState<Mantenimiento | null>(null)
  const [cancelando, setCancelando] = useState<Mantenimiento | null>(null)
  const [aviso, setAviso] = useState<{ tipo: 'exito' | 'error'; texto: string } | null>(null)
  const resumen = useCarga(() => api.get<ResumenMantenimientos>('/api/mantenimientos/resumen/'), [])
  const lista = useCarga(() => api.get<Pagina<Mantenimiento>>('/api/mantenimientos/', { estado: vista, page: pagina, q }), [vista, pagina, q])

  const ir = (cambio: { estado?: Vista; page?: number; q?: string }) => {
    const siguiente = { estado: vista, q, ...cambio }
    setParametros({
      ...(siguiente.estado !== 'programado' && { estado: siguiente.estado }),
      ...(siguiente.q && { q: siguiente.q }),
      ...(cambio.page && cambio.page > 1 && { page: String(cambio.page) }),
    })
  }
  const recargar = (texto: string) => {
    setAviso({ tipo: 'exito', texto })
    lista.recargar()
    resumen.recargar()
  }
  async function iniciar(m: Mantenimiento) {
    setAviso(null)
    try {
      await api.post(`/api/mantenimientos/${m.id}/iniciar/`, {})
      recargar(`${m.codigo} entró a mantenimiento. No se presta hasta que salga.`)
    } catch (e) {
      setAviso({ tipo: 'error', texto: (e as Error).message })
    }
  }

  const r = resumen.datos
  return (
    <>
      <Encabezado titulo="Mantenimientos" icono={Wrench} subtitulo="Agenda de preventivos, reparaciones y la hoja de vida de cada equipo.">
        <Si puede="mantenimientos.editar">
          <Boton variante="primario" icono={CalendarPlus} onClick={() => setProgramando(true)}>
            Programar
          </Boton>
        </Si>
      </Encabezado>
      {aviso && <Alerta tipo={aviso.tipo}>{aviso.texto}</Alerta>}
      {r && (
        <Indicadores>
          <Indicador icono={AlarmClock} tono="peligro" valor={<CifraAnimada valor={r.atrasados} />} nombre="Atrasados" />
          <Indicador icono={CalendarClock} valor={<CifraAnimada valor={r.programados} />} nombre="Programados" />
          <Indicador icono={Wrench} tono="info" valor={<CifraAnimada valor={r.en_curso} />} nombre="En el taller" />
          <Indicador
            icono={Wallet}
            tono="aviso"
            valor={<CifraAnimada valor={Number(r.costo_anio)} pesos />}
            nombre="Gastado este año"
            detalle={formatear.cantidad(r.terminados_anio, 'trabajo', 'trabajos')}
          />
        </Indicadores>
      )}
      <div className="mant-barra">
        <Pestanas
          opciones={[
            { valor: 'programado' as Vista, nombre: 'Por hacer', cuenta: r?.programados },
            { valor: 'atrasados' as Vista, nombre: 'Atrasados', cuenta: r?.atrasados },
            { valor: 'en_curso' as Vista, nombre: 'En el taller', cuenta: r?.en_curso },
            { valor: 'terminado' as Vista, nombre: 'Terminados' },
            { valor: 'cancelado' as Vista, nombre: 'Cancelados' },
          ]}
          valor={vista}
          alCambiar={(estado) => ir({ estado })}
        />
        <form
          className="mant-buscar"
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            ir({ q: borrador.trim() })
          }}
        >
          <Search size={16} aria-hidden />
          <input type="search" placeholder="Código, equipo, técnico…" value={borrador} onChange={(e) => setBorrador(e.target.value)} aria-label="Buscar" />
          <Boton type="submit" tamano="pequeno">
            Buscar
          </Boton>
        </form>
      </div>
      <EstadoCarga cargando={lista.cargando && !lista.datos} error={lista.error} />
      {lista.datos &&
        (lista.datos.results.length ? (
          <>
            <div className="mant-lista" key={`${vista}-${pagina}-${q}`}>
              {lista.datos.results.map((m, i) => (
                <TarjetaMantenimiento
                  key={m.id}
                  m={m}
                  indice={i}
                  opera={opera}
                  puedeCancelar={usuario?.capacidades.includes('mantenimientos.eliminar') ?? false}
                  alIniciar={() => iniciar(m)}
                  alTerminar={() => setTerminando(m)}
                  alCancelar={() => setCancelando(m)}
                />
              ))}
            </div>
            <Paginacion
              pagina={pagina}
              total={lista.datos.count}
              hayAnterior={Boolean(lista.datos.previous)}
              haySiguiente={Boolean(lista.datos.next)}
              alCambiar={(page) => ir({ page })}
            />
          </>
        ) : (
          <Tarjeta>
            <Vacio icono={vista === 'atrasados' ? CircleCheck : Wrench}>
              {q ? 'Nada coincide con la búsqueda.' : vista === 'atrasados' ? 'Nada atrasado. Todo al día.' : 'No hay mantenimientos en esta lista.'}
            </Vacio>
          </Tarjeta>
        ))}
      {programando && (
        <DialogoProgramar
          alCerrar={() => setProgramando(false)}
          alGuardar={(m) => {
            setProgramando(false)
            recargar(`Programado para ${formatear.fecha(m.fecha_programada)}: ${m.codigo}.`)
          }}
        />
      )}
      {terminando && (
        <DialogoTerminar
          mantenimiento={terminando}
          alCerrar={() => setTerminando(null)}
          alGuardar={() => {
            setTerminando(null)
            recargar(`${terminando.codigo} salió de mantenimiento.`)
          }}
        />
      )}
      {cancelando && (
        <DialogoCancelar
          mantenimiento={cancelando}
          alCerrar={() => setCancelando(null)}
          alGuardar={() => {
            setCancelando(null)
            recargar('Mantenimiento cancelado.')
          }}
        />
      )}
    </>
  )
}
