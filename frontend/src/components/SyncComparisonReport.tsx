import clsx from "clsx";
import { dateTime, money, number } from "../hooks/useFormat";
import type {
  EquilibriumCrossing,
  NationalMatchAppearance,
  ValueMove,
} from "../services/api";
import { TextoConEquilibrio } from "./PrecioDeEquilibrio";
import { Empty, Panel } from "./Panels";
import { PlayerLink } from "./PlayerLink";
import type { ClubComparisonChange } from "../services/api";

import { tx } from "../i18n/tx";
const ECONOMY_KEYS = [
  "cash",
  "income_sum",
  "costs_sum",
  "fan_club_size",
  "supporters_popularity",
];

function signed(value: number | null): string {
  if (value == null) return "-";
  if (value === 0) return "0";
  return `${value > 0 ? "+" : ""}${number(value)}`;
}

function EconomyCard({ change }: { change: ClubComparisonChange }) {
  return (
    <section
      className={clsx(
        "rounded-lg border p-4",
        change.isGood === true &&
          "border-[color-mix(in_srgb,var(--positive)_40%,transparent)] bg-[color-mix(in_srgb,var(--positive)_5%,transparent)]",
        change.isGood === false &&
          "border-[color-mix(in_srgb,var(--danger)_40%,transparent)] bg-[color-mix(in_srgb,var(--danger)_5%,transparent)]",
        change.isGood == null && "border-[var(--border)] bg-[var(--bg)]",
      )}
    >
      <div className="text-xs text-[var(--muted)]">{change.label}</div>
      <div className="mt-2 text-lg font-semibold tabular-nums">
        {change.currentDisplay ?? "-"}
      </div>
      <div className="mt-1 flex items-center justify-between gap-2 text-xs">
        <span className="text-[var(--muted)]">
          {tx("antes:")} {change.beforeDisplay ?? "-"}
        </span>
        {change.changed && change.delta != null && (
          <span
            className={clsx(
              "font-semibold tabular-nums",
              change.isGood === true && "text-[var(--positive)]",
              change.isGood === false && "text-[var(--danger)]",
              change.isGood == null && "text-[var(--muted)]",
            )}
          >
            {change.isGood === true && "▲ "}
            {change.isGood === false && "▼ "}
            {signed(change.delta)}
          </span>
        )}
      </div>
    </section>
  );
}

/** Punto 3 pedido 2026-08-10: la economía debe verse mucho más arriba de la
 * página y en colores, verde cuando sube algo bueno (caja, ingresos,
 * socios, afición), rojo cuando sube algo malo (gastos). */
export function EconomySection({
  changes,
}: {
  changes: ClubComparisonChange[];
}) {
  const items = ECONOMY_KEYS.map((key) =>
    changes.find((c) => c.key === key),
  ).filter((c): c is ClubComparisonChange => c != null);
  if (items.length === 0) return null;
  return (
    <Panel
      title={tx("Economía")}
      meta={tx("antes → ahora, cierre semanal contra cierre semanal")}
    >
      <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-5">
        {items.map((change) => (
          <EconomyCard key={change.key} change={change} />
        ))}
      </div>
    </Panel>
  );
}

/** Lo que queda del comparativo de club una vez la economía se sube a su
 * propia sección: sólo espíritu del equipo y confianza. */
/** Lo que trae el entrenamiento: qué se entrena, con qué intensidad y cuánta
 *  resistencia. Panel propio desde 2026-08-22, reportado por el usuario: había
 *  cambiado el tipo de entrenamiento y no aparecía en Cambios por ninguna
 *  parte. Y no cabe en "Moral del equipo": el tipo de entrenamiento no es un
 *  estado de ánimo. */
const TRAINING_KEYS = ["training_type", "training_level", "stamina_part"];

