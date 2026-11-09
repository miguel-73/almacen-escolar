export type Pagina<T> = { count: number; next: string | null; previous: string | null; results: T[] }

/** Lo que un rol permite hacer. Debe coincidir con `apps/usuarios/roles.py`. */
export type Capacidad =
  | 'inventario.ver'
  | 'inventario.editar'
  | 'inventario.eliminar'
  | 'prestamos.ver'
  | 'prestamos.ver_todos'
  | 'prestamos.editar'
  | 'asignaciones.ver'
  | 'asignaciones.editar'
  | 'consumibles.ver'
  | 'consumibles.editar'
  | 'consumibles.eliminar'
  | 'mantenimientos.ver'
  | 'mantenimientos.editar'
  | 'mantenimientos.eliminar'
  | 'bajas.ver'
  | 'bajas.editar'
  | 'reportes.ver'
  | 'configuracion.editar'
  | 'usuarios.editar'
  | 'actividad.ver'

export type Usuario = {
  id: number
  usuario: string
  nombre: string
  rol: string
  rol_nombre: string
  es_administrador: boolean
  capacidades: Capacidad[]
  foto: string | null
  apariencia: Apariencia
}

export type Apariencia = { color: string; tema: 'auto' | 'claro' | 'oscuro'; menu_plegado: boolean }

export type UsuarioGestion = {
  id: number
  usuario: string
  nombres: string
  apellidos: string
  nombre: string
  correo: string
  rol: string
  rol_nombre: string
  activo: boolean
  es_administrador: boolean
  puede_entrar: boolean
  foto: string | null
  ultimo_ingreso: string | null
  creado: string
}

export type RolConPermisos = {
  id: number
  clave: string
  nombre: string
  descripcion: string
  capacidades: Capacidad[]
  base: boolean
  usuarios: number
}

export type ModuloPermisos = {
  clave: string
  nombre: string
  permisos: { capacidad: Capacidad; accion: 'ver' | 'editar' | 'eliminar' | 'extra'; descripcion: string }[]
}

export type CatalogoRoles = { roles: RolConPermisos[]; modulos: ModuloPermisos[] }

export type Actividad = {
  id: number
  fecha: string
  usuario: number | null
  usuario_nombre: string
  usuario_foto: string | null
  descripcion: string
  metodo: string
  ruta: string
  codigo_respuesta: number
  exitosa: boolean
  ip: string | null
  dispositivo: string
}

export type EstadoBien = 'bueno' | 'regular' | 'danado'

export const ESTADOS: { valor: EstadoBien; nombre: string }[] = [
  { valor: 'bueno', nombre: 'Bueno' },
  { valor: 'regular', nombre: 'Regular' },
  { valor: 'danado', nombre: 'Dañado' },
]

export type Categoria = { id: number; nombre: string; prefijo: string; activo: boolean }
export type Marca = { id: number; nombre: string; activo: boolean }
export type Sede = { id: number; nombre: string; direccion: string; activo: boolean }
export type Ubicacion = {
  id: number
  sede: number
  sede_nombre: string
  nombre: string
  tipo: string
  tipo_nombre: string
  activo: boolean
}

export type BienLista = {
  id: number
  codigo: string
  nombre: string
  categoria: number
  categoria_nombre: string
  marca_nombre: string
  modelo: string
  serial: string
  estado: EstadoBien
  estado_nombre: string
  ubicacion: number
  ubicacion_nombre: string
  responsable_nombre: string
  activo: boolean
  /** Dirección completa de la foto, o null si no tiene. */
  foto: string | null
}

export type BienDetalle = BienLista & {
  especificaciones: string
  valor: string
  piezas: number
  entrada: number
  entrada_tipo: string
  entrada_fecha: string
  entrada_origen: string
  creado: string
  /** Si se dio de baja: el acta y el motivo. */
  baja: { id: number; numero: string; fecha: string; motivo: string } | null
}

export type Movimiento = {
  id: number
  fecha: string
  tipo: string
  tipo_nombre: string
  estado: EstadoBien
  estado_nombre: string
  ubicacion_origen_nombre: string
  ubicacion_destino_nombre: string
  detalle: string
  usuario_nombre: string
}

export type TipoEntrada = 'compra' | 'donacion' | 'comodato' | 'dotacion_sed'

export const TIPOS_ENTRADA: { valor: TipoEntrada; nombre: string }[] = [
  { valor: 'dotacion_sed', nombre: 'Dotación Secretaría de Educación' },
  { valor: 'compra', nombre: 'Compra' },
  { valor: 'donacion', nombre: 'Donación' },
  { valor: 'comodato', nombre: 'Comodato' },
]

