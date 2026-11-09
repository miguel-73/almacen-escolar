import { History, Monitor, Smartphone } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { Actividad as Registro, Pagina, UsuarioGestion } from '../api/tipos'
import {
  Avatar,
  CampoSelector,
  CampoTexto,
  Casilla,
  Chip,
  Encabezado,
  EstadoCarga,
  Paginacion,
  Tabla,
  Tarjeta,
} from '../componentes/ui'
import type { Columna } from '../componentes/ui'
import { useSesion } from '../sesion'
import { formatear, useCarga } from '../utilidades'

const COLUMNAS: Columna<Registro>[] = [
  { titulo: 'Fecha', celda: (r) => formatear.fechaHora(r.fecha) },
  {
    titulo: 'Persona',
    celda: (r) => (
      <span className="persona">
        <Avatar nombre={r.usuario_nombre} foto={r.usuario_foto} tamano={26} />
        {r.usuario_nombre}
      </span>
    ),
  },
  { titulo: 'Acción', celda: (r) => <strong>{r.descripcion}</strong> },
  {
    titulo: 'Resultado',
    celda: (r) =>
      r.exitosa ? (
        <Chip tono="bueno" punto>
          Hecho
        </Chip>
      ) : (
        <Chip tono="danado" punto>
          Rechazado ({r.codigo_respuesta})
        </Chip>
      ),
  },
  {
    titulo: 'Dispositivo',
    celda: (r) =>
      r.dispositivo ? (
        <span className="actividad-dispositivo">
          {/iPhone|Android|iPad/.test(r.dispositivo) ? <Smartphone size={14} aria-hidden /> : <Monitor size={14} aria-hidden />}
          {r.dispositivo}
        </span>
      ) : (
        <span className="tenue">—</span>
      ),
  },
  { titulo: 'Desde (IP)', celda: (r) => <span className="codigo tenue">{r.ip ?? '—'}</span> },
]

/** Registro de actividad: lo consultan rectoría y control interno. */
export default function Actividad() {
  const { usuario } = useSesion()
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const pagina = Number(filtros.page ?? 1)
  const registros = useCarga(() => api.get<Pagina<Registro>>('/api/usuarios/actividad/', filtros), [parametros.toString()])
  const acciones = useCarga(() => api.get<string[]>('/api/usuarios/actividad/acciones/'), [])
  const personas = useCarga(
    () =>
      usuario?.capacidades.includes('usuarios.editar')
        ? api.get<Pagina<UsuarioGestion>>('/api/usuarios/', { page: 1 }).then((p) => p.results)
        : Promise.resolve([]),
    [],
  )

  function cambiar(clave: string, valor: string) {
    const nuevos = new URLSearchParams(parametros)
    if (valor) nuevos.set(clave, valor)
    else nuevos.delete(clave)
    if (clave !== 'page') nuevos.delete('page')
    setParametros(nuevos, { replace: true })
  }

  return (
    <>
      <Encabezado titulo="Actividad" icono={History} subtitulo="Quién hizo qué y cuándo. No se puede editar ni borrar." />
      <Tarjeta className="filtros">
        {Boolean(personas.datos?.length) && (
          <CampoSelector
            etiqueta="Persona"
            vacia="Todas"
            opciones={(personas.datos ?? []).map((p) => ({ valor: p.id, nombre: p.nombre }))}
            value={filtros.usuario ?? ''}
            onChange={(e) => cambiar('usuario', e.target.value)}
          />
        )}
        <CampoSelector
          etiqueta="Acción"
          vacia="Todas"
          opciones={(acciones.datos ?? []).map((a) => ({ valor: a, nombre: a }))}
          value={filtros.accion ?? ''}
          onChange={(e) => cambiar('accion', e.target.value)}
        />
        <CampoTexto etiqueta="Desde" type="date" value={filtros.desde ?? ''} onChange={(e) => cambiar('desde', e.target.value)} />
        <CampoTexto etiqueta="Hasta" type="date" value={filtros.hasta ?? ''} onChange={(e) => cambiar('hasta', e.target.value)} />
        <div className="campo campo-casilla">
          <Casilla
            etiqueta="Solo rechazadas"
            marcada={filtros.solo_rechazadas === 'true'}
            alCambiar={(marcada) => cambiar('solo_rechazadas', marcada ? 'true' : '')}
          />
        </div>
      </Tarjeta>
      <EstadoCarga cargando={registros.cargando && !registros.datos} error={registros.error} />
      {registros.datos && (
        <Tarjeta sinRelleno titulo={formatear.cantidad(registros.datos.count, 'registro', 'registros')} icono={History}>
          <Tabla columnas={COLUMNAS} filas={registros.datos.results} clave={(r) => r.id} alerta={(r) => !r.exitosa} vacio="No hay actividad con esos filtros." />
          <Paginacion
            pagina={pagina}
            tamano={10}
            total={registros.datos.count}
            hayAnterior={Boolean(registros.datos.previous)}
            haySiguiente={Boolean(registros.datos.next)}
            alCambiar={(p) => cambiar('page', String(p))}
          />
        </Tarjeta>
      )}
    </>
  )
}
