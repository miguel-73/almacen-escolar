import { useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { CircleCheck, FileText, Plus, ScanBarcode, Trash2, UserCheck, UserRound } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { Asignacion, BienDetalle, HistorialPrestamoBien, Solicitante } from '../api/tipos'
import {
  Acciones,
  Alerta,
  Boton,
  BotonEnlace,
  CampoArea,
  CampoSelector,
  CampoTexto,
  Codigo,
  Encabezado,
  ListaSimple,
  Rejilla,
  Renglon,
  Tarjeta,
} from '../componentes/ui'
import { BotonEscanear } from '../componentes/Escaner'
import { abrirPdf } from '../descargas'
import { hoyISO, useCarga } from '../utilidades'

type Agregado = { codigo: string; nombre: string; estado: string; problema: string | null }

/** Dejar bienes a cargo de una persona y sacar el acta de entrega para firmar. */
export default function NuevaAsignacion() {
  const [parametros] = useSearchParams()
  const codigoInicial = parametros.get('codigo')
  const personas = useCarga(() => api.get<Solicitante[]>('/api/prestamos/solicitantes/'), [])
  const campoCodigo = useRef<HTMLInputElement>(null)
  const [persona, setPersona] = useState('')
  const [codigo, setCodigo] = useState('')
  const [bienes, setBienes] = useState<Agregado[]>([])
  const [fecha, setFecha] = useState(hoyISO())
  const [observaciones, setObservaciones] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [hecha, setHecha] = useState<Asignacion | null>(null)

  function sumar(agregado: Agregado) {
    setBienes((actuales) => (actuales.some((b) => b.codigo === agregado.codigo) ? actuales : [...actuales, agregado]))
  }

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
        estado: bien.estado_nombre,
        problema: !bien.activo ? 'Dado de baja' : abierto ? `Prestado a ${abierto.solicitante_nombre}` : null,
      })
    } catch {
      sumar({ codigo: valor, nombre: '', estado: '', problema: 'No existe' })
    }
    campoCodigo.current?.focus()
  }

  useEffect(() => {
    if (codigoInicial) void agregar(undefined, codigoInicial)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [codigoInicial])

  const validos = bienes.filter((b) => !b.problema)

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setErrores({})
    try {
      setHecha(
        await api.post<Asignacion>('/api/asignaciones/', {
          persona: Number(persona),
          codigos: validos.map((b) => b.codigo),
          fecha,
          observaciones,
        }),
      )
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setEnviando(false)
    }
  }

  if (hecha)
    return (
      <>
        <Encabezado titulo="Asignación registrada" icono={UserCheck} volver={{ a: '/asignaciones', texto: 'Asignaciones' }} />
        <Tarjeta className="baja-hecha">
          <CircleCheck size={46} aria-hidden className="baja-hecha-icono" />
          <h2>{hecha.numero}</h2>
          <p>
            {hecha.total_bienes} {hecha.total_bienes === 1 ? 'bien queda' : 'bienes quedan'} a cargo de {hecha.persona_nombre}. Imprima el acta y
            que la firme al recibir.
          </p>
          <Acciones>
            <Boton variante="primario" icono={FileText} onClick={() => abrirPdf(api.descargar(`/api/asignaciones/${hecha.id}/acta/`), `${hecha.numero}.pdf`)}>
              Abrir el acta
            </Boton>
            <BotonEnlace a="/asignaciones">Ver asignaciones</BotonEnlace>
          </Acciones>
        </Tarjeta>
      </>
    )

  const mensajes = Object.values(errores).flat()

  return (
    <>
      <Encabezado
        titulo="Nueva asignación"
        icono={UserCheck}
        subtitulo="Deja bienes a cargo de una persona hasta que los devuelva."
        volver={{ a: '/asignaciones', texto: 'Asignaciones' }}
      />
      <form onSubmit={guardar}>
        <Rejilla>
          <Tarjeta titulo="Quién los recibe" icono={UserRound}>
            <CampoSelector
              etiqueta="Persona"
              vacia="Seleccione"
              required
              opciones={(personas.datos ?? []).map((p) => ({ valor: p.id, nombre: p.nombre }))}
              value={persona}
              onChange={(e) => setPersona(e.target.value)}
            />
            <CampoTexto etiqueta="Fecha de entrega" type="date" max={hoyISO()} required value={fecha} onChange={(e) => setFecha(e.target.value)} />
            <CampoArea
              etiqueta="Para qué"
              rows={2}
              maxLength={255}
              placeholder="Equipos del aula 10A, laboratorio de química…"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
            />
            {mensajes.length > 0 && <Alerta tipo="error">{mensajes.join(' ')}</Alerta>}
            <Boton type="submit" variante="primario" icono={UserCheck} cargando={enviando && 'Registrando…'} disabled={!persona || !validos.length || validos.length !== bienes.length}>
              Dejar {validos.length || ''} a cargo
            </Boton>
          </Tarjeta>
          <Tarjeta titulo="Qué bienes" icono={ScanBarcode}>
            <div className="fila-campo">
              <CampoTexto
                ref={campoCodigo}
                etiqueta="Código del bien"
                placeholder="TEC-00001"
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
            <ListaSimple vacio="Todavía no hay bienes.">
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
                  <span className={b.problema ? 'texto-error bloque' : 'tenue bloque'}>{b.problema ?? b.estado}</span>
                </Renglon>
              ))}
            </ListaSimple>
          </Tarjeta>
        </Rejilla>
      </form>
    </>
  )
}
