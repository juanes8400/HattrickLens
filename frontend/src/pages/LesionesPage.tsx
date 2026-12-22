import { DataTable, type Column } from "../components/DataTable";
import { Empty, ErrorState, Loading, Panel } from "../components/Panels";
import { PlayerLink } from "../components/PlayerLink";
import { date } from "../hooks/useFormat";
import { useLesiones } from "../hooks/useTeam";
import { tx } from "../i18n/tx";
import type { BajaActual } from "../services/api";
import { desde, estado, semanas } from "./lesionesTexto";

/**
 * La pestaña Lesiones de Jugadores (2026-12-21, pedido del usuario): quién
 * de la plantilla está de baja ahora. Sin historial y sin cifras arriba: el
 * usuario sólo quiere los actuales.
 *
 * Las semanas son las que prevé Hattrick en la última lectura; aquí no se
 * estima cuándo vuelve. El título lo pone el módulo.
 */
export function LesionesPage() {
  const { data, isLoading, isError, error } = useLesiones();
  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data || data.readings === 0)
    return (
      <Empty>{tx("Sincroniza para ver las lesiones de tu plantilla.")}</Empty>
    );

  return (
    <div className="space-y-2">
      <Panel
        title={tx("De baja ahora")}
        meta={tx("lectura del {{v0}}", { v0: date(data.lastReadingAt) })}
      >
        <DataTable
          rows={data.injuries}
          columns={COLUMNAS}
          rowKey={(b) => String(b.htPlayerId)}
          initialSort="weeks"
          emptyMessage={tx("Nadie está lesionado ni magullado.")}
        />
      </Panel>
      <p className="px-1 text-xs leading-relaxed text-[var(--muted)]">
        {tx(
          "Semanas que prevé Hattrick en la última sincronización. Magullado: puede jugar.",
        )}
      </p>
    </div>
  );
}

/** Una cruz roja dibujada y no un emoji: el emoji de la cruz no es rojo en
 *  todos los sistemas. */
function CruzRoja() {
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

const COLUMNAS: Column<BajaActual>[] = [
  {
    key: "name",
    header: tx("Jugador"),
    align: "left",
    value: (b) => b.name,
    render: (b) => <PlayerLink htPlayerId={b.htPlayerId} name={b.name} />,
  },
  {
    key: "estado",
    header: tx("Estado"),
    align: "left",
    value: estado,
    // La cruz roja y la curita (2026-12-22, pedido del usuario), delante del
    // texto, que se queda: el dibujo solo no dice lo mismo a todo el mundo.
    render: (b) =>
      b.weeks >= 1 ? (
        <span className="inline-flex items-center gap-1.5 text-[var(--danger)]">
          <CruzRoja />
          {estado(b)}
        </span>
      ) : (
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true">🩹</span>
          {estado(b)}
        </span>
      ),
  },
  {
    key: "weeks",
    header: tx("Semanas previstas"),
    value: (b) => b.weeks,
    render: semanas,
  },
  {
    key: "since",
    header: tx("Desde"),
    align: "left",
    value: desde,
    sortValue: (b) => b.since,
  },
];
