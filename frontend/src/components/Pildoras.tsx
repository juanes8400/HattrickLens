/** Una fila de píldoras para elegir UNA opción (2027-01-02, de la maqueta
 *  aprobada de «Preparar partido» y «Sanciones en el once»). */
export function Pildoras<T extends string>({
  etiqueta,
  opciones,
  elegida,
  onChange,
}: {
  etiqueta: string;
  opciones: { key: T; label: string; motivoApagada?: string }[];
  elegida: T;
  onChange: (v: T) => void;
}) {
  return (
    <div role="group" aria-label={etiqueta} className="flex flex-wrap gap-1.5">
      {opciones.map((o) => (
        <button
          key={o.key}
          type="button"
          onClick={() => onChange(o.key)}
          aria-pressed={elegida === o.key}
          disabled={o.motivoApagada != null}
          title={o.motivoApagada}
          className={`min-h-7 rounded-full border px-3 py-1 text-xs ${
            elegida === o.key
              ? "border-[var(--accent)] bg-[var(--accent)] font-medium text-white"
              : "border-[var(--border)] bg-[var(--surface)] enabled:hover:border-[var(--accent)] disabled:text-[var(--muted)] disabled:line-through"
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