export type Entrada = {
  id: number
  tipo: TipoEntrada
  tipo_nombre: string
  fecha: string
  origen: string
  documento_referencia: string
  observaciones: string
  soporte: string | null
  registrada_por_nombre: string
  total_bienes: number
  creada: string
}

export type Resumen = {
  total_bienes: number
  valor_total: string
  por_estado: { estado: EstadoBien; total: number }[]
  por_categoria: { categoria__nombre: string; total: number }[]
  por_sede: { ubicacion__sede__nombre: string; total: number }[]
  ultimas_entradas: {
    id: number
    tipo: TipoEntrada
    fecha: string
    origen: string
    total_bienes: number
  }[]
}

export type ResumenPrestamos = { abiertos: number; vencidos: number; bienes_prestados: number }

export type PrestamoItem = {
  codigo: string
  nombre: string
  piezas_entregadas: number
  estado_entrega: EstadoBien
  estado_entrega_nombre: string
  devuelto_en: string | null
  piezas_devueltas: number | null
  estado_devolucion: EstadoBien | ''
  estado_devolucion_nombre: string
  novedad: string
  recibido_por_nombre: string
}

export type Prestamo = {
  id: number
  solicitante: number
  solicitante_nombre: string
  solicitante_foto: string | null
  fecha_prestamo: string
  fecha_limite: string
  observaciones: string
  entregado_por_nombre: string
  pendientes: number
  vencido: boolean
  items: PrestamoItem[]
}

export type HistorialPrestamoBien = {
  prestamo: number
  solicitante_nombre: string
  fecha_prestamo: string
  fecha_limite: string
  devuelto_en: string | null
  estado_devolucion: EstadoBien | ''
  novedad: string
  vencido: boolean
}

export type Solicitante = { id: number; nombre: string; foto: string | null }

export type TipoColumna = 'texto' | 'numero' | 'pesos' | 'fecha' | 'fecha_hora' | 'estado'
export type ColumnaReporte = { clave: string; titulo: string; tipo: TipoColumna; sumar: boolean }
export type ValorReporte = string | number | null

/** Lo que dice el catálogo de cada reporte (`apps/reportes/catalogo.py`). */
export type DefinicionReporte = {
  clave: string
  titulo: string
  descripcion: string
  ejemplo: boolean
  nota: string
  agrupar_por: string | null
  columnas: ColumnaReporte[]
}

export type FiltroReporte = {
  clave: string
  titulo: string
  tipo: 'opcion' | 'fecha' | 'casilla' | 'texto' | 'numero'
  opciones: { valor: string; nombre: string }[]
}

/** Gráfica calculada por el back con las mismas filas del reporte. */
export type Grafica = {
  titulo: string
  tipo: 'dona' | 'barras' | 'columnas' | 'medidor' | 'arbol'
  formato: 'pesos' | 'numero'
  estado: boolean
  apilada: boolean
  /** Filtro del reporte que se aplica al hacer clic en una categoría. */
  filtro: string | null
  /** Categoría cuyo porcentaje muestra el medidor. */
  destacar: string | null
  series: { clave: string; nombre: string }[]
  puntos: { nombre: string; valores: number[] }[]
}

export type DatosReporte = DefinicionReporte & {
  filtros: FiltroReporte[]
  filas: Record<string, ValorReporte>[]
  totales: Record<string, number>
  filtros_aplicados: { titulo: string; valor: string }[]
  generado: string
  graficas: Grafica[]
  institucion: string
}

export type Tablero = {
  cifras: {
    bienes: number
    valor: number
    prestados: number
    prestamos_abiertos: number
    vencidos: number
    buen_estado: number
  }
  alertas: { tono: 'peligro' | 'aviso' | 'info'; titulo: string; detalle: string; enlace: string }[]
  graficas: Grafica[]
  actividad: { tipo: string; texto: string; codigo: string; persona: string; fecha: string }[]
}

/** Datos del colegio: los usa el inicio de sesión, el menú, los rótulos y los reportes. */
export type Institucion = { nombre: string; logo: string | null; color: string; actualizado: string }

export type GrupoConsumible = 'papeleria' | 'aseo' | 'laboratorio' | 'deportes' | 'cafeteria' | 'otro'
export type EstadoStock = 'agotado' | 'bajo' | 'en_minimo' | 'suficiente'

export const GRUPOS_CONSUMIBLE: { valor: GrupoConsumible; nombre: string }[] = [
  { valor: 'papeleria', nombre: 'Papelería' },
  { valor: 'aseo', nombre: 'Aseo' },
  { valor: 'laboratorio', nombre: 'Laboratorio' },
  { valor: 'deportes', nombre: 'Deportes' },
  { valor: 'cafeteria', nombre: 'Cafetería' },
  { valor: 'otro', nombre: 'Otro' },
]

