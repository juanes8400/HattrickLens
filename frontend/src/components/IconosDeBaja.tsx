/** Los dibujos de quien no puede jugar o juega tocado (2026-12-22, pedido del
 *  usuario). Aparte desde el 2027-01-02: los usan Bajas, Mejor once y Preparar
 *  partido. */

/** Una cruz roja dibujada y no un emoji: el emoji de la cruz no es rojo en
 *  todos los sistemas. */
export function CruzRoja() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 16 16"
      className="h-3.5 w-3.5 shrink-0"
      fill="#dc2626"
    >
      <path d="M6 1h4v5h5v4h-5v5H6v-5H1V6h5z" />
    </svg>
  );
}

/** Una tarjeta, dibujada por lo mismo que la cruz. */
export function Tarjeta({ color }: { color: "roja" | "amarilla" }) {
  return (
    <span
      aria-hidden="true"
      className="inline-block h-3.5 w-2.5 shrink-0 rounded-sm"
      style={{ background: color === "roja" ? "#dc2626" : "#facc15" }}
    />
  );
}

export function Curita() {
  return <span aria-hidden="true">🩹</span>;
}
