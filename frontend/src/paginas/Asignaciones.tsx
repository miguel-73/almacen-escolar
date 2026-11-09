import { useState } from 'react'
import { BadgeCheck, FileText, PackageCheck, PenLine, Plus, UserCheck, Users } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Asignacion, Pagina, ResumenAsignaciones } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { DialogoPazYSalvo, DialogoRecibir } from '../componentes/DialogosAsignaciones'
import { DialogoFirmas } from '../componentes/Firmas'
import {
  Alerta,
  Avatar,
  Boton,
  BotonEnlace,
  Chip,
  Encabezado,
  EstadoCarga,
  Indicador,
  Indicadores,
  Paginacion,
  Pestanas,
  Tarjeta,
  Vacio,
} from '../componentes/ui'
import { abrirPdf } from '../descargas'
import { Si } from '../permisos'
import { useSesion } from '../sesion'
import { formatear, relativo, useCarga } from '../utilidades'

type Estado = 'vigentes' | 'cerradas' | ''

function TarjetaAsignacion({
  a,
  indice,
  opera,
  alRecibir,
  alActa,
  alFirmar,
}: {
  a: Asignacion
  indice: number
  opera: boolean
  alRecibir: () => void
  alActa: () => void
  alFirmar: () => void
}) {
  const devueltos = a.total_bienes - a.pendientes
  return (
    <article className={`asignacion-tarjeta ${a.pendientes ? 'vigente' : 'cerrada'}`} style={{ animationDelay: `${Math.min(indice, 12) * 40}ms` }}>
      <header>
        <Avatar nombre={a.persona_nombre} foto={a.persona_foto} tamano={42} />
        <span className="asignacion-persona">
          <strong>{a.persona_nombre}</strong>
          <span className="tenue">
            {a.numero} · desde {formatear.fecha(a.fecha)} ({relativo(`${a.fecha}T12:00`)})
          </span>
        </span>
        {a.pendientes ? (
          <Chip tono="info" punto>
            Vigente
          </Chip>
        ) : (
          <Chip tono="bueno" punto>
            Devuelta
          </Chip>
        )}
      </header>
      {a.observaciones && <p className="asignacion-nota">{a.observaciones}</p>}
      <div className="asignacion-bienes">
        {a.items.slice(0, 8).map((i) => (
          <span key={i.codigo} className={i.devuelto_en ? 'devuelto' : ''} title={`${i.nombre}${i.novedad ? ` · ${i.novedad}` : ''}`}>
            {i.codigo}
          </span>
        ))}
        {a.items.length > 8 && <span className="mas">+{a.items.length - 8}</span>}
      </div>
      <div className="asignacion-avance">
        <span>
          <strong>{a.pendientes}</strong> a cargo · {devueltos} {devueltos === 1 ? 'devuelto' : 'devueltos'}
        </span>
        <span className="asignacion-barra" aria-hidden>
          <span style={{ transform: `scaleX(${a.total_bienes ? devueltos / a.total_bienes : 0})` }} />
        </span>
      </div>
      <footer>
        <Boton icono={FileText} onClick={alActa}>
          Acta
        </Boton>
        <Boton icono={PenLine} onClick={alFirmar}>
          Firmas
        </Boton>
        {opera && a.pendientes > 0 && (
          <Boton variante="primario" icono={PackageCheck} onClick={alRecibir}>
            Recibir
          </Boton>
        )}
      </footer>
    </article>
  )
}