export type Consumible = {
  id: number
  nombre: string
  grupo: GrupoConsumible
  grupo_nombre: string
  unidad: string
  ubicacion: number
  ubicacion_nombre: string
  existencia: number
  minimo: number
  activo: boolean
  estado_stock: EstadoStock
  estado_nombre: string
}

export type ResumenConsumibles = { total: number; por_pedir: number; agotados: number; solicitudes_pendientes: number }

export type MovimientoConsumible = {
  id: number
  tipo: 'entrada' | 'salida' | 'ajuste'
  tipo_nombre: string
  cantidad: number
  existencia: number
  fecha: string
  detalle: string
  usuario_nombre: string
  receptor_nombre: string
  solicitud: number | null
}

export type SolicitudConsumibles = {
  id: number
  solicitante: number
  solicitante_nombre: string
  solicitante_foto: string | null
  estado: 'pendiente' | 'despachada' | 'rechazada'
  estado_nombre: string
  observaciones: string
  creada: string
  atendida_por_nombre: string
  atendida_en: string | null
  respuesta: string
  items: {
    id: number
    consumible: number
    consumible_nombre: string
    unidad: string
    disponible: number
    cantidad: number
    entregada: number | null
  }[]
}

export type MotivoBaja = 'dano' | 'obsolescencia' | 'perdida' | 'hurto' | 'traspaso'

export const MOTIVOS_BAJA: { valor: MotivoBaja; nombre: string; ayuda: string }[] = [
  { valor: 'dano', nombre: 'Daño sin reparación', ayuda: 'Se dañó y repararlo no vale la pena.' },
  { valor: 'obsolescencia', nombre: 'Obsolescencia', ayuda: 'Ya no sirve para lo que se necesita.' },
  { valor: 'perdida', nombre: 'Pérdida', ayuda: 'No aparece después de buscarlo.' },
  { valor: 'hurto', nombre: 'Hurto', ayuda: 'Se lo robaron; adjunte la denuncia.' },
  { valor: 'traspaso', nombre: 'Entrega a otra entidad', ayuda: 'Pasa a otra institución o a la Secretaría.' },
]

export type Baja = {
  id: number
  numero: string
  fecha: string
  motivo: MotivoBaja
  motivo_nombre: string
  descripcion: string
  autorizada_por: string
  soporte: string | null
  registrada_por_nombre: string
  creada: string
  total_bienes: number
  valor: string
  items: { codigo: string; nombre: string; categoria: string; ubicacion: string; estado: EstadoBien; estado_nombre: string; valor: string }[]
}

export type ResumenBajas = { actas: number; bienes: number; valor: string | number }

export type AsignacionItem = {
  codigo: string
  nombre: string
  categoria: string
  ubicacion: string
  estado_entrega: EstadoBien
  estado_entrega_nombre: string
  devuelto_en: string | null
  estado_devolucion: EstadoBien | ''
  estado_devolucion_nombre: string
  recibido_por_nombre: string
  novedad: string
}

export type Asignacion = {
  id: number
  numero: string
  persona: number
  persona_nombre: string
  persona_foto: string | null
  fecha: string
  entregado_por_nombre: string
  observaciones: string
  creada: string
  total_bienes: number
  pendientes: number
  items: AsignacionItem[]
}

export type ResumenAsignaciones = { bienes_a_cargo: number; personas: number; actas_vigentes: number }

export type PazYSalvo = {
  paz_y_salvo: boolean
  pendientes: { codigo: string; nombre: string; situacion: string; documento: string }[]
}

export type EstadoMantenimiento = 'programado' | 'en_curso' | 'terminado' | 'cancelado'
export type TipoMantenimiento = 'preventivo' | 'correctivo'

export type Mantenimiento = {
  id: number
  codigo: string
  bien_nombre: string
  categoria: string
  ubicacion: string
  tipo: TipoMantenimiento
  tipo_nombre: string
  estado: EstadoMantenimiento
  estado_nombre: string
  descripcion: string
  tecnico: string
  fecha_programada: string
  cada_meses: number | null
  iniciado_en: string | null
  terminado_en: string | null
  resultado: string
  costo: string
  estado_final: EstadoBien | ''
  estado_final_nombre: string
  atrasado: boolean
  registrado_por_nombre: string
}

export type ResumenMantenimientos = {
  programados: number
  atrasados: number
  en_curso: number
  terminados_anio: number
  costo_anio: number | string
}
