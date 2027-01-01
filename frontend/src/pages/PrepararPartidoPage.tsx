import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { CruzRoja, Curita, Tarjeta } from "../components/IconosDeBaja";
import { Empty, ErrorState, Loading, Panel } from "../components/Panels";
import { Pildoras } from "../components/Pildoras";
import { PlayerLink } from "../components/PlayerLink";
import { dateTime, metric, parseUtc, percent } from "../hooks/useFormat";
import { useProximoPartido, useRivalScouting } from "../hooks/useTeam";
import i18n from "../i18n";
import { tx } from "../i18n/tx";
import type {
  BajaDelOnceEnviado,
  PitchZoneDuel,
  PitchZoneMethod,
  ProximoPartido,
  RivalScouting,
} from "../services/api";
import {
  decisiones,
  tono,
  type Consejo,
  type Lado,
} from "../utils/prepararPartido";

/**
 * Preparar partido, pestaña de Alineación (2027-01-02, pedido del usuario con
 * maqueta aprobada): tu próximo partido, qué lo decide y qué revisar antes de
 * que empiece.
 *
 * Los números son los mismos de la ficha del rival, que es donde está todo lo
 * demás: aquí sólo se lee lo que sirve para decidir la alineación.
 */
export function PrepararPartidoPage() {
  const { data, isLoading, isError, error } = useProximoPartido();
  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data?.match)
    return (
      <Empty>
        {tx(
          "No hay ningún partido próximo. Sincroniza para leer tu calendario.",
        )}
      </Empty>
    );
  // La clave reinicia los mandos si cambia el partido.
  return <Partido key={data.match.matchId} partido={data.match} />;
}

function Partido({ partido }: { partido: ProximoPartido }) {
  const [propio, setPropio] = useState<PitchZoneMethod>("submitted");
  const [suyo, setSuyo] = useState<PitchZoneMethod>("average");
  // Se miran los partidos de la misma clase que el que se juega, y si el rival
  // no tiene ninguno, los de la otra: lo mismo que hace su ficha.
  const [amistosos, setAmistosos] = useState(partido.isFriendly);
  const { data, isLoading, isError, error } = useRivalScouting(
    partido.rivalHtTeamId,
    false,
    false,
    !amistosos,
    amistosos,
    propio,
    suyo,
  );
  const hay = data?.clasesDisponibles;
  if (hay && !isLoading) {
    if (amistosos && !hay.friendly && hay.competitive) setAmistosos(false);
    if (!amistosos && !hay.competitive && hay.friendly) setAmistosos(true);
  }

  const enviada =
    partido.lineup != null && data?.submittedLineupAvailable !== false;
  const vistos = data?.matchesAnalysed;

  return (
    <div className="space-y-4">
      <Cabecera partido={partido} />

      <section className="space-y-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="space-y-1.5">
          <div className="text-xs text-[var(--muted)]">{tx("Lo mío")}</div>
          <Pildoras
            etiqueta={tx("Lo mío")}
            opciones={[
              {
                key: "submitted",
                label: tx("Alineación enviada"),
                motivoApagada: enviada
                  ? undefined
                  : tx("Todavía no has enviado la alineación de este partido."),
              },
              { key: "last", label: tx("Último partido") },
              { key: "average", label: tx("Promedio") },
            ]}
            // Sin alineación enviada el servidor usa el promedio: se marca lo
            // que de verdad se está viendo.
            elegida={propio === "submitted" && !enviada ? "average" : propio}
            onChange={setPropio}
          />
        </div>
        <div className="space-y-1.5">
          <div className="text-xs text-[var(--muted)]">
            {tx("Lo del rival")}
          </div>
          <Pildoras
            etiqueta={tx("Lo del rival")}
            opciones={[
              { key: "last", label: tx("Último partido") },
              {
                key: "average",
                label: vistos
                  ? tx("Promedio de {{v0}}", { v0: vistos })
                  : tx("Promedio"),
              },
            ]}
            elegida={suyo}
            onChange={setSuyo}
          />
        </div>
      </section>

      {isLoading ? (
        <div className="space-y-4" role="status" aria-busy="true">
          <p className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 py-3 text-sm">
            <b>{tx("Estudiando al rival…")}</b>{" "}
            <span className="text-[var(--muted)]">
              {tx(
                "Se le está pidiendo a Hattrick su plantilla y sus últimos partidos. Suele tardar unos segundos: no son datos que estén guardados aquí.",
              )}
            </span>
          </p>
          <Loading />
        </div>
      ) : isError ? (
        <ErrorState error={error} />
      ) : (
        data && <Cruce data={data} />
      )}

      <AntesDeQueEmpiece partido={partido} marcaje={data?.manMarking ?? null} />
    </div>
  );
}

