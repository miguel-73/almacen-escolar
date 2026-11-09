import { useState } from 'react'
import { Link } from 'react-router'
import { Boxes, ClipboardList, PackagePlus, Plus, QrCode, Trash2 } from 'lucide-react'
import type { FormEvent } from 'react'
import { api, ErrorApi } from '../api/cliente'
import type { Categoria, Entrada, EstadoBien, Marca, TipoEntrada, Ubicacion } from '../api/tipos'
import { ESTADOS, TIPOS_ENTRADA } from '../api/tipos'
import {
  Acciones,
  Alerta,
  Boton,
  BotonEnlace,
  CampoArea,
  CampoSelector,
  CampoTexto,
  Campos,
  Encabezado,
  EstadoCarga,
  Tarjeta,
} from '../componentes/ui'
import { descargarRotulos } from '../rotulos'
import { hoyISO, opcionesDe, useCarga } from '../utilidades'

type Item = {
  nombre: string
  categoria: string
  ubicacion: string
  cantidad: string
  piezas: string
  marca: string
  modelo: string
  valor_unitario: string
  estado: EstadoBien
  seriales: string
  especificaciones: string
}

const ITEM_VACIO: Item = {
  nombre: '',
  categoria: '',
  ubicacion: '',
  cantidad: '1',
  piezas: '1',
  marca: '',
  modelo: '',
  valor_unitario: '',
  estado: 'bueno',
  seriales: '',
  especificaciones: '',
}

const ETIQUETA_ORIGEN: Record<TipoEntrada, string> = {
  compra: 'Proveedor',
  donacion: 'Donante',
  comodato: 'Entidad que presta',
  dotacion_sed: 'Entidad que entrega',
}