/** Bienes a cargo de cada persona, con su acta de entrega, la devolución y el paz y salvo. */
export default function Asignaciones() {
  const { usuario } = useSesion()
  const opera = usuario?.capacidades.includes('asignaciones.editar') ?? false
  const [parametros, setParametros] = useSearchParams()
  const crudo = parametros.get('estado')
  const estado = (crudo === 'todas' ? '' : (crudo ?? 'vigentes')) as Estado
  const pagina = Number(parametros.get('page') ?? 1)
  const [recibiendo, setRecibiendo] = useState<Asignacion | null>(null)
  const [pazYSalvo, setPazYSalvo] = useState(false)
  const [firmando, setFirmando] = useState<number | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const resumen = useCarga(() => api.get<ResumenAsignaciones>('/api/asignaciones/resumen/'), [])
  const lista = useCarga(() => api.get<Pagina<Asignacion>>('/api/asignaciones/', { estado, page: pagina }), [estado, pagina])

  async function acta(a: Asignacion) {
    setAviso(null)
    await abrirPdf(api.descargar(`/api/asignaciones/${a.id}/acta/`), `${a.numero}.pdf`).catch((e: Error) => setAviso(e.message))
  }

  return (
    <>
      <Encabezado
        titulo="Asignaciones"
        icono={UserCheck}
        subtitulo={opera ? 'Qué tiene a cargo cada persona, con su acta firmada.' : 'Lo que usted tiene a cargo y su paz y salvo.'}
      >
        <Boton icono={BadgeCheck} onClick={() => setPazYSalvo(true)}>
          Paz y salvo
        </Boton>
        <Si puede="asignaciones.editar">
          <BotonEnlace a="/asignaciones/nueva" variante="primario" icono={Plus}>
            Nueva asignación
          </BotonEnlace>
        </Si>
      </Encabezado>
      {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
      {resumen.datos && opera && (
        <Indicadores>
          <Indicador icono={UserCheck} valor={<CifraAnimada valor={resumen.datos.bienes_a_cargo} />} nombre="Bienes a cargo" />
          <Indicador icono={Users} tono="info" valor={<CifraAnimada valor={resumen.datos.personas} />} nombre="Personas con bienes" />
          <Indicador icono={FileText} tono="aviso" valor={<CifraAnimada valor={resumen.datos.actas_vigentes} />} nombre="Actas vigentes" />
        </Indicadores>
      )}
      <Pestanas
        opciones={[
          { valor: 'vigentes' as Estado, nombre: 'Vigentes', cuenta: resumen.datos?.actas_vigentes },
          { valor: 'cerradas' as Estado, nombre: 'Devueltas' },
          { valor: '' as Estado, nombre: 'Todas' },
        ]}
        valor={estado}
        alCambiar={(e) => setParametros(e === 'vigentes' ? {} : { estado: e || 'todas' })}
      />
      <EstadoCarga cargando={lista.cargando && !lista.datos} error={lista.error} />
      {lista.datos &&
        (lista.datos.results.length ? (
          <>
            <div className="asignaciones-tarjetas" key={`${estado}-${pagina}`}>
              {lista.datos.results.map((a, i) => (
                <TarjetaAsignacion key={a.id} a={a} indice={i} opera={opera} alActa={() => acta(a)} alRecibir={() => setRecibiendo(a)} alFirmar={() => setFirmando(a.id)} />
              ))}
            </div>
            <Paginacion
              pagina={pagina}
              total={lista.datos.count}
              hayAnterior={Boolean(lista.datos.previous)}
              haySiguiente={Boolean(lista.datos.next)}
              alCambiar={(p) => setParametros({ ...(estado !== 'vigentes' && { estado: estado || 'todas' }), page: String(p) })}
            />
          </>
        ) : (
          <Tarjeta>
            <Vacio icono={UserCheck}>{opera ? 'No hay actas en esta lista.' : 'No tiene bienes a su cargo.'}</Vacio>
          </Tarjeta>
        ))}
      {recibiendo && (
        <DialogoRecibir
          asignacion={recibiendo}
          alCerrar={() => setRecibiendo(null)}
          alGuardar={() => {
            setAviso(`Recibido de ${recibiendo.persona_nombre}.`)
            setRecibiendo(null)
            lista.recargar()
            resumen.recargar()
          }}
        />
      )}
      {pazYSalvo && <DialogoPazYSalvo alCerrar={() => setPazYSalvo(false)} />}
      {firmando !== null && <DialogoFirmas tipo="asignacion" id={firmando} alCerrar={() => setFirmando(null)} />}
    </>
  )
}