function Cabecera({ partido }: { partido: ProximoPartido }) {
  const dia = parseUtc(partido.playedAt).toLocaleDateString(i18n.language, {
    weekday: "long",
  });
  const datos = [
    `${dia.charAt(0).toUpperCase()}${dia.slice(1)} ${dateTime(partido.playedAt)}`,
    partido.competition,
    partido.isHome ? tx("En casa") : tx("De visitante"),
    partido.weather?.label,
  ];
  const once = partido.lineup;
  return (
    <section className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-4">
      <p className="text-xs text-[var(--muted)]">
        {datos.filter(Boolean).join(" · ")}
      </p>
      <h2 className="my-1 text-lg font-semibold">
        {partido.homeName} – {partido.awayName}
      </h2>
      {once || partido.ordersGiven ? (
        <p className="text-xs text-[var(--positive)]">
          ✓{" "}
          {[tx("Alineación enviada"), once?.formation, once?.tactic]
            .filter(Boolean)
            .join(" · ")}
        </p>
      ) : (
        <p className="text-xs text-[var(--warning)]">
          {tx("Alineación sin enviar en la última sincronización.")}
        </p>
      )}
    </section>
  );
}

const ATACA: Record<Lado, string> = {
  left: tx("Atácalo por tu izquierda"),
  central: tx("Atácalo por el centro"),
  right: tx("Atácalo por tu derecha"),
};
const CUIDA: Record<Lado, string> = {
  left: tx("Cuida tu izquierda atrás"),
  central: tx("Cuida tu centro atrás"),
  right: tx("Cuida tu derecha atrás"),
};
// Ya cruzados: lo que el rival pone enfrente de cada lado tuyo.
const SU_DEFENSA: Record<Lado, string> = {
  left: tx("Su defensa derecha"),
  central: tx("Su defensa central"),
  right: tx("Su defensa izquierda"),
};
const SU_ATAQUE: Record<Lado, string> = {
  left: tx("Su ataque derecho"),
  central: tx("Su ataque central"),
  right: tx("Su ataque izquierdo"),
};
const TU_LADO: Record<Lado, string> = {
  left: tx("Izquierda"),
  central: tx("Centro"),
  right: tx("Derecha"),
};

const COLOR = {
  bien: "text-[var(--positive)]",
  mal: "text-[var(--danger)]",
  parejo: "",
} as const;

function Porcentaje({ duelo }: { duelo: PitchZoneDuel }) {
  return (
    <b className={`tabular-nums ${COLOR[tono(duelo.ownPct)]}`}>
      {percent(duelo.ownPct * 100)}
    </b>
  );
}

const contra = (d: PitchZoneDuel) =>
  tx("{{v0}} contra {{v1}}", {
    v0: metric(d.ownValue),
    v1: metric(d.rivalValue),
  });

