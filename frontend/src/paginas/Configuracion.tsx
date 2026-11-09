import { useState } from 'react'
import type { FormEvent } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Building2, MapPin, Pencil, Plus, Settings, Tags, Award } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { Sede } from '../api/tipos'
import {
  Acciones,
  Alerta,
  Boton,
  CampoSelector,
  CampoTexto,
  Casilla,
  Chip,
  Encabezado,
  EstadoCarga,
  Pestanas,
  Rejilla,
  Tabla,
  Tarjeta,
} from '../componentes/ui'
import type { Columna, Opcion } from '../componentes/ui'
import { FormularioColegio } from '../componentes/FormularioColegio'
import { useCarga } from '../utilidades'

type Registro = { id: number; activo: boolean; [campo: string]: string | number | boolean }

type Campo = {
  nombre: string
  etiqueta: string
  ayuda?: string
  /** Opciones fijas o, para `sede`, las sedes cargadas. */
  opciones?: Opcion[] | 'sedes'
  maximo?: number
  obligatorio?: boolean
}

type Tipo = 'categorias' | 'marcas' | 'sedes' | 'ubicaciones'

type Definicion = {
  singular: string
  icono: LucideIcon
  campos: Campo[]
  columnas: Columna<Registro>[]
}

const TIPOS_UBICACION: Opcion[] = [
  { valor: 'bodega', nombre: 'Bodega' },
  { valor: 'aula', nombre: 'Aula' },
  { valor: 'laboratorio', nombre: 'Laboratorio' },
  { valor: 'sala_sistemas', nombre: 'Sala de sistemas' },
  { valor: 'oficina', nombre: 'Oficina' },
  { valor: 'otro', nombre: 'Otro' },
]

const ESTADO: Columna<Registro> = {
  titulo: 'Estado',
  celda: (r) => (r.activo ? <Chip tono="bueno" punto>Activo</Chip> : <Chip punto>Inactivo</Chip>),
}

const DEFINICIONES: Record<Tipo, Definicion> = {
  categorias: {
    singular: 'categoría',
    icono: Tags,
    campos: [
      { nombre: 'nombre', etiqueta: 'Nombre', maximo: 100, obligatorio: true },
      {
        nombre: 'prefijo',
        etiqueta: 'Prefijo del código',
        ayuda: 'Hasta 5 letras o números. Encabeza el código: TEC-00001. No cambia si ya hay bienes.',
        maximo: 5,
        obligatorio: true,
      },
    ],
    columnas: [
      { titulo: 'Nombre', celda: (r) => <strong>{r.nombre}</strong> },
      { titulo: 'Prefijo', celda: (r) => <span className="codigo">{r.prefijo}-00001</span> },
      ESTADO,
    ],
  },
  marcas: {
    singular: 'marca',
    icono: Award,
    campos: [{ nombre: 'nombre', etiqueta: 'Nombre', maximo: 100, obligatorio: true }],
    columnas: [{ titulo: 'Nombre', celda: (r) => <strong>{r.nombre}</strong> }, ESTADO],
  },
  sedes: {
    singular: 'sede',
    icono: Building2,
    campos: [
      { nombre: 'nombre', etiqueta: 'Nombre', maximo: 100, obligatorio: true },
      { nombre: 'direccion', etiqueta: 'Dirección', maximo: 200 },
    ],
    columnas: [
      { titulo: 'Nombre', celda: (r) => <strong>{r.nombre}</strong> },
      { titulo: 'Dirección', celda: (r) => r.direccion || '—' },
      ESTADO,
    ],
  },
  ubicaciones: {
    singular: 'ubicación',
    icono: MapPin,
    campos: [
      { nombre: 'sede', etiqueta: 'Sede', opciones: 'sedes', obligatorio: true },
      { nombre: 'nombre', etiqueta: 'Nombre', ayuda: 'Aula 6B, Bodega general, Sala de sistemas 1…', maximo: 100, obligatorio: true },
      { nombre: 'tipo', etiqueta: 'Tipo', opciones: TIPOS_UBICACION, obligatorio: true },
    ],
    columnas: [
      { titulo: 'Nombre', celda: (r) => <strong>{r.nombre}</strong> },
      { titulo: 'Sede', celda: (r) => r.sede_nombre },
      { titulo: 'Tipo', celda: (r) => r.tipo_nombre },
      ESTADO,
    ],
  },
}

const PESTANAS: { valor: Tipo; nombre: string }[] = [
  { valor: 'categorias', nombre: 'Categorías' },
  { valor: 'marcas', nombre: 'Marcas' },
  { valor: 'sedes', nombre: 'Sedes' },
  { valor: 'ubicaciones', nombre: 'Ubicaciones' },
]

type Formulario = { id: number | null; valores: Record<string, string>; activo: boolean }

const vacio = (definicion: Definicion): Formulario => ({
  id: null,
  valores: Object.fromEntries(definicion.campos.map((c) => [c.nombre, ''])),
  activo: true,
})

