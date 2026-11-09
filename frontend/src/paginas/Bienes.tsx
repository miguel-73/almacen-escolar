import { useState } from 'react'
import { Boxes, LayoutGrid, List, MapPin, PackagePlus, User } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../api/cliente'
import type { BienLista, Categoria, FiltroReporte, Pagina, Sede, Ubicacion } from '../api/tipos'
import { ESTADOS } from '../api/tipos'
import { IconoCategoria } from '../componentes/IconoCategoria'
import { PanelFiltros } from '../componentes/PanelFiltros'
import {
  BotonEnlace,
  Codigo,
  Encabezado,
  EstadoCarga,
  EtiquetaEstado,
  Paginacion,
  Tabla,
  Tarjeta,
  Vacio,
} from '../componentes/ui'
import type { Columna } from '../componentes/ui'
import { Si } from '../permisos'
import { formatear, opcionesDe, useCarga } from '../utilidades'

type Vista = 'tarjetas' | 'tabla'
const CLAVE_VISTA = 'almacen.bienes.vista'

const COLUMNAS: Columna<BienLista>[] = [
  { titulo: 'Código', celda: (b) => <Codigo valor={b.codigo} a /> },
  {
    titulo: 'Nombre',
    celda: (b) => (
      <>
        {b.nombre}
        {(b.marca_nombre || b.serial) && (
          <span className="tenue bloque">
            {[b.marca_nombre, b.modelo, b.serial && `S/N ${b.serial}`].filter(Boolean).join(' · ')}
          </span>
        )}
      </>
    ),
  },
  { titulo: 'Categoría', celda: (b) => b.categoria_nombre },
  { titulo: 'Ubicación', celda: (b) => b.ubicacion_nombre },
  { titulo: 'Responsable', celda: (b) => b.responsable_nombre || <span className="tenue">—</span> },
  { titulo: 'Estado', celda: (b) => <EtiquetaEstado estado={b.estado} nombre={b.estado_nombre} /> },
]

function leerVista(): Vista {
  try {
    return localStorage.getItem(CLAVE_VISTA) === 'tabla' ? 'tabla' : 'tarjetas'
  } catch {
    return 'tarjetas'
  }
}

function TarjetaBien({ bien, indice }: { bien: BienLista; indice: number }) {
  return (
    <Link
      to={`/bienes/${bien.codigo}`}
      className={`bien-tarjeta estado-${bien.estado} ${bien.foto ? 'con-foto' : ''}`}
      style={{ animationDelay: `${Math.min(indice, 12) * 35}ms` }}
    >
      {bien.foto && (
        <span className="bien-tarjeta-foto">
          <img src={bien.foto} alt="" loading="lazy" />
        </span>
      )}
      <span className="bien-tarjeta-cabeza">
        <span className="bien-tarjeta-icono">
          <IconoCategoria nombre={bien.categoria_nombre} />
        </span>
        <EtiquetaEstado estado={bien.estado} nombre={bien.estado_nombre} />
      </span>
      <span className="bien-tarjeta-codigo">{bien.codigo}</span>
      <strong>{bien.nombre}</strong>
      <span className="tenue bien-tarjeta-modelo">{[bien.marca_nombre, bien.modelo].filter(Boolean).join(' ') || bien.categoria_nombre}</span>
      <span className="bien-tarjeta-dato">
        <MapPin size={13} aria-hidden /> {bien.ubicacion_nombre}
      </span>
      <span className="bien-tarjeta-dato">
        <User size={13} aria-hidden /> {bien.responsable_nombre || 'Sin responsable'}
      </span>
    </Link>
  )
}

