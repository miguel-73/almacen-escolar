/** Logo del sistema: una caja de almacén con un rótulo, dibujada a mano para no depender de imágenes. */
export function Logo({ tamano = 34 }: { tamano?: number }) {
  return (
    <svg width={tamano} height={tamano} viewBox="0 0 40 40" aria-hidden className="logo">
      <defs>
        <linearGradient id="logo-fondo" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" style={{ stopColor: 'var(--primario-claro)' }} />
          <stop offset="1" style={{ stopColor: 'var(--primario-oscuro)' }} />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="11" fill="url(#logo-fondo)" />
      <path d="M10 15.5 20 10l10 5.5v11L20 32l-10-5.5z" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinejoin="round" />
      <path d="M10 15.5 20 21l10-5.5M20 21v11" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinejoin="round" />
      <rect x="22.5" y="23" width="5" height="5" rx="1" fill="#ffd166" />
    </svg>
  )
}

export function Marca({ claro }: { claro?: boolean }) {
  return (
    <span className={`marca ${claro ? 'marca-clara' : ''}`}>
      <Logo />
      <span className="marca-texto">
        <strong>Almacén</strong>
        <span>Escolar</span>
      </span>
    </span>
  )
}
