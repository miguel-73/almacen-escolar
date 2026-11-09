import { useState } from 'react'
import type { FormEvent } from 'react'
import { Eye, Lock, Pencil, Plus, ShieldCheck, Trash2, Users } from 'lucide-react'
import { api, ErrorApi } from '../api/cliente'
import type { Capacidad, CatalogoRoles, ModuloPermisos, RolConPermisos } from '../api/tipos'
import { useCarga } from '../utilidades'
import { Alerta, Boton, CampoTexto, Chip, EstadoCarga, Tarjeta } from './ui'

const ACCIONES = [
  { accion: 'ver', nombre: 'Consultar', icono: Eye },
  { accion: 'editar', nombre: 'Crear y editar', icono: Pencil },
  { accion: 'eliminar', nombre: 'Eliminar o anular', icono: Trash2 },
] as const

type Borrador = { id: number | null; nombre: string; descripcion: string; capacidades: Set<Capacidad>; base: boolean; usuarios: number }

const nuevo = (): Borrador => ({ id: null, nombre: '', descripcion: '', capacidades: new Set(), base: false, usuarios: 0 })
const desde = (r: RolConPermisos): Borrador => ({ ...r, capacidades: new Set(r.capacidades) })

/** Marca o desmarca un permiso respetando que editar o eliminar incluye consultar. */
function alternar(actual: Set<Capacidad>, modulo: ModuloPermisos, capacidad: Capacidad): Set<Capacidad> {
  const siguiente = new Set(actual)
  const consulta = modulo.permisos.find((p) => p.accion === 'ver')?.capacidad
  if (siguiente.has(capacidad)) {
    siguiente.delete(capacidad)
    // Sin consultar no se puede editar ni eliminar en ese módulo.
    if (capacidad === consulta) modulo.permisos.forEach((p) => siguiente.delete(p.capacidad))
  } else {
    siguiente.add(capacidad)
    if (consulta) siguiente.add(consulta)
  }
  return siguiente
}

