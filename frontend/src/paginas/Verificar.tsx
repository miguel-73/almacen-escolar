import { useState } from 'react'
import type { FormEvent } from 'react'
import { BadgeCheck, ShieldAlert, ShieldCheck, ShieldQuestion } from 'lucide-react'
import { useNavigate, useParams } from 'react-router'
import { api } from '../api/cliente'
import { Marca } from '../componentes/Marca'
import { Boton, EstadoCarga } from '../componentes/ui'
import { formatear, useCarga } from '../utilidades'

type Verificacion = {
  codigo: string
  documento: string
  numero: string
  papel: string
  firmante: string
  fecha: string
  integro: boolean
  huella: string
}

/** Página pública: con el código impreso bajo una firma se comprueba quién firmó y si el acta cambió. */
export default function Verificar() {
  const { codigo = '' } = useParams()
  const navegar = useNavigate()
  const [texto, setTexto] = useState(codigo)
  const resultado = useCarga(
    () => (codigo ? api.get<Verificacion>(`/api/firmas/verificar/${encodeURIComponent(codigo)}/`) : Promise.resolve(null)),
    [codigo],
  )

  function buscar(evento: FormEvent) {
    evento.preventDefault()
    if (texto.trim()) navegar(`/verificar/${encodeURIComponent(texto.trim().toUpperCase())}`)
  }

  const r = resultado.datos
  return (
    <div className="escena">
      <main className="verificar">
        <Marca />
        <section className="tarjeta vidrio verificar-tarjeta">
          <h1>
            <ShieldCheck size={22} aria-hidden /> Verificar una firma
          </h1>
          <p className="tenue">Escriba el código que aparece bajo la firma en el acta.</p>
          <form className="verificar-buscar" onSubmit={buscar}>
            <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="K7QF-2M9X-PA4C" aria-label="Código de la firma" />
            <Boton type="submit" variante="primario">
              Verificar
            </Boton>
          </form>
          {codigo && <EstadoCarga cargando={resultado.cargando} error={resultado.error && 'No existe una firma con ese código.'} />}
          {r && (
            <div className={`verificar-resultado ${r.integro ? 'valida' : 'alterada'}`}>
              <div className="verificar-sello">
                {r.integro ? <BadgeCheck size={40} aria-hidden /> : <ShieldAlert size={40} aria-hidden />}
                <strong>{r.integro ? 'Firma válida' : 'El acta cambió después de firmarse'}</strong>
                <span>{r.integro ? 'El contenido del acta es el mismo que se firmó.' : 'La firma existe, pero el contenido actual no coincide con el firmado.'}</span>
              </div>
              <dl>
                <div>
                  <dt>Documento</dt>
                  <dd>
                    {r.documento} {r.numero}
                  </dd>
                </div>
                <div>
                  <dt>Firmó</dt>
                  <dd>{r.firmante}</dd>
                </div>
                <div>
                  <dt>Como</dt>
                  <dd>{r.papel}</dd>
                </div>
                <div>
                  <dt>Fecha</dt>
                  <dd>{formatear.fechaHora(r.fecha)}</dd>
                </div>
                <div className="ancho">
                  <dt>Huella del contenido (SHA-256)</dt>
                  <dd className="codigo verificar-huella">{r.huella}</dd>
                </div>
              </dl>
            </div>
          )}
          {!codigo && (
            <p className="verificar-ayuda tenue">
              <ShieldQuestion size={15} aria-hidden /> Cada firma queda sellada con la huella del contenido del acta: si alguien lo cambia, aquí se nota.
            </p>
          )}
        </section>
      </main>
    </div>
  )
}