function Cruce({ data }: { data: RivalScouting }) {
  const d = decisiones(data);
  const tacticas = data.tacticHistory;
  if (!d)
    return (
      <Panel title={tx("Lo que decide este partido")}>
        <Empty>
          {tx(
            "Falta alguno de los dos lados con partidos y datos de sector, sin eso no hay duelo honesto que mostrar.",
          )}
        </Empty>
      </Panel>
    );

  const motivo = (c: Consejo, conVeces: (n: number, de: number) => string) =>
    c.veces ? conVeces(c.veces.n, c.veces.de) : contra(c.duelo);

  return (
    <>
      <Panel title={tx("Lo que decide este partido")}>
        <ul className="divide-y divide-[var(--border)]">
          <Linea
            titulo={ATACA[d.ataca.lado]}
            detalle={motivo(d.ataca, (n, de) =>
              tx("{{v0}} fue la más floja en {{v1}} de {{v2}}", {
                v0: SU_DEFENSA[d.ataca.lado],
                v1: n,
                v2: de,
              }),
            )}
            dato={<Porcentaje duelo={d.ataca.duelo} />}
          />
          <Linea
            titulo={CUIDA[d.cuida.lado]}
            detalle={motivo(d.cuida, (n, de) =>
              tx("{{v0}} fue su lado fuerte en {{v1}} de {{v2}}", {
                v0: SU_ATAQUE[d.cuida.lado],
                v1: n,
                v2: de,
              }),
            )}
            dato={<Porcentaje duelo={d.cuida.duelo} />}
          />
          <Linea
            titulo={
              d.medio.ownValue === d.medio.rivalValue
                ? tx("Mediocampo igualado")
                : d.medio.ownValue < d.medio.rivalValue
                  ? tx("Mediocampo por debajo")
                  : tx("Mediocampo por encima")
            }
            detalle={contra(d.medio)}
            dato={<Porcentaje duelo={d.medio} />}
          />
          <Linea
            titulo={
              d.contraataque
                ? tx("Contraataque: posible")
                : tx("Contraataque: no te sirve")
            }
            detalle={
              d.contraataque
                ? tx("Tienes menos mediocampo, que es lo que exige")
                : tx("Sólo funciona con menos mediocampo que el rival")
            }
            dato={
              <b
                className={d.contraataque ? COLOR.bien : "text-[var(--muted)]"}
              >
                {d.contraataque ? tx("Sí") : tx("No")}
              </b>
            }
          />
          {tacticas && tacticas.tactics.length > 0 && (
            <Linea
              titulo={tx("Su táctica habitual")}
              detalle={tacticas.tactics
                .map((t) =>
                  tx("{{v0}} {{v1}} de {{v2}}", {
                    v0: t.label,
                    v1: t.count,
                    v2: tacticas.matchesAnalysed,
                  }),
                )
                .join(" · ")}
            />
          )}
        </ul>
      </Panel>

      <Panel title={tx("Zona por zona")}>
        <div className="space-y-4 p-4">
          <Zonas
            titulo={tx("Tu ataque")}
            duelos={data.pitchZoneDuels ?? []}
            mitad="rival"
            suyo={SU_DEFENSA}
          />
          <div>
            <div className="text-xs text-[var(--muted)]">
              {tx("Mediocampo")}
            </div>
            <Duelo
              duelo={d.medio}
              tuyo={tx("Tu mediocampo")}
              suyo={tx("Su mediocampo")}
            />
          </div>
          <Zonas
            titulo={tx("Tu defensa")}
            duelos={data.pitchZoneDuels ?? []}
            mitad="own"
            suyo={SU_ATAQUE}
          />
        </div>
      </Panel>
    </>
  );
}

function Linea({
  titulo,
  detalle,
  dato,
}: {
  titulo: string;
  detalle: string;
  dato?: ReactNode;
}) {
  return (
    <li className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm">
      <span className="min-w-0">
        <b>{titulo}</b>
        <span className="block text-xs text-[var(--muted)]">{detalle}</span>
      </span>
      {dato}
    </li>
  );
}