function TarjetasDeCambio({ items }: { items: ClubComparisonChange[] }) {
  return (
    <div className="grid gap-3 p-4 md:grid-cols-2">
      {items.map((change) => (
        <section
          key={change.key}
          className={clsx(
            "rounded-lg border p-4",
            change.changed
              ? "border-[var(--accent)] bg-[var(--accent-soft)]"
              : "border-[var(--border)] bg-[var(--bg)]",
          )}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs text-[var(--muted)]">{change.label}</span>
            <span
              className={clsx(
                "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide",
                change.changed
                  ? "bg-[var(--accent)] text-white"
                  : "bg-[var(--surface-2)] text-[var(--muted)]",
              )}
            >
              {change.changed ? tx("Cambió") : tx("Igual")}
            </span>
          </div>
          <div className="mt-4 grid grid-cols-[1fr_auto_1fr] items-center gap-3">
            <div>
              <div className="text-[10px] uppercase tracking-wide text-[var(--muted)]">
                {tx("Antes")}
              </div>
              <div className="mt-1 text-sm font-medium">
                {change.beforeDisplay ?? "-"}
              </div>
            </div>
            <span aria-hidden className="text-[var(--muted)]">
              →
            </span>
            <div className="text-right">
              <div className="text-[10px] uppercase tracking-wide text-[var(--muted)]">
                {tx("Ahora")}
              </div>
              <div className="mt-1 text-sm font-semibold">
                {change.currentDisplay ?? "-"}
              </div>
            </div>
          </div>
        </section>
      ))}
    </div>
  );
}

export function TrainingSection({
  changes,
}: {
  changes: ClubComparisonChange[];
}) {
  const items = TRAINING_KEYS.map((key) =>
    changes.find((c) => c.key === key),
  ).filter((c): c is ClubComparisonChange => c !== undefined);
  return (
    <Panel
      title={tx("Entrenamiento")}
      meta={tx("qué se entrena y con cuánta intensidad")}
    >
      {items.length === 0 ? (
        <Empty>
          {tx("Aún no hay dos semanas de entrenamiento que comparar.")}
        </Empty>
      ) : (
        <TarjetasDeCambio items={items} />
      )}
    </Panel>
  );
}

export function ClubMoraleSection({
  changes,
}: {
  changes: ClubComparisonChange[];
}) {
  const items = changes.filter(
    (c) => !ECONOMY_KEYS.includes(c.key) && !TRAINING_KEYS.includes(c.key),
  );
  return (
    <Panel
      title={tx("Moral del equipo")}
      meta={tx("espíritu y confianza, cierre semanal contra cierre semanal")}
    >
      {items.length === 0 ? (
        <Empty>
          {tx("Aún no hay dos estados del club que se puedan comparar.")}
        </Empty>
      ) : (
        <TarjetasDeCambio items={items} />
      )}
    </Panel>
  );
}

/** Quién jugó con su selección y cuántos minutos.
 *
 * Esos partidos no están en el archivo de ningún club, así que no aparecían
 * por ningún lado: un jugador se iba el martes, volvía con un partido más de
 * experiencia, y en Cambios no se veía nada.
 */
/** Los cuatro grupos de movimientos, en el orden en que se leen.
 *
 *  VAN SEPARADOS A PROPOSITO, y es la decisión que sostiene todo el apartado:
 *  un jugador que cumplió años se compara desde ese día con OTRA gente, así
 *  que su cifra se movió sin que el mercado hiciera nada. El proyecto ya
 *  decidió el 2026-10-26 que esos dos tramos no se unen ni en la gráfica.
 *
 *  EL PORCENTAJE SÍ SE ENSEÑA EN LOS CUATRO CASOS QUE LO TIENEN (2026-11-07,
 *  pedido del usuario: «quiero que se notifique el cambio en % de valoración
 *  así haya habido cambio de edad y lo otro»). Lo había hecho sin él en el
 *  grupo de «otra gente» y se lo discutí; lo reafirmó, y tiene su razón: el
 *  número que ve en Valor de Plantilla cambió de verdad, y el total de su
 *  plantilla con él. Callar la cifra no la hacía desaparecer, sólo obligaba a
 *  calcularla a mano.
 *
 *  Lo que sigue separado es el SIGNIFICADO, que es lo que de verdad había que
 *  no mezclar: el grupo y su nota dicen que esa subida no la hizo el mercado.
 */
