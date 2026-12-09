/** Dimensión económica (2026-12-09): una fila por jugador con lo que
 *  recuperarías vendiéndolo hoy frente a lo que lleva costado. La barra va
 *  de la venta parecida más barata a la más cara, ya sin comisión; el punto
 *  es la media. La raya del 100 % es el equilibrio. */
import { useNavigate } from "react-router-dom";
import { tx } from "../../i18n/tx";
import { compact, decimal, number } from "../../hooks/useFormat";
import type { ClasesDeJugador, JugadorDeClases } from "../../services/api";
import { GRUPOS_ECONOMICOS } from "./clasificaciones";
import type { Grupo } from "./colores";
import { ListaDeGrupos } from "./comun";

const W = 1000;
const FILA = 30;
const ARRIBA = 14;
const ABAJO = 48;
const IZQUIERDA = 330;
const DERECHA = 24;

/** Las marcas del eje, en parte de lo invertido. */
const MARCAS = [0.05, 0.1, 0.25, 0.5, 0.75, 1, 2, 3, 5, 10];

export function Economica({ datos }: { datos: ClasesDeJugador }) {
  const navigate = useNavigate();
  const corte = datos.economicNearShare;
  const moneda = datos.currency;
  const dinero = (v: number) => `${number(v)} ${moneda}`.trim();
  const grupos: Grupo[] = GRUPOS_ECONOMICOS.map((g) => ({
    clave: g.clave,
    nombre: g.nombre(),
    color: g.color,
    jugadores: [],
  }));
  const color = Object.fromEntries(grupos.map((g) => [g.clave, g.color]));

  const parte = (j: JugadorDeClases, v: number | null) =>
    v == null || !j.economia.cost ? null : v / j.economia.cost;
  const filas = datos.players
    .filter((j) => j.economica !== "sin_precio")
    .sort(
      (a, b) =>
        (parte(b, b.economia.netMean) ?? 0) -
        (parte(a, a.economia.netMean) ?? 0),
    );
  for (const j of filas)
    grupos.find((g) => g.clave === j.economica)?.jugadores.push(j);
  const sinPrecio = datos.players.filter((j) => j.economica === "sin_precio");
  grupos[grupos.length - 1]!.jugadores.push(...sinPrecio);

  if (filas.length === 0) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-[var(--muted)]">
          {tx(
            "Todavía no hay ventas parecidas para ninguno de tus jugadores: sin ellas no hay con qué comparar lo que llevan costado.",
          )}
        </p>
        <ListaDeGrupos grupos={grupos} />
      </div>
    );
  }

  // El eje es logarítmico: «la mitad» y «el doble» quedan a la misma
  // distancia del equilibrio. Siempre enseña el corte y el equilibrio.
  const partes = filas.flatMap((j) =>
    [parte(j, j.economia.netMin), parte(j, j.economia.netMax)].filter(
      (v): v is number => v != null && v > 0,
    ),
  );
  const lo = Math.min(...partes, corte) * 0.85;
  const hi = Math.max(...partes, 1) * 1.15;
  const H = ARRIBA + FILA * filas.length + ABAJO;
  const X = (r: number) =>
    IZQUIERDA +
    ((Math.log10(r) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo))) *
      (W - IZQUIERDA - DERECHA);
  const fondo = ARRIBA + FILA * filas.length;
  const rotulo = (r: number) =>
    r === 1 ? tx("lo invertido") : `${number(Math.round(r * 100))} %`;

  return (
    <div className="space-y-4">
      <p className="text-sm text-[var(--muted)]">
        {tx(
          "Cuánto recuperarías vendiéndolo hoy frente a lo que lleva costado (compra o ascenso, sueldos, intentos de venta). La barra va de la venta parecida más barata a la más cara, ya sin la comisión del agente; el punto es la media. Si ni la más cara llega al equilibrio, recuperar al menos el {{pct}} % con la media es estar cerca.",
          { pct: number(Math.round(corte * 100)) },
        )}
      </p>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="h-auto w-full"
        role="img"
        aria-label={tx(
          "Precio de venta neto de cada jugador frente a lo que lleva costado",
        )}
      >
        <rect
          x={X(1)}
          y={ARRIBA}
          width={W - DERECHA - X(1)}
          height={fondo - ARRIBA}
          fill={color.gana}
          opacity={0.06}
        />
        <rect
          x={IZQUIERDA}
          y={ARRIBA}
          width={X(1) - IZQUIERDA}
          height={fondo - ARRIBA}
          fill={color.lejos}
          opacity={0.05}
        />
        {MARCAS.filter((r) => r >= lo && r <= hi).map((r) => (
          <g key={r}>
            <line
              x1={X(r)}
              x2={X(r)}
              y1={ARRIBA}
              y2={fondo}
              stroke={r === 1 ? "var(--muted)" : "var(--border)"}
              strokeWidth={r === 1 ? 1.5 : 1}
              strokeDasharray={r === corte ? "5 4" : undefined}
            />
            <text
              x={X(r)}
              y={fondo + 18}
              textAnchor="middle"
              fontSize={11}
              fill="var(--muted)"
            >
              {rotulo(r)}
            </text>
          </g>
        ))}
        <text
          x={(IZQUIERDA + W - DERECHA) / 2}
          y={H - 8}
          textAnchor="middle"
          fontSize={12}
          fill="var(--muted)"
        >
          {tx("Precio de venta neto ÷ costo hasta ahora (escala logarítmica)")}
        </text>
        {filas.map((j, i) => {
          const e = j.economia;
          const y = ARRIBA + FILA * i + FILA / 2;
          const a = parte(j, e.netMin)!;
          const b = parte(j, e.netMax)!;
          const m = parte(j, e.netMean)!;
          const c = color[j.economica];
          const ir = (ev: React.MouseEvent) => {
            if (ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey)
              return;
            ev.preventDefault();
            navigate(`/players/${j.htPlayerId}`);
          };
          return (
            <a
              key={j.htPlayerId}
              href={`/players/${j.htPlayerId}`}
              className="group cursor-pointer"
              onClick={ir}
            >
              <title>
                {`${j.name} · ${tx("Costo hasta ahora")} ${dinero(e.cost!)} · ${dinero(e.netMin!)} – ${dinero(e.netMax!)} · ${tx("media")} ${dinero(e.netMean!)} (${decimal(m * 100)} %)`}
              </title>
              <text
                x={8}
                y={y + 4}
                fontSize={12.5}
                fill="var(--text)"
                className="underline decoration-[var(--border)] underline-offset-2 group-hover:fill-[var(--accent)]"
              >
                {j.name.length > 26 ? `${j.name.slice(0, 25)}…` : j.name}
              </text>
              <text
                x={IZQUIERDA - 12}
                y={y + 4}
                textAnchor="end"
                fontSize={11}
                fill="var(--muted)"
              >
                {`${compact(e.cost!)} · ${tx("{{n}} v.", { n: e.sales })}`}
              </text>
              {b > a && (
                <line
                  x1={X(a)}
                  x2={X(b)}
                  y1={y}
                  y2={y}
                  stroke={c}
                  strokeWidth={7}
                  strokeLinecap="round"
                  strokeOpacity={0.4}
                />
              )}
              <circle
                cx={X(m)}
                cy={y}
                r={6}
                fill={c}
                stroke="var(--surface)"
                strokeWidth={2}
              />
            </a>
          );
        })}
      </svg>
      <p className="text-xs text-[var(--muted)]">
        {tx(
          "«v.» son las ventas parecidas detrás de cada fila. Con una sola no hay barra: la más barata y la más cara son la misma.",
        )}
      </p>
      <ListaDeGrupos
        grupos={grupos}
        detalle={(j) => {
          const m = parte(j, j.economia.netMean);
          return m == null ? "" : `${decimal(m * 100)} %`;
        }}
      />
    </div>
  );
}
