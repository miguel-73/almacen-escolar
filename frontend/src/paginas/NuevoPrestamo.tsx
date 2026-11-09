import { useEffect, useRef, useState } from 'react'
import { ArrowLeftRight, Plus, ScanBarcode, Trash2, UserRound } from 'lucide-react'
import type { FormEvent, KeyboardEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router'
import { api, ErrorApi } from '../api/cliente'
import type { BienDetalle, HistorialPrestamoBien, Prestamo, Solicitante } from '../api/tipos'
import {
  Alerta,
  Avatar,
  Boton,
  Codigo,
  CampoArea,
  CampoTexto,
  Encabezado,
  ListaSimple,
  Rejilla,
  Renglon,
  Tarjeta,
} from '../componentes/ui'
import { BotonEscanear } from '../componentes/Escaner'
import { aDatetimeLocal } from '../utilidades'

type Agregado = { codigo: string; nombre: string; piezas: number; problema: string | null }

function finDeJornada(): string {
  const d = new Date()
  d.setHours(d.getHours() < 16 ? 17 : d.getHours() + 2, 0, 0, 0)
  return aDatetimeLocal(d)
}

export default function NuevoPrestamo() {
  const navegar = useNavigate()
  const [busqueda, setBusqueda] = useState('')
  const [personas, setPersonas] = useState<Solicitante[]>([])
  const [persona, setPersona] = useState<Solicitante | null>(null)
  const [limite, setLimite] = useState(finDeJornada())
  const [observaciones, setObservaciones] = useState('')
  const [codigo, setCodigo] = useState('')
  const [bienes, setBienes] = useState<Agregado[]>([])
  const [errores, setErrores] = useState<Record<string, string[]>>({})
  const [enviando, setEnviando] = useState(false)
  const campoCodigo = useRef<HTMLInputElement>(null)
  const [parametros] = useSearchParams()
  const codigoInicial = parametros.get('codigo')

  // Desde la ficha del bien ("Prestar") llega con el código ya puesto.
  useEffect(() => {
    if (codigoInicial) void agregar(undefined, codigoInicial)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [codigoInicial])

  useEffect(() => {
    if (persona) return
    const espera = setTimeout(() => {
      api
        .get<Solicitante[]>('/api/prestamos/solicitantes/', { q: busqueda.trim() })
        .then(setPersonas)
        .catch(() => setPersonas([]))
    }, 250)
    return () => clearTimeout(espera)
  }, [busqueda, persona])

  /** Agrega sin repetir: un doble escaneo del mismo rótulo no duplica el bien. */
  function sumar(agregado: Agregado) {
    setBienes((actuales) => (actuales.some((b) => b.codigo === agregado.codigo) ? actuales : [...actuales, agregado]))
  }

  /** Con lector de QR llega la dirección de la ficha seguida de Enter: se toma el código del final. */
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
      const problema = !bien.activo
        ? 'Dado de baja'
        : bien.estado === 'danado'
          ? 'Está dañado'
          : abierto
            ? `Ya lo tiene ${abierto.solicitante_nombre}`
            : null
      sumar({ codigo: valor, nombre: bien.nombre, piezas: bien.piezas, problema })
    } catch {
      sumar({ codigo: valor, nombre: '', piezas: 0, problema: 'No existe' })
    }
    campoCodigo.current?.focus()
  }

  async function prestar(evento: FormEvent) {
    evento.preventDefault()
    if (!persona) return setErrores({ solicitante: ['Elija a quién se le presta.'] })
    setEnviando(true)
    setErrores({})
    try {
      const prestamo = await api.post<Prestamo>('/api/prestamos/', {
        solicitante: persona.id,
        fecha_limite: new Date(limite).toISOString(),
        codigos: bienes.map((b) => b.codigo),
        observaciones: observaciones.trim(),
      })
      navegar(`/prestamos/${prestamo.id}`, { replace: true })
    } catch (e) {
      setErrores(e instanceof ErrorApi ? e.campos : { detail: [(e as Error).message] })
    } finally {
      setEnviando(false)
    }
  }

  const hayProblemas = bienes.some((b) => b.problema)
  const mensajes = Object.values(errores).flat()

  return (
    <>
      <Encabezado
        titulo="Nuevo préstamo"
        icono={ArrowLeftRight}
        subtitulo="Escanee el QR del rótulo o escriba el código y presione Enter."
        volver={{ a: '/prestamos', texto: 'Préstamos' }}
      />
      <form onSubmit={prestar}>
        <Rejilla>
          <Tarjeta titulo="Quién lo lleva" icono={UserRound}>
            {persona ? (
              <div className="seleccion">
                <span className="persona">
                  <Avatar nombre={persona.nombre} foto={persona.foto} tamano={32} />
                  <strong>{persona.nombre}</strong>
                </span>
                <Boton variante="enlace" onClick={() => setPersona(null)}>
                  Cambiar
                </Boton>
              </div>
            ) : (
              <>
                <CampoTexto
                  etiqueta="Docente"
                  type="search"
                  placeholder="Buscar por nombre o usuario"
                  value={busqueda}
                  onChange={(e) => setBusqueda(e.target.value)}
                />
                <ul className="lista-seleccion">
                  {personas.map((p) => (
                    <li key={p.id}>
                      <button type="button" onClick={() => setPersona(p)}>
                        <Avatar nombre={p.nombre} foto={p.foto} tamano={26} />
                        {p.nombre}
                      </button>
                    </li>
                  ))}
                </ul>
              </>
            )}
            <CampoTexto
              etiqueta="Devolver antes de"
              type="datetime-local"
              value={limite}
              onChange={(e) => setLimite(e.target.value)}
              required
            />
            <CampoArea etiqueta="Observaciones" value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
          </Tarjeta>
          <Tarjeta titulo="Qué se lleva" icono={ScanBarcode}>
            <div className="fila-campo">
              <CampoTexto
                ref={campoCodigo}
                etiqueta="Código del bien"
                ayuda="Escanee o escriba el código y pulse Enter."
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                onKeyDown={agregar}
                autoFocus
              />
              <Boton icono={Plus} onClick={() => agregar()}>
                Agregar
              </Boton>
              <BotonEscanear alLeer={(c) => void agregar(undefined, c)} />
            </div>
            <ListaSimple vacio="Todavía no hay bienes en este préstamo.">
              {bienes.map((b) => (
                <Renglon
                  key={b.codigo}
                  problema={Boolean(b.problema)}
                  extremo={
                    <Boton variante="enlace" icono={Trash2} onClick={() => setBienes(bienes.filter((x) => x.codigo !== b.codigo))}>
                      Quitar
                    </Boton>
                  }
                >
                  <Codigo valor={b.codigo} /> {b.nombre}
                  {b.piezas > 1 && <span className="tenue"> · {b.piezas} piezas</span>}
                  {b.problema && <span className="campo-error bloque">{b.problema}</span>}
                </Renglon>
              ))}
            </ListaSimple>
            {mensajes.length > 0 && <Alerta tipo="error">{mensajes.join(' ')}</Alerta>}
            <Boton
              type="submit"
              variante="primario"
              icono={ArrowLeftRight}
              disabled={!bienes.length || hayProblemas}
              cargando={enviando && 'Registrando…'}
            >
              Prestar {bienes.length || ''} {bienes.length === 1 ? 'bien' : 'bienes'}
            </Boton>
            {hayProblemas && <p className="campo-ayuda">Quite los bienes marcados en rojo para continuar.</p>}
          </Tarjeta>
        </Rejilla>
      </form>
    </>
  )
}