function Zonas({
  titulo,
  duelos,
  mitad,
  suyo,
}: {
  titulo: string;
  duelos: PitchZoneDuel[];
  mitad: PitchZoneDuel["half"];
  suyo: Record<Lado, string>;
}) {
  return (
    <div>
      <div className="text-xs text-[var(--muted)]">{titulo}</div>
      {(["left", "central", "right"] as const).map((lado) => {
        const duelo = duelos.find((d) => d.half === mitad && d.zone === lado);
        return (
          duelo && (
            <Duelo
              key={lado}
              duelo={duelo}
              tuyo={TU_LADO[lado]}
              suyo={suyo[lado]}
            />
          )
        );
      })}
    </div>
  );
}

function Duelo({
  duelo,
  tuyo,
  suyo,
}: {
  duelo: PitchZoneDuel;
  tuyo: string;
  suyo: string;
}) {
  return (
    <div className="border-t border-[var(--border)] py-2 text-sm">
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
        <span>
          {tuyo}
          <span className="block text-xs tabular-nums text-[var(--muted)]">
            {metric(duelo.ownValue)}
          </span>
        </span>
        <Porcentaje duelo={duelo} />
        <span className="text-right">
          {suyo}
          <span className="block text-xs tabular-nums text-[var(--muted)]">
            {metric(duelo.rivalValue)}
          </span>
        </span>
      </div>
      <div
        aria-hidden="true"
        className="mt-1.5 h-2 overflow-hidden rounded-full bg-[color-mix(in_srgb,var(--danger)_35%,transparent)]"
      >
        <div
          className="h-full bg-[var(--accent)]"
          style={{ width: `${duelo.ownPct * 100}%` }}
        />
      </div>
    </div>
  );
}

function AntesDeQueEmpiece({
  partido,
  marcaje,
}: {
  partido: ProximoPartido;
  marcaje: RivalScouting["manMarking"];
}) {
  const bajas = partido.lineup?.absences ?? [];
  return (
    <Panel title={tx("Antes de que empiece")}>
      <ul className="divide-y divide-[var(--border)]">
        {bajas.map((b) => (
          <Revisar
            key={`${b.kind}-${b.htPlayerId}`}
            dato={
              b.kind === "bruised" ? (
                <span className="text-[var(--muted)]">{tx("Puede jugar")}</span>
              ) : (
                <span className="text-[var(--danger)]">{tx("Cámbialo")}</span>
              )
            }
          >
            <Baja b={b} />
          </Revisar>
        ))}
        {partido.lineup && bajas.length === 0 && (
          <Revisar>{tx("Nadie de tu once está de baja.")}</Revisar>
        )}
        <Revisar
          dato={
            <Link
              to={`/rivals/${partido.rivalHtTeamId}`}
              className="text-[var(--accent)] hover:underline"
            >
              {tx("Ver ficha del rival ›")}
            </Link>
          }
        >
          {marcaje
            ? tx("Marcaje al hombre a {{v0}}", { v0: marcaje.targetName })
            : partido.rivalName}
        </Revisar>
      </ul>
    </Panel>
  );
}

function Revisar({
  children,
  dato,
}: {
  children: ReactNode;
  dato?: ReactNode;
}) {
  return (
    <li className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm">
      <span className="min-w-0">{children}</span>
      {dato && <span className="shrink-0 text-right">{dato}</span>}
    </li>
  );
}

function Baja({ b }: { b: BajaDelOnceEnviado }) {
  return (
    <span className="flex flex-wrap items-center gap-x-2">
      {b.kind === "suspended" ? (
        <Tarjeta color="roja" />
      ) : b.kind === "injured" ? (
        <CruzRoja />
      ) : (
        <Curita />
      )}
      <PlayerLink htPlayerId={b.htPlayerId} name={b.name} />
      <span>
        {b.kind === "suspended"
          ? tx("está en tu once y sancionado")
          : b.kind === "injured"
            ? tx("está en tu once y lesionado")
            : tx("está magullado")}
      </span>
    </span>
  );
}
