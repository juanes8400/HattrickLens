import clsx from "clsx";
import { decimal, metric, percent } from "../hooks/useFormat";
import type {
  CapaDeLaAutopsia,
  MatchAutopsy,
  MatchDetail,
} from "../services/api";
import { terminoOficial } from "../i18n/glosario";
import { tx } from "../i18n/tx";

/**
 * La predicción desarmada, dibujada (8.13.0, 2026-11-29, pedido del usuario:
 * «que fuera mucho más visual, tal vez usando el pitch»; eligió que esta
 * cancha sustituya al mapa de sectores de «Qué pasó», para que la autopsia
 * tenga una sola).
 *
 * Dos piezas en lugar de las dos tablas de antes:
 *
 *   · la escalera: las tres pasadas del motor como barras, y entre una y otra
 *     cuánto movió tu equipo y cuánto el rival;
 *   · la cancha: los siete duelos en su sitio, cada uno con el reparto real y
 *     lo que suponíamos frente a lo que salió de cada lado. Los dos duelos que
 *     nombra el veredicto llevan marco.
 */

// Los mismos colores que el mapa de sectores y Rivales: una cancha se lee
// igual en todas las pantallas.
const OWN_COLOR = "#4f7cff";
const RIVAL_COLOR = "#8b5cf6";

const SECTOR: Record<string, [string, string]> = {
  midfield: ["Midfield", "Mediocampo"],
  left_def: ["LeftDefense", "Defensa izquierda"],
  central_def: ["CentralDefense", "Defensa central"],
  right_def: ["RightDefense", "Defensa derecha"],
  left_att: ["LeftAttack", "Ataque izquierdo"],
  central_att: ["CentralAttack", "Ataque central"],
  right_att: ["RightAttack", "Ataque derecho"],
};

const nombreDelSector = (clave: string): string => {
  const [oficial, respaldo] = SECTOR[clave] ?? ["", clave];
  return terminoOficial("sectores", oficial, respaldo);
};

// Dos decimales en toda la pieza (8.14.0, pedido del usuario), salvo las
// valoraciones de sector que da Hattrick y las enviadas con las órdenes, que
// son enteras por naturaleza (8.14.1): «72→73», pero «29.20→27» cuando lo
// supuesto del rival es una estimación.
const valoracion = (v: number) => metric(v);

/** Redondeo a centésimas, el mismo que se escribe. */
const aCentesimas = (v: number) => Math.round(v * 100) / 100;

/** Diferencia con signo: entera entre dos valoraciones enteras («+1»), y a
 *  dos decimales si una es estimada («−2.20»). */
const diferencia = (d: number): string => {
  const r = aCentesimas(d);
  if (r === 0) return "0";
  return `${r > 0 ? "+" : "−"}${valoracion(Math.abs(r))}`;
};

const pct = (v: number) => percent(v * 100, 2);

// ── La escalera ──────────────────────────────────────────────────────────

function etiquetaDeLaCapa(clave: CapaDeLaAutopsia["clave"]): string {
  if (clave === "dicho") return tx("Lo que dijimos");
  if (clave === "realPropio")
    return tx("Con lo real tuyo y lo supuesto del rival");
  return tx("Con lo real de los dos");
}

function Barra({ capa, copa }: { capa: CapaDeLaAutopsia; copa: boolean }) {
  const titulo = copa
    ? `${tx("Gana")} ${pct(capa.gana)} · ${tx("Pierde")} ${pct(capa.pierde)}`
    : `${tx("Gana")} ${pct(capa.gana)} · ${tx("Empate")} ${pct(capa.empate)} · ${tx("Pierde")} ${pct(capa.pierde)}`;
  return (
    <div
      className="flex h-4 w-full gap-[2px] overflow-hidden rounded"
      title={titulo}
    >
      {capa.gana > 0 && (
        <div style={{ width: `${capa.gana * 100}%`, background: OWN_COLOR }} />
      )}
      {!copa && capa.empate > 0 && (
        <div
          className="bg-[var(--border)]"
          style={{ width: `${capa.empate * 100}%` }}
        />
      )}
      {capa.pierde > 0 && (
        <div
          style={{ width: `${capa.pierde * 100}%`, background: RIVAL_COLOR }}
        />
      )}
    </div>
  );
}