/** Paramétricas del inventario: lo que el colegio configura sin programar. */
export default function Configuracion() {
  const [parametros, setParametros] = useSearchParams()
  const tipo = (parametros.get('tipo') as Tipo) in DEFINICIONES ? (parametros.get('tipo') as Tipo) : 'categorias'
  const definicion = DEFINICIONES[tipo]
  const lista = useCarga(() => api.get<Registro[]>(`/api/inventario/${tipo}/`), [tipo])
  const sedes = useCarga(() => api.get<Sede[]>('/api/inventario/sedes/'), [tipo])
  const [formulario, setFormulario] = useState<Formulario>(() => vacio(definicion))
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [guardando, setGuardando] = useState(false)
  const [aviso, setAviso] = useState<string | null>(null)

  function cambiarTipo(nuevo: Tipo) {
    setParametros({ tipo: nuevo })
    setFormulario(vacio(DEFINICIONES[nuevo]))
    setErrores({})
    setAviso(null)
  }

  function editar(registro: Registro) {
    setFormulario({
      id: registro.id,
      valores: Object.fromEntries(definicion.campos.map((c) => [c.nombre, String(registro[c.nombre] ?? '')])),
      activo: registro.activo,
    })
    setErrores({})
    setAviso(null)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setErrores({})
    const cuerpo = { ...formulario.valores, activo: formulario.activo }
    try {
      if (formulario.id) await api.patch(`/api/inventario/${tipo}/${formulario.id}/`, cuerpo)
      else await api.post(`/api/inventario/${tipo}/`, cuerpo)
      setAviso(formulario.id ? `Se guardaron los cambios de la ${definicion.singular}.` : `Se creó la ${definicion.singular}.`)
      setFormulario(vacio(definicion))
      lista.recargar()
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setGuardando(false)
    }
  }

  const opcionesDe = (campo: Campo): Opcion[] =>
    campo.opciones === 'sedes'
      ? (sedes.datos ?? []).filter((s) => s.activo || String(s.id) === formulario.valores.sede).map((s) => ({ valor: s.id, nombre: s.nombre }))
      : (campo.opciones ?? [])

  const columnas: Columna<Registro>[] = [
    ...definicion.columnas,
    {
      titulo: '',
      alinear: 'derecha',
      celda: (r) => (
        <Boton tamano="pequeno" icono={Pencil} onClick={() => editar(r)}>
          Editar
        </Boton>
      ),
    },
  ]

  return (
    <>
      <Encabezado
        titulo="Configuración"
        icono={Settings}
        subtitulo="Datos del colegio y las listas que usa el inventario: categorías, marcas, sedes y ubicaciones."
      />
      <FormularioColegio />
      <Pestanas opciones={PESTANAS} valor={tipo} alCambiar={cambiarTipo} />
      {aviso && <Alerta tipo="exito">{aviso}</Alerta>}
      <Rejilla ancha>
        <Tarjeta sinRelleno titulo={PESTANAS.find((p) => p.valor === tipo)?.nombre} icono={definicion.icono}>
          <EstadoCarga cargando={lista.cargando && !lista.datos} error={lista.error} />
          {lista.datos && (
            <Tabla
              columnas={columnas}
              filas={lista.datos}
              clave={(r) => r.id}
              vacio={`Todavía no hay ${PESTANAS.find((p) => p.valor === tipo)?.nombre.toLowerCase()}.`}
            />
          )}
        </Tarjeta>
        <Tarjeta
          titulo={formulario.id ? `Editar ${definicion.singular}` : `Nueva ${definicion.singular}`}
          icono={formulario.id ? Pencil : Plus}
          alEnviar={guardar}
          className="formulario-lateral"
        >
          {definicion.campos.map((campo) =>
            campo.opciones ? (
              <CampoSelector
                key={campo.nombre}
                etiqueta={campo.etiqueta}
                ayuda={campo.ayuda}
                error={errores[campo.nombre]?.join(' ')}
                vacia="Seleccione"
                opciones={opcionesDe(campo)}
                value={formulario.valores[campo.nombre]}
                onChange={(e) => setFormulario({ ...formulario, valores: { ...formulario.valores, [campo.nombre]: e.target.value } })}
                required={campo.obligatorio}
              />
            ) : (
              <CampoTexto
                key={campo.nombre}
                etiqueta={campo.etiqueta}
                ayuda={campo.ayuda}
                error={errores[campo.nombre]?.join(' ')}
                maxLength={campo.maximo}
                value={formulario.valores[campo.nombre]}
                onChange={(e) => setFormulario({ ...formulario, valores: { ...formulario.valores, [campo.nombre]: e.target.value } })}
                required={campo.obligatorio}
              />
            ),
          )}
          <Casilla
            etiqueta="Activa: aparece para elegir en entradas y préstamos"
            marcada={formulario.activo}
            alCambiar={(activo) => setFormulario({ ...formulario, activo })}
          />
          {(errores.detail || errores.non_field_errors) && (
            <Alerta tipo="error">{[...(errores.detail ?? []), ...(errores.non_field_errors ?? [])].join(' ')}</Alerta>
          )}
          <Acciones>
            <Boton type="submit" variante="primario" cargando={guardando && 'Guardando…'}>
              {formulario.id ? 'Guardar cambios' : 'Crear'}
            </Boton>
            {formulario.id && <Boton onClick={() => setFormulario(vacio(definicion))}>Cancelar</Boton>}
          </Acciones>
        </Tarjeta>
      </Rejilla>
    </>
  )
}