export default function NuevaEntrada() {
  const opciones = useCarga(
    () =>
      Promise.all([
        api.get<Categoria[]>('/api/inventario/categorias/'),
        api.get<Ubicacion[]>('/api/inventario/ubicaciones/'),
        api.get<Marca[]>('/api/inventario/marcas/'),
      ]),
    [],
  )
  const [categorias, ubicaciones, marcas] = opciones.datos ?? [[], [], []]
  const opcionesCategoria = opcionesDe(categorias, (c) => `${c.nombre} (${c.prefijo})`)
  const opcionesUbicacion = opcionesDe(ubicaciones, (u) => `${u.sede_nombre} / ${u.nombre}`)

  const [tipo, setTipo] = useState<TipoEntrada>('dotacion_sed')
  const [fecha, setFecha] = useState(hoyISO())
  const [origen, setOrigen] = useState('')
  const [documento, setDocumento] = useState('')
  const [observaciones, setObservaciones] = useState('')
  const [items, setItems] = useState<Item[]>([{ ...ITEM_VACIO }])
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [enviando, setEnviando] = useState(false)
  const [creada, setCreada] = useState<Entrada | null>(null)
  const [soporte, setSoporte] = useState<File | null>(null)
  const [avisoSoporte, setAvisoSoporte] = useState<string | null>(null)

  const cambiarItem = (i: number, campo: keyof Item, valor: string) =>
    setItems(items.map((item, j) => (j === i ? { ...item, [campo]: valor } : item)))
  const errorDe = (campo: string) => errores[campo]?.join(' ')

  async function subirSoporte(entradaId: number, archivo: File) {
    // El soporte va aparte porque la entrada viaja como JSON.
    const datos = new FormData()
    datos.append('archivo', archivo)
    try {
      await api.subir(`/api/inventario/entradas/${entradaId}/soporte/`, datos)
    } catch (e) {
      setAvisoSoporte(`La entrada quedó guardada, pero el soporte no se subió: ${(e as Error).message}`)
    }
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setErrores({})
    try {
      const entrada = await api.post<Entrada>('/api/inventario/entradas/', {
        tipo,
        fecha,
        origen: origen.trim(),
        documento_referencia: documento.trim(),
        observaciones: observaciones.trim(),
        items: items.map((it) => ({
          nombre: it.nombre.trim(),
          categoria: Number(it.categoria),
          ubicacion: Number(it.ubicacion),
          cantidad: Number(it.cantidad),
          piezas: Number(it.piezas),
          marca: it.marca ? Number(it.marca) : null,
          modelo: it.modelo.trim(),
          valor_unitario: it.valor_unitario || '0',
          estado: it.estado,
          especificaciones: it.especificaciones.trim(),
          seriales: it.seriales
            .split(/[\n,]/)
            .map((s) => s.trim())
            .filter(Boolean),
        })),
      })
      if (soporte) await subirSoporte(entrada.id, soporte)
      setCreada(entrada)
      window.scrollTo({ top: 0 })
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setEnviando(false)
    }
  }

  function reiniciar() {
    setCreada(null)
    setItems([{ ...ITEM_VACIO }])
    setOrigen('')
    setDocumento('')
    setObservaciones('')
    setSoporte(null)
    setAvisoSoporte(null)
  }

  if (creada) {
    return (
      <>
        <Encabezado titulo="Entrada registrada" icono={PackagePlus} />
        <Tarjeta>
          <Alerta tipo="exito">
            Se registraron {creada.total_bienes} bienes de la entrada «{creada.tipo_nombre} · {creada.origen}». Cada
            uno ya tiene su código y su ingreso en el historial.
          </Alerta>
          {avisoSoporte && <Alerta tipo="aviso">{avisoSoporte}</Alerta>}
          <p className="tenue">
            Los rótulos salen en orden de código y cada uno lleva el nombre del bien: péguelo en el artículo que corresponde. Se imprimen en el papel
            elegido en Rótulos.
          </p>
          <Acciones>
            <Boton variante="primario" icono={QrCode} onClick={() => descargarRotulos({ entrada: creada.id })}>
              Imprimir rótulos QR
            </Boton>
            <BotonEnlace a="/bienes">Ver bienes</BotonEnlace>
            <Boton onClick={reiniciar}>Registrar otra</Boton>
          </Acciones>
        </Tarjeta>
      </>
    )
  }

  const faltanParametricas = !opciones.cargando && (!opcionesCategoria.length || !opcionesUbicacion.length)

  return (
    <>
      <Encabezado
        titulo="Registrar entrada"
        icono={PackagePlus}
        subtitulo="Cada unidad recibe su código y su rótulo al guardar."
        volver={{ a: '/entradas', texto: 'Entradas' }}
      />
      <EstadoCarga cargando={opciones.cargando} error={opciones.error} />
      {faltanParametricas && (
        <Alerta tipo="aviso">
          Antes de registrar entradas cree al menos una categoría y una ubicación en{' '}
          <Link to="/configuracion">Configuración</Link>.
        </Alerta>
      )}
      <form onSubmit={guardar} className="formulario">
        <Tarjeta titulo="Datos de la entrada" icono={ClipboardList}>
          <Campos>
            <CampoSelector
              etiqueta="Tipo"
              opciones={TIPOS_ENTRADA}
              value={tipo}
              onChange={(e) => setTipo(e.target.value as TipoEntrada)}
            />
            <CampoTexto
              etiqueta="Fecha"
              type="date"
              max={hoyISO()}
              value={fecha}
              onChange={(e) => setFecha(e.target.value)}
              error={errorDe('fecha')}
              required
            />
            <CampoTexto
              etiqueta={ETIQUETA_ORIGEN[tipo]}
              value={origen}
              onChange={(e) => setOrigen(e.target.value)}
              error={errorDe('origen')}
              maxLength={200}
              required
            />
            <CampoTexto
              etiqueta="Documento"
              ayuda="Acta, factura u oficio."
              value={documento}
              onChange={(e) => setDocumento(e.target.value)}
              maxLength={100}
            />
            <CampoTexto
              etiqueta="Soporte"
              ayuda="PDF o imagen, máximo 10 MB."
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => setSoporte(e.target.files?.[0] ?? null)}
            />
            <CampoArea etiqueta="Observaciones" value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
          </Campos>
        </Tarjeta>

        {items.map((item, i) => (
          <Tarjeta
            key={i}
            titulo={`Bien ${i + 1}`}
            icono={Boxes}
            acciones={
              items.length > 1 && (
                <Boton variante="enlace" icono={Trash2} onClick={() => setItems(items.filter((_, j) => j !== i))}>
                  Quitar
                </Boton>
              )
            }
          >
            {errorDe(`items[${i}]`) && <Alerta tipo="error">{errorDe(`items[${i}]`)}</Alerta>}
            <Campos>
              <CampoTexto
                etiqueta="Nombre"
                placeholder="Portátil, Kit fútbol, Microscopio…"
                value={item.nombre}
                onChange={(e) => cambiarItem(i, 'nombre', e.target.value)}
                maxLength={150}
                required
              />
              <CampoSelector
                etiqueta="Categoría"
                vacia="Seleccione"
                opciones={opcionesCategoria}
                value={item.categoria}
                onChange={(e) => cambiarItem(i, 'categoria', e.target.value)}
                required
              />
              <CampoSelector
                etiqueta="Ubicación"
                vacia="Seleccione"
                opciones={opcionesUbicacion}
                value={item.ubicacion}
                onChange={(e) => cambiarItem(i, 'ubicacion', e.target.value)}
                required
              />
              <CampoTexto
                etiqueta="Cantidad"
                ayuda="Un código y un rótulo por unidad."
                type="number"
                min={1}
                max={500}
                value={item.cantidad}
                onChange={(e) => cambiarItem(i, 'cantidad', e.target.value)}
                required
              />
              <CampoTexto
                etiqueta="Piezas por unidad"
                ayuda="Más de 1 en kits: 10 balones en una maleta."
                type="number"
                min={1}
                value={item.piezas}
                onChange={(e) => cambiarItem(i, 'piezas', e.target.value)}
                required
              />
              <CampoSelector
                etiqueta="Estado"
                opciones={ESTADOS}
                value={item.estado}
                onChange={(e) => cambiarItem(i, 'estado', e.target.value)}
              />
              <CampoSelector
                etiqueta="Marca"
                vacia="Sin marca"
                opciones={opcionesDe(marcas, (m) => m.nombre)}
                value={item.marca}
                onChange={(e) => cambiarItem(i, 'marca', e.target.value)}
              />
              <CampoTexto
                etiqueta="Modelo"
                value={item.modelo}
                onChange={(e) => cambiarItem(i, 'modelo', e.target.value)}
                maxLength={100}
              />
              <CampoTexto
                etiqueta="Valor unitario (COP)"
                type="number"
                min={0}
                step="0.01"
                value={item.valor_unitario}
                onChange={(e) => cambiarItem(i, 'valor_unitario', e.target.value)}
              />
              <CampoArea
                etiqueta="Seriales"
                ayuda="Opcional. Uno por línea o separados por coma."
                value={item.seriales}
                onChange={(e) => cambiarItem(i, 'seriales', e.target.value)}
              />
              <CampoArea
                etiqueta="Especificaciones"
                value={item.especificaciones}
                onChange={(e) => cambiarItem(i, 'especificaciones', e.target.value)}
              />
            </Campos>
          </Tarjeta>
        ))}

        {errorDe('detail') && <Alerta tipo="error">{errorDe('detail')}</Alerta>}
        {errorDe('items') && <Alerta tipo="error">{errorDe('items')}</Alerta>}
        <Acciones>
          <Boton icono={Plus} onClick={() => setItems([...items, { ...ITEM_VACIO }])}>
            Agregar otro bien
          </Boton>
          <Boton type="submit" variante="primario" cargando={enviando && 'Guardando…'}>
            Guardar entrada
          </Boton>
        </Acciones>
      </form>
    </>
  )
}