function Paso({
  antes,
  despues,
  deQuien,
}: {
  antes: CapaDeLaAutopsia;
  despues: CapaDeLaAutopsia;
  deQuien: "propio" | "rival";
}) {
  const puntos = aCentesimas((despues.gana - antes.gana) * 100);
  const cifra =
    puntos > 0
      ? `+${decimal(puntos, 2)}`
      : puntos < 0
        ? `−${decimal(-puntos, 2)}`
        : decimal(0, 2);
  const uno = Math.abs(puntos) === 1;
  const texto =
    deQuien === "propio"
      ? uno
        ? tx("{{v0}} punto por cómo salió tu equipo", { v0: cifra })
        : tx("{{v0}} puntos por cómo salió tu equipo", { v0: cifra })
      : uno
        ? tx("{{v0}} punto por cómo vino el rival", { v0: cifra })
        : tx("{{v0}} puntos por cómo vino el rival", { v0: cifra });
  return (
    <div
      className={clsx(
        "col-span-3 pl-2 text-xs",
        puntos < 0
          ? "text-[var(--danger)]"
          : puntos > 0
            ? "text-[var(--positive)]"
            : "text-[var(--muted)]",
      )}
    >
      ↓ {texto}
    </div>
  );
}

function Escalera({
  autopsia,
  marcadorReal,
}: {
  autopsia: MatchAutopsy;
  marcadorReal: string;
}) {
  const capas = autopsia.capas ?? [];
  const copa = !!autopsia.copa;
  const dicho = capas.find((c) => c.clave === "dicho");
  if (capas.length === 0) return null;
  return (
    <div className="rounded-lg bg-[var(--surface-2)] px-3 py-3">
      <div className="mb-2 text-xs text-[var(--muted)]">
        {tx("Tu probabilidad de ganar, paso a paso")}
      </div>
      <div className="grid grid-cols-[minmax(0,auto)_minmax(4rem,1fr)_auto] items-center gap-x-3 gap-y-1.5 text-sm">
        {capas.map((c, i) => {
          const anterior = capas[i - 1];
          return (
            <div key={c.clave} className="contents">
              {anterior && (
                <Paso
                  antes={anterior}
                  despues={c}
                  deQuien={c.clave === "realPropio" ? "propio" : "rival"}
                />
              )}
              <div className={clsx(c.clave === "real" && "font-medium")}>
                {etiquetaDeLaCapa(c.clave)}
              </div>
              <Barra capa={c} copa={copa} />
              <div className="text-right font-medium tabular-nums">
                {pct(c.gana)}
              </div>
            </div>
          );
        })}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--muted)]">
        {dicho && (
          <span>
            {tx("Marcador más probable: {{v0}}", { v0: dicho.marcador })}
          </span>
        )}
        <span>{tx("Salió: {{v0}}", { v0: marcadorReal })}</span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2 w-3 rounded" style={{ background: OWN_COLOR }} />
          {tx("ganar")}
          {!copa && (
            <>
              <span className="ml-2 h-2 w-3 rounded bg-[var(--border)]" />
              {tx("empatar")}
            </>
          )}
          <span
            className="ml-2 h-2 w-3 rounded"
            style={{ background: RIVAL_COLOR }}
          />
          {tx("perder")}
        </span>
      </div>
    </div>
  );
}

// ── La cancha ────────────────────────────────────────────────────────────

interface Lado {
  /** `null` cuando del partido no se guardó lo supuesto (anterior a la
   *  7.1.0, o predicho con goles): entonces sólo se pinta lo real. */
  supuesto: number | null;
  real: number;
}

type Zona = "left" | "central" | "right";

const ETIQUETA: Record<Zona, string> = {
  left: tx("Izquierda"),
  central: tx("Centro"),
  right: tx("Derecha"),
};

/** Qué sector propio se enfrenta a qué sector del rival (como en el mapa
 *  de sectores: tu defensa izquierda contra su ataque derecho). */