const GRUPOS_DE_VALOR: {
  clase: ValueMove["kind"];
  titulo: string;
  nota: string;
}[] = [
  {
    clase: "movimiento",
    titulo: "Se movieron",
    nota: "mismo jugador, misma gente con la que se le compara",
  },
  {
    clase: "estreno",
    titulo: "Estrenaron valor",
    nota: "antes no había ventas cerradas bastantes para dar un número",
  },
  {
    clase: "otra gente",
    titulo: "Ahora se les compara con otra gente",
    nota: "cumplieron años o les subió una habilidad, así que Hattrick los compara con otros: la cifra cambió de verdad, pero el mercado no la movió",
  },
  {
    clase: "perdido",
    titulo: "Se quedaron sin número",
    nota: "no valen menos; dejamos de saber lo que valen",
  },
];

function FilaDeValor({ mv }: { mv: ValueMove }) {
  return (
    <li className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 px-3 py-1.5 text-sm">
      <span className="font-medium">
        <PlayerLink htPlayerId={mv.htPlayerId} name={mv.name} />
      </span>
      {/* EL PORCENTAJE PRIMERO cuando lo hay: es lo que decide si esta línea
          merece atención hoy. El dinero va detrás, que es el detalle de
          cuánto. */}
      {mv.percent != null && (
        <span
          className={clsx(
            "font-semibold tabular-nums",
            mv.percent > 0 ? "text-[var(--positive)]" : "text-[var(--danger)]",
          )}
        >
          {mv.percent > 0 ? "+" : ""}
          {number(mv.percent)}%
        </span>
      )}
      <span className="text-xs tabular-nums text-[var(--muted)]">
        {mv.before != null && mv.after != null
          ? `${money(mv.before, mv.currency)} → ${money(mv.after, mv.currency)}`
          : mv.after != null
            ? money(mv.after, mv.currency)
            : mv.before != null
              ? tx("tenía {{v0}}", { v0: money(mv.before, mv.currency) })
              : ""}
      </span>
      {/* CON CUANTAS VENTAS. Un movimiento apoyado en dos ventas cerradas y
          otro apoyado en diez no merecen la misma confianza, y la cifra sola
          no lo dice. */}
      <span className="text-xs text-[var(--muted)]">
        {tx("({{v0}} → {{v1}} ventas)", {
          v0: number(mv.nBefore),
          v1: number(mv.nAfter),
        })}
      </span>
    </li>
  );
}

/** Qué valores se movieron desde la última vez que entraste.
 *
 *  2026-11-07, pedido del usuario: «advertir qué movimientos de valor de los
 *  jugadores ocurrieron al conectar, con umbrales (±5 % del valor)».
 *
 *  POR QUE VA ARRIBA, antes del detalle por jugador: un jugador que vale un
 *  30 % más que la semana pasada es una decisión --venderlo, o dejar de pensar
 *  en venderlo-- y hasta hoy había que ir a buscarlo a su ficha de uno en uno.
 *
 *  Y POR QUE NO SALE SIEMPRE. Sin nada que avisar no se pinta: un panel que
 *  dice «no se movió nada» en cada sincronización enseña a saltárselo, y el
 *  día que sí traiga algo no se mira.
 */
