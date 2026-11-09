import { createElement, useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { Archive, ArchiveX, CircleCheck, FileText, Paperclip, PenLine, Plus, ScanBarcode, Trash2, TriangleAlert } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { Baja, BienDetalle, HistorialPrestamoBien, MotivoBaja } from '../api/tipos'
import { MOTIVOS_BAJA } from '../api/tipos'
import {
  Acciones,
  Alerta,
  Boton,
  BotonEnlace,
  CampoArea,
  CampoTexto,
  Codigo,
  Dialogo,
  Encabezado,
  ListaSimple,
  Rejilla,
  Renglon,
  Tarjeta,
} from '../componentes/ui'
import { BotonEscanear } from '../componentes/Escaner'
import { DialogoFirmas } from '../componentes/Firmas'
import { abrirPdf } from '../descargas'
import { ICONOS_MOTIVO } from '../iconosBaja'
import { formatear, hoyISO } from '../utilidades'

type Agregado = { codigo: string; nombre: string; valor: number; estado: string; problema: string | null }

/** Registrar una baja: qué bienes salen, por qué y quién lo autoriza. Al final queda el acta. */
export default function NuevaBaja() {
  const [parametros] = useSearchParams()
  const codigoInicial = parametros.get('codigo')
  const campoCodigo = useRef<HTMLInputElement>(null)
  const [codigo, setCodigo] = useState('')
  const [bienes, setBienes] = useState<Agregado[]>([])
  const [motivo, setMotivo] = useState<MotivoBaja | ''>('')
  const [fecha, setFecha] = useState(hoyISO())
  const [descripcion, setDescripcion] = useState('')
  const [autoriza, setAutoriza] = useState('')
  const [soporte, setSoporte] = useState<File | null>(null)
  const [confirmando, setConfirmando] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [hecha, setHecha] = useState<Baja | null>(null)
  const [firmando, setFirmando] = useState(false)

  function sumar(agregado: Agregado) {
    setBienes((actuales) => (actuales.some((b) => b.codigo === agregado.codigo) ? actuales : [...actuales, agregado]))
  }

  /** Acepta el código escrito o la dirección completa que escribe un lector de QR. */
  async function agregar(evento?: KeyboardEvent, texto?: string) {
    if (evento && evento.key !== 'Enter') return
    evento?.preventDefault()
    const valor = ((texto ?? codigo).trim().split('/').filter(Boolean).at(-1) ?? '').toUpperCase()
    setCodigo('')
    if (!valor || bienes.some((b) => b.codigo === valor)) return
    try {
      const [bien, historial] = await Promise.all([
        api.get<BienDetalle>(`/api/inventario/bienes/${encodeURIComponent(valor)}/`),
        api.get<HistorialPrestamoBien[]>(`/api/prestamos/bien/${encodeURIComponent(valor)}/`),
      ])
      const abierto = historial.find((h) => !h.devuelto_en)
      sumar({
        codigo: valor,
        nombre: bien.nombre,
        valor: Number(bien.valor),
        estado: bien.estado_nombre,
        problema: !bien.activo ? 'Ya está dado de baja' : abierto ? `Prestado a ${abierto.solicitante_nombre}` : null,
      })
    } catch {
      sumar({ codigo: valor, nombre: '', valor: 0, estado: '', problema: 'No existe' })
    }
    campoCodigo.current?.focus()
  }

  // Desde la ficha del bien ("Dar de baja") llega con el código puesto.
  useEffect(() => {
    if (codigoInicial) void agregar(undefined, codigoInicial)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [codigoInicial])

  const validos = bienes.filter((b) => !b.problema)
  const total = validos.reduce((s, b) => s + b.valor, 0)
  const listo = validos.length > 0 && validos.length === bienes.length && motivo && descripcion.trim() && autoriza.trim()

  function revisar(evento: FormEvent) {
    evento.preventDefault()
    if (listo) setConfirmando(true)
  }

  async function registrar() {
    setEnviando(true)
    setErrores({})
    try {
      const baja = await api.post<Baja>('/api/bajas/', {
        fecha,
        motivo,
        descripcion,
        autorizada_por: autoriza,
        codigos: validos.map((b) => b.codigo),
      })
      if (soporte) {
        const formulario = new FormData()
        formulario.append('archivo', soporte)
        await api.subir(`/api/bajas/${baja.id}/soporte/`, formulario).catch(() => undefined)
      }
      setHecha(baja)
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setEnviando(false)
      setConfirmando(false)
    }
  }

  if (hecha)
    return (
      <>
        <Encabezado titulo="Baja registrada" icono={Archive} volver={{ a: '/bajas', texto: 'Bajas' }} />
        <Tarjeta className="baja-hecha">
          <CircleCheck size={46} aria-hidden className="baja-hecha-icono" />
          <h2>{hecha.numero}</h2>
          <p>
            Salieron del inventario {formatear.cantidad(hecha.total_bienes, 'bien', 'bienes')} por {formatear.pesos(hecha.valor)}. Imprima el
            acta, fírmenla y guárdela con los soportes.
          </p>
          <Acciones>
            <Boton variante="primario" icono={FileText} onClick={() => abrirPdf(api.descargar(`/api/bajas/${hecha.id}/acta/`), `${hecha.numero}.pdf`)}>
              Abrir el acta
            </Boton>
            <Boton icono={PenLine} onClick={() => setFirmando(true)}>
              Firmar el acta
            </Boton>
            <BotonEnlace a="/bajas">Ver las bajas</BotonEnlace>
          </Acciones>
        </Tarjeta>
        {firmando && <DialogoFirmas tipo="baja" id={hecha.id} alCerrar={() => setFirmando(false)} />}
      </>
    )

  const mensajes = Object.values(errores).flat()

  return (
    <>
      <Encabezado
        titulo="Registrar baja"
        icono={ArchiveX}
        subtitulo="Retira bienes del inventario de forma definitiva y genera el acta para firmar."
        volver={{ a: '/bajas', texto: 'Bajas' }}
      />
      <form onSubmit={revisar}>
        <Rejilla>
          <Tarjeta titulo="Qué bienes salen" icono={ScanBarcode}>
            <div className="fila-campo">
              <CampoTexto
                ref={campoCodigo}
                etiqueta="Código del bien"
                placeholder="TEC-00012"
                ayuda="Escanee el QR del rótulo o escriba el código y presione Enter."
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                onKeyDown={agregar}
              />
              <Boton icono={Plus} onClick={() => agregar()}>
                Agregar
              </Boton>
              <BotonEscanear alLeer={(c) => void agregar(undefined, c)} />
            </div>
            <ListaSimple vacio="Todavía no hay bienes en esta baja.">
              {bienes.map((b) => (
                <Renglon
                  key={b.codigo}
                  problema={Boolean(b.problema)}
                  inicio={<Codigo valor={b.codigo} />}
                  extremo={
                    <Boton variante="enlace" icono={Trash2} onClick={() => setBienes(bienes.filter((x) => x.codigo !== b.codigo))}>
                      Quitar
                    </Boton>
                  }
                >
                  <strong>{b.nombre || 'Sin nombre'}</strong>
                  <span className={b.problema ? 'texto-error bloque' : 'tenue bloque'}>
                    {b.problema ?? `${b.estado} · ${formatear.pesos(b.valor)}`}
                  </span>
                </Renglon>
              ))}
            </ListaSimple>
            {validos.length > 0 && (
              <p className="baja-total">
                {formatear.cantidad(validos.length, 'bien', 'bienes')} · <strong>{formatear.pesos(total)}</strong> en libros
              </p>
            )}
          </Tarjeta>

          <Tarjeta titulo="Por qué salen" icono={TriangleAlert}>
            <div className="baja-motivos" role="radiogroup" aria-label="Motivo de la baja">
              {MOTIVOS_BAJA.map((m) => (
                <button
                  key={m.valor}
                  type="button"
                  role="radio"
                  aria-checked={motivo === m.valor}
                  className={`baja-motivo motivo-${m.valor} ${motivo === m.valor ? 'activo' : ''}`}
                  onClick={() => setMotivo(m.valor)}
                >
                  <span className="baja-icono">{createElement(ICONOS_MOTIVO[m.valor], { size: 18, 'aria-hidden': true })}</span>
                  <span>
                    <strong>{m.nombre}</strong>
                    <small>{m.ayuda}</small>
                  </span>
                </button>
              ))}
            </div>
            <CampoTexto etiqueta="Fecha" type="date" max={hoyISO()} required value={fecha} onChange={(e) => setFecha(e.target.value)} />
            <CampoArea
              etiqueta="Qué pasó"
              required
              rows={3}
              maxLength={2000}
              placeholder="La tarjeta principal se quemó; el técnico certificó que no tiene arreglo."
              value={descripcion}
              onChange={(e) => setDescripcion(e.target.value)}
            />
            <CampoTexto
              etiqueta="Quién autoriza"
              required
              maxLength={200}
              placeholder="Rectoría · Acta de comité de inventarios 05"
              value={autoriza}
              onChange={(e) => setAutoriza(e.target.value)}
            />
            <label className="baja-soporte">
              <Paperclip size={16} aria-hidden />
              <span>{soporte ? soporte.name : 'Adjuntar soporte (concepto técnico, denuncia…) — opcional'}</span>
              <input type="file" accept=".pdf,.jpg,.jpeg,.png" hidden onChange={(e) => setSoporte(e.target.files?.[0] ?? null)} />
            </label>
            {mensajes.length > 0 && <Alerta tipo="error">{mensajes.join(' ')}</Alerta>}
            <Boton type="submit" variante="peligro" icono={ArchiveX} disabled={!listo}>
              Dar de baja {validos.length ? formatear.cantidad(validos.length, 'bien', 'bienes') : ''}
            </Boton>
          </Tarjeta>
        </Rejilla>
      </form>

      {confirmando && (
        <Dialogo
          titulo="¿Dar de baja estos bienes?"
          icono={ArchiveX}
          subtitulo="Es definitivo: salen del inventario activo y no se pueden prestar ni trasladar."
          alCerrar={() => setConfirmando(false)}
          acciones={
            <>
              <Boton onClick={() => setConfirmando(false)}>Revisar otra vez</Boton>
              <Boton variante="peligro" icono={ArchiveX} onClick={registrar} cargando={enviando && 'Registrando…'}>
                Sí, dar de baja
              </Boton>
            </>
          }
        >
          <ul className="consumo-pedido">
            {validos.map((b) => (
              <li key={b.codigo}>
                <span>
                  <strong>{b.nombre}</strong>
                  <span className="tenue">{b.codigo}</span>
                </span>
                <span>{formatear.pesos(b.valor)}</span>
              </li>
            ))}
          </ul>
          <p className="baja-total">
            {MOTIVOS_BAJA.find((m) => m.valor === motivo)?.nombre} · <strong>{formatear.pesos(total)}</strong>
          </p>
        </Dialogo>
      )}
    </>
  )
}