const EN_TU_CAMPO: Record<Zona, [string, string]> = {
  left: ["left_def", "right_att"],
  central: ["central_def", "central_att"],
  right: ["right_def", "left_att"],
};
const EN_SU_CAMPO: Record<Zona, [string, string]> = {
  left: ["left_att", "right_def"],
  central: ["central_att", "central_def"],
  right: ["right_att", "left_def"],
};

function Linea({
  quien,
  lado,
  bueno,
}: {
  quien: string;
  lado: Lado;
  /** Si subir es bueno para ti: tu sector sí, el del rival no. */
  bueno: "sube" | "baja";
}) {
  const d = lado.supuesto == null ? null : lado.real - lado.supuesto;
  const redondeada = d == null ? 0 : aCentesimas(d);
  const favorable = bueno === "sube" ? redondeada > 0 : redondeada < 0;
  return (
    // En el móvil la celda es estrecha: la diferencia baja de línea antes que
    // cortar la cifra.
    <div className="flex flex-wrap items-baseline justify-between gap-x-1 text-xs tabular-nums">
      <span className="min-w-0">
        {quien}{" "}
        {lado.supuesto == null
          ? valoracion(lado.real)
          : `${valoracion(lado.supuesto)}→${valoracion(lado.real)}`}
      </span>
      {d != null && (
        <span
          className={clsx(
            redondeada !== 0 &&
              (favorable ? "text-[var(--positive)]" : "text-[var(--danger)]"),
          )}
        >
          {diferencia(d)}
        </span>
      )}
    </div>
  );
}

function Duelo({
  propio,
  rival,
  claves,
  etiqueta,
  autopsia,
  className,
}: {
  propio: Lado;
  rival: Lado;
  claves: [string, string];
  etiqueta: string;
  autopsia: MatchAutopsy;
  className: string;
}) {
  const total = propio.real + rival.real;
  const reparto = total > 0 ? propio.real / total : 0.5;
  const aFavor = autopsia.loQueMasPeso?.aFavor;
  const enContra = autopsia.loQueMasPeso?.enContra;
  const esElAFavor = aFavor?.sector === claves[0];
  const esElEnContra = !esElAFavor && enContra?.sector === claves[0];
  return (
    <div
      className={clsx(
        "flex min-w-0 flex-col gap-1 rounded-lg border bg-[var(--surface)] px-2 py-1.5",
        esElAFavor
          ? "border-2 border-[var(--positive)]"
          : esElEnContra
            ? "border-2 border-[var(--danger)]"
            : "border-[var(--border)]",
        className,
      )}
      title={`${nombreDelSector(claves[0])} – ${nombreDelSector(claves[1])}`}
    >
      {esElAFavor && (
        <span className="self-start rounded bg-[var(--surface-2)] px-1.5 py-0.5 text-[11px] font-medium text-[var(--positive)]">
          {tx("Lo que más pesó a favor")}
        </span>
      )}
      {esElEnContra && (
        <span className="self-start rounded bg-[var(--surface-2)] px-1.5 py-0.5 text-[11px] font-medium text-[var(--danger)]">
          {tx("Lo que más te frenó")}
        </span>
      )}
      <div className="text-[11px] text-[var(--muted)]">
        {etiqueta} · {pct(reparto)}
      </div>
      <div className="flex h-2.5 w-full gap-[2px] overflow-hidden rounded">
        <div style={{ width: `${reparto * 100}%`, background: OWN_COLOR }} />
        <div className="flex-1" style={{ background: RIVAL_COLOR }} />
      </div>
      <Linea quien={tx("Tú")} lado={propio} bueno="sube" />
      <Linea quien={tx("Rival")} lado={rival} bueno="baja" />
      {esElAFavor && aFavor && (
        <div className="text-[11px] text-[var(--muted)]">
          {tx("Si quedaba parejo, ganar bajaba de {{v0}} a {{v1}}.", {
            v0: pct(aFavor.gana),
            v1: pct(aFavor.igualado),
          })}
        </div>
      )}
      {esElEnContra && enContra && (
        <div className="text-[11px] text-[var(--muted)]">
          {tx("Si quedaba parejo, ganar subía a {{v0}}.", {
            v0: pct(enContra.igualado),
          })}
        </div>
      )}
    </div>
  );
}

