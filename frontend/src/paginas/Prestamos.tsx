import { useState } from 'react'
import { ArrowLeftRight, CircleAlert, Clock, Hourglass, Package, Plus } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Pagina, Prestamo, ResumenPrestamos } from '../api/tipos'
import { CifraAnimada } from '../componentes/Cifra'
import { Avatar, BotonEnlace, Encabezado, EstadoCarga, Indicador, Indicadores, Paginacion, Pestanas, Tarjeta, Vacio } from '../componentes/ui'
import { Si } from '../permisos'
import { formatear, relativo, useCarga } from '../utilidades'

type Filtro = 'abiertos' | 'vencidos' | 'cerrados' | ''

const PESTANAS: { valor: Filtro; nombre: string }[] = [
  { valor: '', nombre: 'Todos' },
  { valor: 'abiertos', nombre: 'Abiertos' },
  { valor: 'vencidos', nombre: 'Vencidos' },
  { valor: 'cerrados', nombre: 'Devueltos' },
]

/** Qué tan avanzado va el plazo del préstamo, de 0 a 1 (1 = se cumplió). */
function avance(prestamo: Prestamo, ahora: Date): number {
  const inicio = new Date(prestamo.fecha_prestamo).getTime()
  const fin = new Date(prestamo.fecha_limite).getTime()
  return Math.min(1, Math.max(0, (ahora.getTime() - inicio) / Math.max(1, fin - inicio)))
}

function TarjetaPrestamo({ prestamo, ahora, indice }: { prestamo: Prestamo; ahora: Date; indice: number }) {
  const devuelto = prestamo.pendientes === 0
  const estado = devuelto ? 'devuelto' : prestamo.vencido ? 'vencido' : avance(prestamo, ahora) > 0.75 ? 'urgente' : 'al-dia'
  const ultimaDevolucion = prestamo.items.map((i) => i.devuelto_en).filter(Boolean).sort().at(-1)
  const progreso = devuelto ? 1 : avance(prestamo, ahora)

  return (
    <Link
      to={`/prestamos/${prestamo.id}`}
      className={`prestamo-tarjeta prestamo-${estado}`}
      style={{ animationDelay: `${Math.min(indice, 12) * 35}ms` }}
    >
      <span className="prestamo-cabeza">
        <Avatar nombre={prestamo.solicitante_nombre} foto={prestamo.solicitante_foto} tamano={40} />
        <span className="prestamo-persona">
          <strong>{prestamo.solicitante_nombre}</strong>
          <span className="tenue">
            Préstamo #{prestamo.id} · {formatear.fecha(prestamo.fecha_prestamo)}
          </span>
        </span>
        {estado === 'vencido' && <CircleAlert size={20} aria-hidden className="prestamo-alerta" />}
      </span>

      <span className="prestamo-bienes">
        {prestamo.items.slice(0, 4).map((i) => (
          <span key={i.codigo} className={`prestamo-bien ${i.devuelto_en ? 'devuelto' : ''}`} title={i.nombre}>
            <Package size={12} aria-hidden />
            {i.codigo}
          </span>
        ))}
        {prestamo.items.length > 4 && <span className="prestamo-bien mas">+{prestamo.items.length - 4}</span>}
      </span>

      <span className="prestamo-plazo">
        <span className="prestamo-plazo-texto">
          {devuelto ? (
            <>
              <Clock size={14} aria-hidden /> Devuelto {ultimaDevolucion ? relativo(ultimaDevolucion, ahora) : ''}
            </>
          ) : prestamo.vencido ? (
            <>
              <CircleAlert size={14} aria-hidden /> Venció {relativo(prestamo.fecha_limite, ahora)}
            </>
          ) : (
            <>
              <Hourglass size={14} aria-hidden /> Vence {relativo(prestamo.fecha_limite, ahora)}
            </>
          )}
        </span>
        <span className="tenue">
          {devuelto ? `${prestamo.items.length} de ${prestamo.items.length}` : `${prestamo.pendientes} de ${prestamo.items.length} sin devolver`}
        </span>
      </span>
      <span className="prestamo-barra" aria-hidden>
        <span style={{ transform: `scaleX(${progreso})` }} />
      </span>
    </Link>
  )
}

/** Quién tiene qué y hasta cuándo, con el tiempo que le queda a cada préstamo. */
export default function Prestamos() {
  const [parametros, setParametros] = useSearchParams()
  const [ahora] = useState(() => new Date())
  const estado = (parametros.get('estado') ?? '') as Filtro
  const pagina = Number(parametros.get('page') ?? 1)
  const { datos, cargando, error } = useCarga(
    () => api.get<Pagina<Prestamo>>('/api/prestamos/', { estado, page: pagina }),
    [estado, pagina],
  )
  const resumen = useCarga(() => api.get<ResumenPrestamos>('/api/prestamos/resumen/'), [])

  return (
    <>
      <Encabezado titulo="Préstamos" icono={ArrowLeftRight} subtitulo="Quién tiene qué y hasta cuándo.">
        <Si puede="prestamos.editar">
          <BotonEnlace a="/prestamos/nuevo" variante="primario" icono={Plus}>
            Nuevo préstamo
          </BotonEnlace>
        </Si>
      </Encabezado>
      {resumen.datos && (
        <Indicadores>
          <Indicador icono={ArrowLeftRight} tono="aviso" valor={<CifraAnimada valor={resumen.datos.abiertos} />} nombre="Préstamos abiertos" />
          <Indicador icono={Package} tono="info" valor={<CifraAnimada valor={resumen.datos.bienes_prestados} />} nombre="Bienes por fuera" />
          <Indicador
            icono={CircleAlert}
            tono={resumen.datos.vencidos ? 'peligro' : 'primario'}
            valor={<CifraAnimada valor={resumen.datos.vencidos} />}
            nombre="Vencidos"
            detalle={resumen.datos.vencidos ? 'Hay que llamar a recogerlos' : 'Todo dentro del plazo'}
          />
        </Indicadores>
      )}
      <Pestanas
        opciones={PESTANAS.map((p) => ({
          ...p,
          cuenta: p.valor === 'abiertos' ? resumen.datos?.abiertos : p.valor === 'vencidos' ? resumen.datos?.vencidos : undefined,
        }))}
        valor={estado}
        alCambiar={(valor) => setParametros(valor ? { estado: valor } : {})}
      />
      <EstadoCarga cargando={cargando && !datos} error={error} />
      {datos && (
        <Tarjeta sinRelleno titulo={formatear.cantidad(datos.count, 'préstamo', 'préstamos')} icono={ArrowLeftRight}>
          {datos.results.length ? (
            <div className="prestamos-tarjetas" key={`${estado}-${pagina}`}>
              {datos.results.map((p, i) => (
                <TarjetaPrestamo key={p.id} prestamo={p} ahora={ahora} indice={i} />
              ))}
            </div>
          ) : (
            <Vacio icono={ArrowLeftRight}>No hay préstamos en esta lista.</Vacio>
          )}
          <Paginacion
            pagina={pagina}
            total={datos.count}
            hayAnterior={Boolean(datos.previous)}
            haySiguiente={Boolean(datos.next)}
            alCambiar={(p) => setParametros({ ...(estado && { estado }), page: String(p) })}
          />
        </Tarjeta>
      )}
    </>
  )
}