export function ValueMovesSection({ moves }: { moves: ValueMove[] }) {
  if (moves.length === 0) return null;
  return (
    <Panel
      title={tx("Movimientos de valor")}
      meta={tx("desde la última vez que entraste, a partir del ±5 %")}
    >
      <div className="divide-y divide-[var(--border)]">
        {GRUPOS_DE_VALOR.map((g) => {
          const suyos = moves.filter((mv) => mv.kind === g.clase);
          if (suyos.length === 0) return null;
          return (
            <div key={g.clase} className="py-3">
              <div className="px-3 text-sm font-semibold">{tx(g.titulo)}</div>
              <p className="prosa mt-0.5 px-3 text-xs leading-relaxed text-[var(--muted)]">
                {tx(g.nota)}
              </p>
              <ul className="mt-1">
                {suyos.map((mv) => (
                  <FilaDeValor key={mv.htPlayerId} mv={mv} />
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}

/** El orden en que se pintan las señales. */
const ORDEN_DEL_CRUCE: EquilibriumCrossing["signal"][] = [
  "precio",
  "maximo",
  "puja",
];

/** La misma frase que la alerta (estilo «A», elegido por el usuario el
 *  2026-11-22). Cada una entera, para que se traduzca entera. */
function fraseDelCruce(c: EquilibriumCrossing): string {
  const n = { v0: c.name };
  if (c.signal === "precio")
    return c.direction === "sube"
      ? tx("{{v0}} ya vale más que su precio de equilibrio", n)
      : tx("{{v0}} ya vale menos que su precio de equilibrio", n);
  if (c.signal === "maximo")
    return c.direction === "sube"
      ? tx(
          "Alguien pagó por un jugador como {{v0}} más que su precio de equilibrio",
          n,
        )
      : tx(
          "Lo más pagado por un jugador como {{v0}} ya no llega a su precio de equilibrio",
          n,
        );
  return tx(
    "Hay una puja por un jugador como {{v0}} más alta que su precio de equilibrio",
    n,
  );
}

function numerosDelCruce(c: EquilibriumCrossing): string {
  const v = {
    v0: money(c.after, c.currency),
    v1: money(c.equilibriumAfter, c.currency),
  };
  if (c.signal === "precio")
    return tx("Vale {{v0}}. Para no perder necesitas {{v1}}.", v);
  if (c.signal === "maximo")
    return tx("Lo más pagado es {{v0}}. Para no perder necesitas {{v1}}.", v);
  const puja = tx("La puja va en {{v0}}. Para no perder necesitas {{v1}}.", v);
  return c.closesAt
    ? `${puja} · ${tx("cierra el {{v0}}", { v0: dateTime(c.closesAt) })}`
    : puja;
}

function FilaDeCruce({ c }: { c: EquilibriumCrossing }) {
  const sube = c.direction === "sube";
  return (
    <li className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 px-3 py-1.5 text-sm">
      <span
        className={clsx(
          "rounded px-1.5 text-[11px] font-semibold",
          sube
            ? "bg-[color-mix(in_srgb,var(--positive)_15%,transparent)] text-[var(--positive)]"
            : "bg-[color-mix(in_srgb,var(--warning)_15%,transparent)] text-[var(--warning)]",
        )}
      >
        {sube ? tx("↑ cruzó") : tx("↓ cruzó")}
      </span>
      <span>
        <TextoConEquilibrio
          texto={fraseDelCruce(c)}
          jugador={{ htPlayerId: c.htPlayerId, name: c.name }}
        />
      </span>
      <span className="w-full text-xs tabular-nums text-[var(--muted)]">
        {numerosDelCruce(c)}
      </span>
    </li>
  );
}

/** Qué precios cruzaron el precio de equilibrio desde tu visita anterior
 *  (2026-11-21, pedido del usuario). Va al lado de los movimientos de valor:
 *  el ±5 % dice cuánto se movió un precio; esto, si con eso ya se puede
 *  vender sin perder, o si se dejó de poder. No sale cuando no hay nada. */
export function EquilibriumCrossingsSection({
  crossings,
}: {
  crossings: EquilibriumCrossing[];
}) {
  if (crossings.length === 0) return null;
  return (
    <Panel
      title={tx("Cruces del precio de equilibrio")}
      meta={tx("desde la última vez que entraste")}
    >
      <ul className="py-2">
        {ORDEN_DEL_CRUCE.flatMap((senal) =>
          crossings
            .filter((c) => c.signal === senal)
            .map((c) => (
              <FilaDeCruce
                key={`${c.htPlayerId}-${c.signal}-${c.direction}`}
                c={c}
              />
            )),
        )}
      </ul>
    </Panel>
  );
}

export function NationalTeamSection({
  appearances,
}: {
  appearances: NationalMatchAppearance[];
}) {
  if (appearances.length === 0) return null;
  return (
    <Panel
      title={tx("Con su selección")}
      meta={tx("{{v0}} {{v1}} desde el informe anterior", {
        v0: appearances.length,
        v1: appearances.length === 1 ? "partido" : "partidos",
      })}
    >
      <ul className="divide-y divide-[var(--border)]">
        {appearances.map((a) => (
          <li
            key={`${a.htPlayerId}-${a.playedAt}`}
            className="px-4 py-3 text-sm"
          >
            <span className="font-medium">{a.name}</span> {tx("jugó")}{" "}
            <span className="tabular-nums font-medium">
              {a.minutes} {tx("min")}
            </span>{" "}
            {tx("en")} {a.match || a.competition}
            {a.rating ? (
              <span className="text-[var(--muted)]">
                {" "}
                · {a.rating} {tx("estrellas")}
              </span>
            ) : null}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