/** Los sectores de los dos lados: de lo guardado en la autopsia si lo hay
 *  (supuesto y real), y si no, de las valoraciones del partido (sólo real). */
function sectoresDe(
  autopsia: MatchAutopsy,
  detalle: MatchDetail | undefined,
): { propio: Map<string, Lado>; rival: Map<string, Lado> } | null {
  const propio = new Map<string, Lado>();
  const rival = new Map<string, Lado>();
  const filas = autopsia.supuestoVsReal ?? [];
  if (filas.length > 0) {
    for (const f of filas)
      (f.lado === "propio" ? propio : rival).set(f.sector, {
        supuesto: f.supuesto,
        real: f.real,
      });
  } else if (detalle && detalle.sectors.length > 0) {
    for (const s of detalle.sectors) {
      propio.set(s.sector, { supuesto: null, real: s.own });
      rival.set(s.sector, { supuesto: null, real: s.opponent });
    }
  } else return null;
  return { propio, rival };
}

function Cancha({
  autopsia,
  detalle,
}: {
  autopsia: MatchAutopsy;
  detalle: MatchDetail | undefined;
}) {
  const sectores = sectoresDe(autopsia, detalle);
  if (!sectores) return null;
  const lado = (mapa: Map<string, Lado>, clave: string): Lado =>
    mapa.get(clave) ?? { supuesto: null, real: 0 };
  const duelo = (
    claves: [string, string],
    etiqueta: string,
    className: string,
  ) => (
    <Duelo
      key={claves.join("-")}
      propio={lado(sectores.propio, claves[0])}
      rival={lado(sectores.rival, claves[1])}
      claves={claves}
      etiqueta={etiqueta}
      autopsia={autopsia}
      className={className}
    />
  );
  const zonas: Zona[] = ["left", "central", "right"];
  const fila = ["row-start-1", "row-start-2", "row-start-3"];
  const conSupuestos = (autopsia.supuestoVsReal ?? []).length > 0;

  return (
    <div className="space-y-1.5">
      <div className="grid grid-cols-[1fr_0.9fr_1fr] gap-1.5 text-center text-[11px] text-[var(--muted)]">
        <div className="flex items-center justify-center gap-1.5">
          <span
            className="h-2 w-2 rounded-full"
            style={{ background: OWN_COLOR }}
          />
          {tx("Tu campo")}
        </div>
        <div>{tx("Medio")}</div>
        <div className="flex items-center justify-center gap-1.5">
          {tx("Campo rival")}
          <span
            className="h-2 w-2 rounded-full"
            style={{ background: RIVAL_COLOR }}
          />
        </div>
      </div>
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)_minmax(0,1fr)] grid-rows-[auto_auto_auto] gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-1.5">
        {zonas.map((z, i) =>
          duelo(EN_TU_CAMPO[z], ETIQUETA[z], `col-start-1 ${fila[i]}`),
        )}
        {duelo(
          ["midfield", "midfield"],
          tx("Medio campo"),
          "col-start-2 row-span-3 row-start-1 justify-center",
        )}
        {zonas.map((z, i) =>
          duelo(EN_SU_CAMPO[z], ETIQUETA[z], `col-start-3 ${fila[i]}`),
        )}
      </div>
      <p className="text-xs text-[var(--muted)]">
        {conSupuestos
          ? tx(
              "En tu campo, tu defensa contra su ataque; en el suyo, tu ataque contra su defensa. En cada duelo, lo que suponíamos → lo que salió. Verde: bueno para ti; rojo: malo.",
            )
          : tx(
              "En tu campo, tu defensa contra su ataque; en el suyo, tu ataque contra su defensa.",
            )}
      </p>
    </div>
  );
}

export function PrediccionEnLaCancha({
  autopsia,
  detalle,
  marcadorReal,
}: {
  autopsia: MatchAutopsy;
  detalle: MatchDetail | undefined;
  marcadorReal: string;
}) {
  return (
    <div className="space-y-3">
      <Escalera autopsia={autopsia} marcadorReal={marcadorReal} />
      <Cancha autopsia={autopsia} detalle={detalle} />
    </div>
  );
}