export default function Bienes() {
  const [parametros, setParametros] = useSearchParams()
  const filtros = Object.fromEntries(parametros)
  const pagina = Number(filtros.page ?? 1)
  const [vista, setVista] = useState<Vista>(leerVista)

  const opciones = useCarga(
    () =>
      Promise.all([
        api.get<Categoria[]>('/api/inventario/categorias/'),
        api.get<Ubicacion[]>('/api/inventario/ubicaciones/'),
        api.get<Sede[]>('/api/inventario/sedes/'),
      ]),
    [],
  )
  const [categorias, ubicaciones, sedes] = opciones.datos ?? [[], [], []]
  const bienes = useCarga(() => api.get<Pagina<BienLista>>('/api/inventario/bienes/', filtros), [parametros.toString()])

  const definiciones: FiltroReporte[] = [
    { clave: 'q', titulo: 'Buscar', tipo: 'texto', opciones: [] },
    { clave: 'categoria', titulo: 'Categoría', tipo: 'opcion', opciones: aOpciones(opcionesDe(categorias, (c) => c.nombre)) },
    {
      clave: 'ubicacion',
      titulo: 'Ubicación',
      tipo: 'opcion',
      opciones: aOpciones(opcionesDe(ubicaciones, (u) => `${u.sede_nombre} / ${u.nombre}`)),
    },
    { clave: 'estado', titulo: 'Estado', tipo: 'opcion', opciones: ESTADOS.map((e) => ({ valor: e.valor, nombre: e.nombre })) },
    { clave: 'sede', titulo: 'Sede', tipo: 'opcion', opciones: aOpciones(opcionesDe(sedes, (s) => s.nombre)) },
    { clave: 'incluir_inactivos', titulo: 'Incluir dados de baja', tipo: 'casilla', opciones: [] },
  ]

  function cambiar(cambios: Record<string, string>) {
    const nuevos = new URLSearchParams(parametros)
    for (const [clave, valor] of Object.entries(cambios)) {
      if (valor) nuevos.set(clave, valor)
      else nuevos.delete(clave)
    }
    if (!('page' in cambios)) nuevos.delete('page')
    setParametros(nuevos, { replace: true })
  }

  function elegirVista(nueva: Vista) {
    setVista(nueva)
    try {
      localStorage.setItem(CLAVE_VISTA, nueva)
    } catch {
      // Sin almacenamiento (ventana privada): la vista solo dura esta visita.
    }
  }

  const selectorVista = (
    <div className="grafica-vistas" role="group" aria-label="Forma de ver los bienes">
      {(
        [
          ['tarjetas', LayoutGrid, 'Tarjetas'],
          ['tabla', List, 'Tabla'],
        ] as const
      ).map(([valor, Icono, nombre]) => (
        <button key={valor} type="button" className={vista === valor ? 'activa' : undefined} aria-pressed={vista === valor} title={nombre} onClick={() => elegirVista(valor)}>
          <Icono size={15} aria-hidden />
        </button>
      ))}
    </div>
  )

  return (
    <>
      <Encabezado titulo="Bienes" icono={Boxes} subtitulo="Todo lo que tiene el colegio, con su código, ubicación y estado.">
        <Si puede="inventario.editar">
          <BotonEnlace a="/entradas/nueva" variante="primario" icono={PackagePlus}>
            Registrar entrada
          </BotonEnlace>
        </Si>
      </Encabezado>
      {opciones.datos && <PanelFiltros titulo="Filtrar bienes" filtros={definiciones} valores={filtros} alCambiar={cambiar} />}
      <EstadoCarga cargando={bienes.cargando && !bienes.datos} error={bienes.error} />
      {bienes.datos && (
        <Tarjeta sinRelleno icono={Boxes} titulo={formatear.cantidad(bienes.datos.count, 'bien', 'bienes')} acciones={selectorVista}>
          {vista === 'tabla' ? (
            <Tabla columnas={COLUMNAS} filas={bienes.datos.results} clave={(b) => b.id} vacio="No hay bienes con esos filtros." />
          ) : bienes.datos.results.length ? (
            <div className="bienes-tarjetas">
              {bienes.datos.results.map((b, i) => (
                <TarjetaBien key={b.id} bien={b} indice={i} />
              ))}
            </div>
          ) : (
            <Vacio>No hay bienes con esos filtros.</Vacio>
          )}
          <Paginacion
            pagina={pagina}
            total={bienes.datos.count}
            hayAnterior={Boolean(bienes.datos.previous)}
            haySiguiente={Boolean(bienes.datos.next)}
            alCambiar={(p) => cambiar({ page: String(p) })}
          />
        </Tarjeta>
      )}
    </>
  )
}

function aOpciones(lista: { valor: number; nombre: string }[]): { valor: string; nombre: string }[] {
  return lista.map((o) => ({ valor: String(o.valor), nombre: o.nombre }))
}
