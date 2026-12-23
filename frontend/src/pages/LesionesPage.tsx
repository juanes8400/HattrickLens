import { DataTable, type Column } from "../components/DataTable";
import { Empty, ErrorState, Loading, Panel } from "../components/Panels";
import { PlayerLink } from "../components/PlayerLink";
import { date } from "../hooks/useFormat";
import { useLesiones } from "../hooks/useTeam";
import { tx } from "../i18n/tx";
import type { Amonestado } from "../services/api";
import {
  desde,
  estado,
  filas,
  fuera,
  ordenFuera,
  type Fila,
} from "./lesionesTexto";

/**
 * La pestaña Bajas de Jugadores (2026-12-21, pedido del usuario): quién de la
 * plantilla está lesionado, magullado o sancionado ahora, y quién está a una
 * amarilla de la sanción (2026-12-22). Sin historial y sin cifras arriba: el
 * usuario sólo quiere los actuales.
 *
 * Las semanas son las que prevé Hattrick en la última lectura y las tarjetas
 * las que cuenta Hattrick; aquí no se estima nada. El título lo pone el
 * módulo.
 */
export function LesionesPage() {
  const { data, isLoading, isError, error } = useLesiones();
  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data || data.readings === 0)
    return (
      <Empty>{tx("Sincroniza para ver las bajas de tu plantilla.")}</Empty>
    );

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Panel
          title={tx("De baja ahora")}
          meta={tx("lectura del {{v0}}", { v0: date(data.lastReadingAt) })}
        >
          <DataTable
            rows={filas(data)}
            columns={COLUMNAS}
            rowKey={(f) => `${f.tipo}-${f.htPlayerId}`}
            initialSort="fuera"
            emptyMessage={tx("Nadie está lesionado, magullado ni sancionado.")}
          />
        </Panel>
        <p className="px-1 text-xs leading-relaxed text-[var(--muted)]">
          {tx(
            "Semanas que prevé Hattrick en la última sincronización. Magullado: puede jugar. Sancionado: no juega el próximo partido.",
          )}
          {!data.cardsRead &&
            ` ${tx("Las sanciones se ven desde la próxima sincronización.")}`}
        </p>
      </div>

      {data.cardsRead && (
        <Panel title={tx("A una amarilla de la sanción")}>
          <DataTable
            rows={data.oneYellowAway}
            columns={COLUMNAS_AMARILLAS}
            rowKey={(a) => String(a.htPlayerId)}
            initialSort="name"
            initialDescending={false}
            emptyMessage={tx("Nadie lleva dos amarillas.")}
          />
        </Panel>
      )}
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

/** Una tarjeta, dibujada por lo mismo que la cruz. */
function Tarjeta({ color }: { color: "roja" | "amarilla" }) {
  return (
    <span
      aria-hidden="true"
      className="inline-block h-3.5 w-2.5 shrink-0 rounded-sm"
      style={{ background: color === "roja" ? "#dc2626" : "#facc15" }}
    />
  );
}

function Estado({ f }: { f: Fila }) {
  // La cruz roja y la curita (2026-12-22, pedido del usuario), delante del
  // texto, que se queda: el dibujo solo no dice lo mismo a todo el mundo.
  if (f.tipo === "sancion")
    return (
      <span className="inline-flex items-center gap-1.5 text-[var(--danger)]">
        <Tarjeta color="roja" />
        {estado(f)}
      </span>
    );
  if (f.weeks >= 1)
    return (
      <span className="inline-flex items-center gap-1.5 text-[var(--danger)]">
        <CruzRoja />
        {estado(f)}
      </span>
    );
  return (
    <span className="inline-flex items-center gap-1.5">
      <span aria-hidden="true">🩹</span>
      {estado(f)}
    </span>
  );
}

const COLUMNAS: Column<Fila>[] = [
  {
    key: "name",
    header: tx("Jugador"),
    align: "left",
    value: (f) => f.name,
    render: (f) => <PlayerLink htPlayerId={f.htPlayerId} name={f.name} />,
  },
  {
    key: "estado",
    header: tx("Estado"),
    align: "left",
    value: estado,
    render: (f) => <Estado f={f} />,
  },
  {
    key: "fuera",
    header: tx("Fuera"),
    value: fuera,
    sortValue: ordenFuera,
  },
  {
    key: "since",
    header: tx("Desde"),
    align: "left",
    value: desde,
    sortValue: (f) => f.since,
  },
];

const COLUMNAS_AMARILLAS: Column<Amonestado>[] = [
  {
    key: "name",
    header: tx("Jugador"),
    align: "left",
    value: (a) => a.name,
    render: (a) => <PlayerLink htPlayerId={a.htPlayerId} name={a.name} />,
  },
  {
    key: "cards",
    header: tx("Tarjetas"),
    align: "left",
    value: (a) => a.cards,
    render: () => (
      <span className="inline-flex items-center gap-1">
        <Tarjeta color="amarilla" />
        <Tarjeta color="amarilla" />
        <span className="ml-1">{tx("2 amarillas")}</span>
      </span>
    ),
  },
];
