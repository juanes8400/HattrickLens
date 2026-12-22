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
    render: (b) =>
      b.weeks >= 1 ? (
        <span className="text-[var(--danger)]">{estado(b)}</span>
      ) : (
        estado(b)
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
