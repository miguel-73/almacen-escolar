import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { KeyRound, Pencil, UserPlus, Users } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { CatalogoRoles, Pagina, UsuarioGestion } from '../api/tipos'
import { EditorRoles } from '../componentes/EditorRoles'
import {
  Acciones,
  Alerta,
  Avatar,
  Boton,
  CampoSelector,
  CampoTexto,
  Campos,
  Casilla,
  Chip,
  Encabezado,
  EstadoCarga,
  Paginacion,
  Pestanas,
  Rejilla,
  Tabla,
  Tarjeta,
} from '../componentes/ui'
import type { Columna } from '../componentes/ui'
import { useSesion } from '../sesion'
import { formatear, useCarga } from '../utilidades'

type Formulario = {
  id: number | null
  usuario: string
  nombres: string
  apellidos: string
  correo: string
  rol: string
  activo: boolean
  clave: string
}

const VACIO: Formulario = {
  id: null,
  usuario: '',
  nombres: '',
  apellidos: '',
  correo: '',
  rol: '',
  activo: true,
  clave: '',
}

export default function Usuarios() {
  const { usuario: yo } = useSesion()
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const pagina = Number(filtros.page ?? 1)
  const [texto, setTexto] = useState(filtros.q ?? '')
  const lista = useCarga(() => api.get<Pagina<UsuarioGestion>>('/api/usuarios/', filtros), [parametros.toString()])
  const vista = filtros.vista === 'roles' ? 'roles' : 'usuarios'
  const matriz = useCarga(() => api.get<CatalogoRoles>('/api/usuarios/roles/'), [vista])
  const [formulario, setFormulario] = useState<Formulario>(VACIO)
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [guardando, setGuardando] = useState(false)
  const [aviso, setAviso] = useState<string | null>(null)
  const [nuevaClave, setNuevaClave] = useState('')
  const [errorClave, setErrorClave] = useState<string | null>(null)
  const opcionesRol = (matriz.datos?.roles ?? []).map((r) => ({
    valor: r.clave,
    nombre: r.nombre,
  }))

  function cambiar(clave: string, valor: string) {
    const nuevos = new URLSearchParams(parametros)
    if (valor) nuevos.set(clave, valor)
    else nuevos.delete(clave)
    if (clave !== 'page') nuevos.delete('page')
    setParametros(nuevos, { replace: true })
  }

  useEffect(() => {
    const espera = setTimeout(() => texto.trim() !== (filtros.q ?? '') && cambiar('q', texto.trim()), 350)
    return () => clearTimeout(espera)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto])

  function editar(u: UsuarioGestion) {
    setFormulario({
      id: u.id,
      usuario: u.usuario,
      nombres: u.nombres,
      apellidos: u.apellidos,
      correo: u.correo,
      rol: u.rol,
      activo: u.activo,
      clave: '',
    })
    setErrores({})
    setAviso(null)
    setNuevaClave('')
    setErrorClave(null)
    // En celular el formulario queda debajo de la lista: llevarlo a la vista.
    document.querySelector('.formulario-lateral')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const campo = (nombre: keyof Formulario) => ({
    value: String(formulario[nombre]),
    error: errores[nombre]?.join(' '),
    onChange: (e: { target: { value: string } }) => setFormulario({ ...formulario, [nombre]: e.target.value }),
  })

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setErrores({})
    const { id, usuario, clave, ...datos } = formulario
    try {
      if (id)
        await api.patch(
          `/api/usuarios/${id}/`,
          id === yo?.id
            ? {
                nombres: datos.nombres,
                apellidos: datos.apellidos,
                correo: datos.correo,
              }
            : datos,
        )
      else await api.post('/api/usuarios/', { ...datos, usuario, clave })
      setAviso(id ? `Se guardaron los cambios de ${datos.nombres}.` : `Se creó el usuario ${usuario.trim().toLowerCase()}.`)
      setFormulario(VACIO)
      lista.recargar()
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  async function guardarClave() {
    if (!formulario.id) return
    setErrorClave(null)
    try {
      await api.post(`/api/usuarios/${formulario.id}/clave/`, {
        clave: nuevaClave,
      })
      setNuevaClave('')
      setAviso(`Se cambió la clave de ${formulario.nombres}. Ya puede iniciar sesión con ella.`)
      lista.recargar()
    } catch (e) {
      setErrorClave(e instanceof ErrorApi ? Object.values(e.campos).flat().join(' ') : (e as Error).message)
    }
  }

  const columnas: Columna<UsuarioGestion>[] = [
    {
      titulo: 'Persona',
      celda: (u) => (
        <span className="persona">
          <Avatar nombre={u.nombre} foto={u.foto} tamano={32} />
          <span>
            <strong>{u.nombre}</strong>
            <span className="tenue bloque">{u.usuario}</span>
          </span>
        </span>
      ),
    },
    {
      titulo: 'Rol',
      celda: (u) => <Chip tono={u.es_administrador ? 'info' : u.rol ? 'bueno' : 'neutro'}>{u.rol_nombre}</Chip>,
    },
    {
      titulo: 'Acceso',
      celda: (u) => (u.puede_entrar ? 'Con clave' : <span className="tenue">Solo préstamos</span>),
    },
    {
      titulo: 'Último ingreso',
      celda: (u) => (u.ultimo_ingreso ? formatear.fechaHora(u.ultimo_ingreso) : <span className="tenue">Nunca</span>),
    },
    {
      titulo: 'Estado',
      celda: (u) =>
        u.activo ? (
          <Chip tono="bueno" punto>
            Activo
          </Chip>
        ) : (
          <Chip punto>Inactivo</Chip>
        ),
    },
    {
      titulo: '',
      alinear: 'derecha',
      celda: (u) => (
        <Boton tamano="pequeno" icono={Pencil} onClick={() => editar(u)} disabled={u.es_administrador && !yo?.es_administrador}>
          Editar
        </Boton>
      ),
    },
  ]

  const editandoYo = formulario.id !== null && formulario.id === yo?.id

  return (
    <>
      <Encabezado titulo="Usuarios y roles" icono={Users} subtitulo="Quién entra al sistema y qué puede hacer cada uno.">
        <Boton variante="primario" icono={UserPlus} onClick={() => setFormulario(VACIO)}>
          Nuevo usuario
        </Boton>
      </Encabezado>
      <Pestanas
        opciones={[
          { valor: 'usuarios', nombre: 'Usuarios', cuenta: lista.datos?.count },
          {
            valor: 'roles',
            nombre: 'Roles y permisos',
            cuenta: matriz.datos?.roles.length,
          },
        ]}
        valor={vista}
        alCambiar={(v) =>
          setParametros(v === 'roles' ? { vista: 'roles' } : {}, {
            replace: true,
          })
        }
      />
      {vista === 'roles' ? (
        <EditorRoles />
      ) : (
        <>
          {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
          <Tarjeta className="filtros">
            <CampoTexto etiqueta="Buscar" type="search" placeholder="Nombre, usuario o correo" value={texto} onChange={(e) => setTexto(e.target.value)} />
            <CampoSelector
              etiqueta="Rol"
              vacia="Todos"
              opciones={[...opcionesRol, { valor: 'administrador', nombre: 'Administrador del sistema' }]}
              value={filtros.rol ?? ''}
              onChange={(e) => cambiar('rol', e.target.value)}
            />
          </Tarjeta>
          <Rejilla ancha>
            <Tarjeta sinRelleno titulo={lista.datos ? formatear.cantidad(lista.datos.count, 'usuario', 'usuarios') : 'Usuarios'} icono={Users}>
              <EstadoCarga cargando={lista.cargando && !lista.datos} error={lista.error} />
              {lista.datos && (
                <>
                  <Tabla columnas={columnas} filas={lista.datos.results} clave={(u) => u.id} vacio="No hay usuarios con esos filtros." />
                  <Paginacion
                    pagina={pagina}
                    total={lista.datos.count}
                    hayAnterior={Boolean(lista.datos.previous)}
                    haySiguiente={Boolean(lista.datos.next)}
                    alCambiar={(p) => cambiar('page', String(p))}
                  />
                </>
              )}
            </Tarjeta>
            <Tarjeta
              titulo={formulario.id ? `Editar a ${formulario.nombres || formulario.usuario}` : 'Nuevo usuario'}
              icono={formulario.id ? Pencil : UserPlus}
              alEnviar={guardar}
              className="formulario-lateral"
            >
              <Campos>
                <CampoTexto
                  etiqueta="Usuario"
                  ayuda={formulario.id ? 'No se cambia.' : 'Para iniciar sesión. Letras, números y . @ + - _'}
                  maxLength={150}
                  required
                  disabled={formulario.id !== null}
                  {...campo('usuario')}
                />
                <CampoTexto etiqueta="Nombres" maxLength={150} required {...campo('nombres')} />
                <CampoTexto etiqueta="Apellidos" maxLength={150} {...campo('apellidos')} />
                <CampoTexto etiqueta="Correo" type="email" {...campo('correo')} />
                <CampoSelector
                  etiqueta="Rol"
                  vacia="Seleccione"
                  opciones={opcionesRol}
                  required
                  disabled={editandoYo}
                  ayuda={editandoYo ? 'No puede cambiar su propio rol.' : undefined}
                  {...campo('rol')}
                />
                {!formulario.id && (
                  <CampoTexto
                    etiqueta="Clave inicial"
                    type="password"
                    autoComplete="new-password"
                    ayuda="Déjela vacía para quien solo pide préstamos y no entra al sistema."
                    {...campo('clave')}
                  />
                )}
              </Campos>
              {!editandoYo && <Casilla etiqueta="Activo" marcada={formulario.activo} alCambiar={(activo) => setFormulario({ ...formulario, activo })} />}
              {errores.detail && <Alerta tipo="error">{errores.detail.join(' ')}</Alerta>}
              <Acciones>
                <Boton type="submit" variante="primario" cargando={guardando && 'Guardando…'}>
                  {formulario.id ? 'Guardar cambios' : 'Crear usuario'}
                </Boton>
                {formulario.id && <Boton onClick={() => setFormulario(VACIO)}>Cancelar</Boton>}
              </Acciones>
              {formulario.id && (
                <div className="subseccion">
                  <h3>
                    <KeyRound size={16} aria-hidden /> Cambiar clave
                  </h3>
                  <div className="fila-campo">
                    <CampoTexto
                      etiqueta="Clave nueva"
                      type="password"
                      autoComplete="new-password"
                      ayuda="Mínimo 8 caracteres, que no sea solo números ni muy común."
                      error={errorClave ?? undefined}
                      value={nuevaClave}
                      onChange={(e) => setNuevaClave(e.target.value)}
                    />
                    <Boton onClick={guardarClave} disabled={!nuevaClave}>
                      Cambiar
                    </Boton>
                  </div>
                </div>
              )}
            </Tarjeta>
          </Rejilla>
        </>
      )}
    </>
  )
}