/** Roles del colegio: qué puede consultar, crear, editar o eliminar cada uno, módulo por módulo. */
export function EditorRoles() {
  const catalogo = useCarga(() => api.get<CatalogoRoles>('/api/usuarios/roles/'), [])
  const [borrador, setBorrador] = useState<Borrador | null>(null)
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [aviso, setAviso] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)
  const modulos = catalogo.datos?.modulos ?? []
  const roles = catalogo.datos?.roles ?? []
  const elegido = borrador ?? (roles[0] ? desde(roles[0]) : null)

  function aplicar(preset: 'consultar' | 'sin-eliminar' | 'todo' | 'nada') {
    if (!elegido) return
    const permitido = (accion: string) =>
      preset === 'todo' || (preset === 'sin-eliminar' && accion !== 'eliminar') || (preset === 'consultar' && accion === 'ver')
    const capacidades = new Set<Capacidad>(
      preset === 'nada' ? [] : modulos.flatMap((m) => m.permisos.filter((p) => permitido(p.accion)).map((p) => p.capacidad)),
    )
    setBorrador({ ...elegido, capacidades })
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    if (!elegido) return
    setGuardando(true)
    setErrores({})
    setAviso(null)
    const cuerpo = { nombre: elegido.nombre, descripcion: elegido.descripcion, capacidades: [...elegido.capacidades] }
    try {
      const rol = elegido.id
        ? await api.patch<RolConPermisos>(`/api/usuarios/roles/${elegido.id}/`, cuerpo)
        : await api.post<RolConPermisos>('/api/usuarios/roles/', cuerpo)
      setBorrador(desde(rol))
      setAviso(`Se guardaron los permisos de ${rol.nombre}. Aplican desde la próxima vez que cada persona abra una pantalla.`)
      catalogo.recargar()
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  async function borrar() {
    if (!elegido?.id || !window.confirm(`¿Borrar el rol ${elegido.nombre}?`)) return
    try {
      await api.eliminar(`/api/usuarios/roles/${elegido.id}/`)
      setBorrador(null)
      setAviso(`Se borró el rol ${elegido.nombre}.`)
      catalogo.recargar()
    } catch (e) {
      setErrores({ detail: [(e as Error).message] })
    }
  }

  return (
    <div className="roles">
      <Tarjeta titulo="Roles" icono={ShieldCheck} className="roles-lista">
        <EstadoCarga cargando={catalogo.cargando && !catalogo.datos} error={catalogo.error} />
        <ul>
          {roles.map((r) => (
            <li key={r.id}>
              <button
                type="button"
                className={elegido?.id === r.id ? 'activo' : undefined}
                onClick={() => {
                  setBorrador(desde(r))
                  setErrores({})
                  setAviso(null)
                }}
              >
                <span>
                  <strong>{r.nombre}</strong>
                  <small className="tenue">
                    <Users size={12} aria-hidden /> {r.usuarios} · {r.capacidades.length} permisos
                  </small>
                </span>
                {r.base && <Lock size={14} aria-label="Rol base" className="tenue" />}
              </button>
            </li>
          ))}
        </ul>
        <Boton
          icono={Plus}
          onClick={() => {
            setBorrador(nuevo())
            setErrores({})
            setAviso(null)
          }}
        >
          Nuevo rol
        </Boton>
        <p className="tenue roles-nota">Los administradores del sistema pueden todo. Los roles base no se borran, pero sus permisos sí se cambian.</p>
      </Tarjeta>

      {elegido && (
        <Tarjeta titulo={elegido.id ? `Permisos de ${elegido.nombre}` : 'Nuevo rol'} icono={elegido.id ? Pencil : Plus} alEnviar={guardar} className="roles-editor">
          <div className="roles-datos">
            <CampoTexto
              etiqueta="Nombre"
              required
              maxLength={80}
              placeholder="Coordinación académica"
              value={elegido.nombre}
              error={errores.nombre?.join(' ')}
              onChange={(e) => setBorrador({ ...elegido, nombre: e.target.value })}
            />
            <CampoTexto
              etiqueta="Para qué sirve"
              maxLength={200}
              placeholder="Consulta todo, no modifica nada"
              value={elegido.descripcion}
              onChange={(e) => setBorrador({ ...elegido, descripcion: e.target.value })}
            />
          </div>
          <div className="roles-atajos">
            <span className="tenue">Atajos:</span>
            <button type="button" onClick={() => aplicar('consultar')}>
              Solo consultar
            </button>
            <button type="button" onClick={() => aplicar('sin-eliminar')}>
              Consultar y editar, sin eliminar
            </button>
            <button type="button" onClick={() => aplicar('todo')}>
              Todo
            </button>
            <button type="button" onClick={() => aplicar('nada')}>
              Nada
            </button>
          </div>
          <div className="tabla-contenedor">
            <table className="roles-matriz">
              <thead>
                <tr>
                  <th>Módulo</th>
                  {ACCIONES.map(({ accion, nombre, icono: Icono }) => (
                    <th key={accion} className="centro">
                      <Icono size={14} aria-hidden /> {nombre}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {modulos.map((m) => {
                  const extras = m.permisos.filter((p) => p.accion === 'extra')
                  return (
                    <tr key={m.clave}>
                      <th scope="row">
                        {m.nombre}
                        {extras.map((p) => (
                          <label key={p.capacidad} className="roles-extra">
                            <input
                              type="checkbox"
                              checked={elegido.capacidades.has(p.capacidad)}
                              onChange={() => setBorrador({ ...elegido, capacidades: alternar(elegido.capacidades, m, p.capacidad) })}
                            />
                            {p.descripcion}
                          </label>
                        ))}
                      </th>
                      {ACCIONES.map(({ accion }) => {
                        const permiso = m.permisos.find((p) => p.accion === accion)
                        if (!permiso)
                          return (
                            <td key={accion} className="centro tenue">
                              —
                            </td>
                          )
                        const marcado = elegido.capacidades.has(permiso.capacidad)
                        return (
                          <td key={accion} className="centro">
                            <button
                              type="button"
                              role="switch"
                              aria-checked={marcado}
                              aria-label={`${m.nombre}: ${permiso.descripcion}`}
                              title={permiso.descripcion}
                              className={`roles-celda accion-${accion} ${marcado ? 'marcado' : ''}`}
                              onClick={() => setBorrador({ ...elegido, capacidades: alternar(elegido.capacidades, m, permiso.capacidad) })}
                            >
                              <span aria-hidden />
                            </button>
                            <small className="roles-detalle">{permiso.descripcion}</small>
                          </td>
                        )
                      })}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
          {(errores.detail || errores.capacidades) && <Alerta tipo="error">{[...(errores.detail ?? []), ...(errores.capacidades ?? [])].join(' ')}</Alerta>}
          <div className="acciones">
            <Boton type="submit" variante="primario" cargando={guardando && 'Guardando…'}>
              {elegido.id ? 'Guardar permisos' : 'Crear rol'}
            </Boton>
            {elegido.id && !elegido.base && (
              <Boton variante="enlace" icono={Trash2} onClick={borrar} disabled={elegido.usuarios > 0} title={elegido.usuarios ? 'Tiene usuarios: páselos a otro rol primero' : undefined}>
                Borrar rol
              </Boton>
            )}
            {elegido.base && <Chip tono="info">Rol base</Chip>}
          </div>
        </Tarjeta>
      )}
    </div>
  )
}
