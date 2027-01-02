import { Fragment, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { CruzRoja, Curita, Tarjeta } from "../components/IconosDeBaja";
import { Empty, ErrorState, Loading, Panel } from "../components/Panels";
import { Pildoras } from "../components/Pildoras";
import { PlayerLink } from "../components/PlayerLink";
import { date, dateTime, metric, parseUtc, percent } from "../hooks/useFormat";
import { useProximoPartido, useRivalScouting } from "../hooks/useTeam";
import i18n from "../i18n";
import { tx } from "../i18n/tx";
import type {
  AlineacionComparada,
  BajaDelOnceEnviado,
  FormacionEstimada,
  ProximoPartido,
  ResumenDePreparar,
  RivalScouting,
  RotacionDeAlineaciones,
  Zona,
  Zonas,
} from "../services/api";
import {
  FORMACIONES_A_LA_VEZ,
  ZONAS,
  alternar,
  contraataque,
  deEnfrente,
  gana,
  laMasJusta,
  porProbabilidad,
  variedad,
  vecesQueGanas,
  type Carril,
} from "../utils/prepararPartido";

/**
 * Preparar partido, pestaña de Alineación (2027-01-02).
 *
 * Sigue el recorrido con el que el usuario prepara un partido, contado por él:
 * rota entre alineaciones, mira si gana el mediocampo y las otras zonas, luego
 * los lados, si contraataca y si el rival varía por dónde ataca y defiende.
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
  // Se miran los partidos de la misma clase que el que se juega, y si el rival
  // no tiene ninguno, los de la otra: lo mismo que hace su ficha.
  const [amistosos, setAmistosos] = useState(partido.isFriendly);
  const { data, isLoading, isError, error } = useRivalScouting(
    partido.rivalHtTeamId,
    false,
    false,
    !amistosos,
    amistosos,
    "submitted",
    "average",
    true,
  );
  const hay = data?.clasesDisponibles;
  if (hay && !isLoading) {
    if (amistosos && !hay.friendly && hay.competitive) setAmistosos(false);
    if (!amistosos && !hay.competitive && hay.friendly) setAmistosos(true);
  }

  return (
    <div className="space-y-4">
      <Cabecera partido={partido} />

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
        data?.lineupRotation && (
          <Rotacion
            rotacion={data.lineupRotation}
            tacticas={data.tacticHistory}
            matchId={partido.matchId}
          />
        )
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

type Propio = "submitted" | ResumenDePreparar;

const RESUMENES: Record<Propio, string> = {
  submitted: tx("Enviada"),
  average: tx("Promedio"),
  max: tx("Máximo"),
  last: tx("Último"),
};
const DEL_RIVAL = ["average", "max", "last"] as const;
const LO_MIO = ["submitted", ...DEL_RIVAL] as const;

const NOMBRE_DE_ZONA: Record<Zona, string> = {
  midfield: tx("Mediocampo"),
  leftAtt: tx("Ataque izquierdo"),
  centralAtt: tx("Ataque central"),
  rightAtt: tx("Ataque derecho"),
  leftDef: tx("Defensa izquierda"),
  centralDef: tx("Defensa central"),
  rightDef: tx("Defensa derecha"),
};

const VERDE = "text-[var(--positive)]";
const ROJO = "text-[var(--danger)]";
const GRIS = "text-[var(--muted)]";

const nDeN = (n: number, de: number) => `${n}/${de}`;

/** Verde si le ganas casi siempre, rojo si casi nunca. */
const colorDeVeces = (n: number, de: number) =>
  n * 3 >= de * 2 ? VERDE : n * 3 <= de ? ROJO : "";

function Rotacion({
  rotacion,
  tacticas,
  matchId,
}: {
  rotacion: RotacionDeAlineaciones;
  tacticas: RivalScouting["tacticHistory"];
  matchId: number;
}) {
  const [propio, setPropio] = useState<Propio>("submitted");
  const [suyo, setSuyo] = useState<ResumenDePreparar>("average");
  // Mientras no toques las formaciones, salen las que más ganan.
  const [elegidas, setElegidas] = useState<string[] | null>(null);
  const [tocada, setTocada] = useState<string | null>(null);

  const partidos = rotacion.rivalMatches;
  const rival = rotacion.rival[suyo];
  // Sin alineación enviada se abre con el promedio.
  const mia =
    rotacion.options.find((o) => o.key === propio) ??
    rotacion.options.find((o) => o.key === "average");
  const ordenadas = porProbabilidad(rotacion, suyo);
  const puestas =
    elegidas ?? ordenadas.slice(0, FORMACIONES_A_LA_VEZ).map((f) => f.key);
  const formaciones = ordenadas.filter((f) => puestas.includes(f.key));
  const columnas: AlineacionComparada[] = [
    ...(mia ? [mia] : []),
    ...formaciones,
  ];
  const viendo =
    columnas.find((c) => c.key === tocada) ??
    columnas.reduce<AlineacionComparada | undefined>(
      (mejor, c) =>
        mejor && (mejor.chance[suyo] ?? -1) >= (c.chance[suyo] ?? -1)
          ? mejor
          : c,
      undefined,
    );
  const formacion = formaciones.find((f) => f.key === viendo?.key);

  return (
    <>
      <section className="space-y-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="space-y-1.5">
          <div className="text-xs text-[var(--muted)]">{tx("Lo mío")}</div>
          <Pildoras
            etiqueta={tx("Lo mío")}
            opciones={LO_MIO.map((key) => ({
              key,
              label: RESUMENES[key],
              motivoApagada: rotacion.options.some((o) => o.key === key)
                ? undefined
                : key === "submitted"
                  ? tx("Todavía no has enviado la alineación de este partido.")
                  : tx("No hay partidos tuyos con datos de sector."),
            }))}
            elegida={(mia?.key as Propio | undefined) ?? propio}
            onChange={setPropio}
          />
        </div>
        <div className="space-y-1.5">
          <div className="text-xs text-[var(--muted)]">
            {tx("Lo del rival")}
            {partidos.length > 0 &&
              ` · ${
                partidos.length === 1
                  ? tx("1 partido")
                  : tx("{{v0}} partidos", { v0: partidos.length })
              }`}
          </div>
          <Pildoras
            etiqueta={tx("Lo del rival")}
            opciones={DEL_RIVAL.map((key) => ({ key, label: RESUMENES[key] }))}
            elegida={suyo}
            onChange={setSuyo}
          />
        </div>
      </section>

      {!rival || !viendo ? (
        <Panel title={tx("Rota tus alineaciones")}>
          <Empty>
            {tx(
              "Falta alguno de los dos lados con partidos y datos de sector, sin eso no hay duelo honesto que mostrar.",
            )}
          </Empty>
        </Panel>
      ) : (
        <>
          <Panel title={tx("Rota tus alineaciones")}>
            <div className="space-y-3 p-4">
              <p className="text-xs text-[var(--muted)]">
                {tx(
                  "Toca una columna para verla abajo. Verde: le ganas esa zona.",
                )}
              </p>
              <Tabla
                columnas={columnas}
                rival={rival}
                contra={suyo}
                viendo={viendo.key}
                onVer={setTocada}
                esCopa={rotacion.isCup}
              />
              {ordenadas.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-xs text-[var(--muted)]">
                    {tx("Formaciones en la tabla, hasta {{v0}}", {
                      v0: FORMACIONES_A_LA_VEZ,
                    })}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {ordenadas.map((f) => (
                      <button
                        key={f.key}
                        type="button"
                        aria-pressed={puestas.includes(f.key)}
                        onClick={() => {
                          setElegidas(alternar(puestas, f.key));
                          if (!puestas.includes(f.key)) setTocada(f.key);
                        }}
                        className={`min-h-7 rounded-full border px-3 py-1 text-xs tabular-nums ${
                          puestas.includes(f.key)
                            ? "border-[var(--accent)] font-medium text-[var(--accent)]"
                            : "border-[var(--border)] hover:border-[var(--accent)]"
                        }`}
                      >
                        {f.key}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <DeDondeSale de={rotacion.estimatedFrom} />
            </div>
          </Panel>

          <p className="px-1 text-xs font-semibold text-[var(--muted)]">
            {tx("Viendo: {{v0}}", { v0: nombreLargo(viendo) })}
          </p>
          <Recorrido
            mias={viendo.zones}
            rival={rival}
            partidos={partidos}
            tacticas={tacticas}
          />
          {formacion && (
            <ComoMontarla
              formacion={formacion}
              entrenamiento={rotacion.training}
              matchId={matchId}
            />
          )}
        </>
      )}
    </>
  );
}

const esResumen = (key: string): key is Propio => key in RESUMENES;

const nombreLargo = (a: AlineacionComparada) =>
  esResumen(a.key) ? RESUMENES[a.key] : tx("Mejor {{v0}}", { v0: a.key });

function Tabla({
  columnas,
  rival,
  contra,
  viendo,
  onVer,
  esCopa,
}: {
  columnas: AlineacionComparada[];
  rival: Zonas;
  contra: ResumenDePreparar;
  viendo: string;
  onVer: (key: string) => void;
  esCopa: boolean;
}) {
  const fondo = (key: string) =>
    key === viendo
      ? "bg-[color-mix(in_srgb,var(--accent)_10%,transparent)]"
      : "";
  const celda = "px-1 py-2 text-right";
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-xs tabular-nums sm:text-sm">
        <thead>
          <tr className="align-bottom">
            <th scope="col">
              <span className="sr-only">{tx("Zona")}</span>
            </th>
            {columnas.map((c) => (
              <th key={c.key} scope="col" className={`p-0 ${fondo(c.key)}`}>
                <button
                  type="button"
                  aria-pressed={c.key === viendo}
                  onClick={() => onVer(c.key)}
                  className="min-h-10 w-full px-1 py-1.5 text-right font-normal text-[var(--muted)] hover:text-[var(--accent)]"
                >
                  {esResumen(c.key) ? (
                    <b>{RESUMENES[c.key]}</b>
                  ) : (
                    <>
                      {tx("Mejor")}
                      <b className="block whitespace-nowrap">{c.key}</b>
                    </>
                  )}
                </button>
              </th>
            ))}
            <th
              scope="col"
              className={`${celda} font-normal text-[var(--muted)]`}
            >
              {tx("Rival")}
            </th>
          </tr>
        </thead>
        <tbody>
          {ZONAS.map((z) => (
            <tr key={z} className="border-t border-[var(--border)]">
              <th scope="row" className="py-2 pr-1 text-left font-normal">
                {NOMBRE_DE_ZONA[z]}
              </th>
              {columnas.map((c) => (
                <td
                  key={c.key}
                  onClick={() => onVer(c.key)}
                  className={`${celda} cursor-pointer ${fondo(c.key)} ${colorDeZona(c.zones, rival, z)}`}
                >
                  {metric(c.zones[z])}
                </td>
              ))}
              <td className={`${celda} ${GRIS}`}>
                {metric(deEnfrente(rival, z))}
              </td>
            </tr>
          ))}
          <tr className="border-t border-[var(--border)] font-semibold">
            <th scope="row" className="py-2 pr-1 text-left">
              {tx("Zonas que ganas")}
            </th>
            {columnas.map((c) => (
              <td key={c.key} className={`${celda} ${fondo(c.key)}`}>
                {nDeN(
                  ZONAS.filter((z) => gana(c.zones, rival, z)).length,
                  ZONAS.length,
                )}
              </td>
            ))}
            <td />
          </tr>
          <tr className="border-t border-[var(--border)] font-semibold">
            <th scope="row" className="py-2 pr-1 text-left">
              {esCopa ? tx("Pasar (estimado)") : tx("Ganar (estimado)")}
            </th>
            {columnas.map((c) => (
              <td key={c.key} className={`${celda} ${fondo(c.key)}`}>
                {c.chance[contra] == null
                  ? "—"
                  : percent((c.chance[contra] ?? 0) * 100)}
              </td>
            ))}
            <td />
          </tr>
        </tbody>
      </table>
    </div>
  );
}

function colorDeZona(mias: Zonas, rival: Zonas, z: Zona) {
  if (gana(mias, rival, z)) return `font-semibold ${VERDE}`;
  return mias[z] < deEnfrente(rival, z) ? ROJO : "";
}

function DeDondeSale({ de }: { de: RotacionDeAlineaciones["estimatedFrom"] }) {
  const texto = !de
    ? tx(
        "Para comparar formaciones hace falta una alineación enviada: envía una en Hattrick y sincroniza.",
      )
    : de.isThisMatch
      ? tx(
          "Las «Mejor» son estimaciones desde tu alineación enviada, con su misma táctica. Cuantos más jugadores cambian, menos seguras.",
        )
      : tx(
          "Las «Mejor» son estimaciones desde la alineación que enviaste el {{v0}}, con su misma táctica. Envía la de este partido y sincroniza para afinarlas.",
          { v0: date(de.playedAt) },
        );
  return <p className="text-xs text-[var(--muted)]">{texto}</p>;
}

const CARRIL: Record<Carril, string> = {
  left: tx("Su izquierda"),
  central: tx("Centro"),
  right: tx("Su derecha"),
};
const SIEMPRE_ATACA: Record<Carril, string> = {
  left: tx("Su ataque: siempre más fuerte por su izquierda"),
  central: tx("Su ataque: siempre más fuerte por el centro"),
  right: tx("Su ataque: siempre más fuerte por su derecha"),
};
const SIEMPRE_FLOJA: Record<Carril, string> = {
  left: tx("Su defensa: siempre más floja por su izquierda"),
  central: tx("Su defensa: siempre más floja por el centro"),
  right: tx("Su defensa: siempre más floja por su derecha"),
};

function Recorrido({
  mias,
  rival,
  partidos,
  tacticas,
}: {
  mias: Zonas;
  rival: Zonas;
  partidos: RotacionDeAlineaciones["rivalMatches"];
  tacticas: RivalScouting["tacticHistory"];
}) {
  const medio = mias.midfield - rival.midfield;
  const ganadas = ZONAS.slice(1).filter((z) => gana(mias, rival, z)).length;
  const justa = laMasJusta(mias, rival);
  const contra = contraataque(mias, rival);
  const veces = (z: Zona) => vecesQueGanas(mias, partidos, z);
  const ganasEn = (z: Zona) => (
    <span className={colorDeVeces(veces(z), partidos.length)}>
      {tx("Le ganas en {{v0}} de {{v1}}", {
        v0: veces(z),
        v1: partidos.length,
      })}
    </span>
  );
  return (
    <>
      <Paso
        n={1}
        titulo={tx("Mediocampo")}
        veredicto={
          medio > 0
            ? tx("Lo ganas")
            : medio < 0
              ? tx("Lo pierdes")
              : tx("Igualado")
        }
        color={medio > 0 ? VERDE : medio < 0 ? ROJO : ""}
      >
        <Fila dato={ganasEn("midfield")}>
          {tx("Tú {{v0}} · Rival {{v1}}", {
            v0: metric(mias.midfield),
            v1: metric(rival.midfield),
          })}
        </Fila>
      </Paso>

      <Paso
        n={2}
        titulo={tx("Las otras zonas")}
        veredicto={tx("Ganas {{v0}} de {{v1}}", { v0: ganadas, v1: 6 })}
        color={ganadas >= 4 ? VERDE : ganadas <= 2 ? ROJO : ""}
      >
        <Fila
          dato={
            <span className={GRIS}>
              {tx("{{v0}} contra {{v1}}", {
                v0: metric(mias[justa]),
                v1: metric(deEnfrente(rival, justa)),
              })}
            </span>
          }
        >
          {tx("La más justa: {{v0}}", {
            v0: NOMBRE_DE_ZONA[justa],
          })}
        </Fila>
      </Paso>

      <Paso n={3} titulo={tx("Los lados")}>
        <Fila dato={ganasEn("leftAtt")}>
          <b>{tx("Atacas por tu izquierda")}</b>
        </Fila>
        <Fila dato={ganasEn("rightAtt")}>
          <b>{tx("Atacas por tu derecha")}</b>
        </Fila>
        <Fila dato={ganasEn("leftDef")}>{tx("Defiendes tu izquierda")}</Fila>
        <Fila dato={ganasEn("rightDef")}>{tx("Defiendes tu derecha")}</Fila>
      </Paso>

      <Paso
        n={4}
        titulo={tx("¿Contraataco?")}
        veredicto={
          contra.veredicto === "si"
            ? tx("Sí se puede")
            : contra.veredicto === "no"
              ? tx("No te sirve")
              : tx("Arriesgado")
        }
        color={
          contra.veredicto === "si"
            ? VERDE
            : contra.veredicto === "no"
              ? GRIS
              : "text-[var(--warning)]"
        }
      >
        <Fila
          dato={
            <span className={contra.pierdesElMedio ? VERDE : ROJO}>
              {contra.pierdesElMedio
                ? tx("✓ Es lo que exige")
                : tx("✗ Tienes que perderlo")}
            </span>
          }
        >
          {contra.pierdesElMedio
            ? tx("Pierdes el mediocampo")
            : tx("No pierdes el mediocampo")}
        </Fila>
        <Fila
          dato={
            <span className={contra.defensas === 3 ? VERDE : ROJO}>
              {contra.defensas === 3 ? "✓" : "✗"}{" "}
              {tx("{{v0}} de {{v1}} zonas", { v0: contra.defensas, v1: 3 })}
            </span>
          }
        >
          {tx("Tu defensa le gana a su ataque")}
        </Fila>
      </Paso>

      <Paso n={5} titulo={tx("¿Varía el rival?")}>
        <Variedad partidos={partidos} mitad="ataque" />
        <Variedad partidos={partidos} mitad="defensa" />
        {tacticas?.mostCommonFormation && (
          <Fila
            dato={nDeN(
              tacticas.mostCommonFormation.count,
              tacticas.matchesAnalysed,
            )}
          >
            {tx("Formación {{v0}}", {
              v0: tacticas.mostCommonFormation.formation,
            })}
          </Fila>
        )}
        {tacticas?.mostCommonTactic && (
          <Fila
            dato={nDeN(
              tacticas.mostCommonTactic.count,
              tacticas.matchesAnalysed,
            )}
          >
            {tx("Táctica {{v0}}", { v0: tacticas.mostCommonTactic.label })}
          </Fila>
        )}
      </Paso>
    </>
  );
}

function Paso({
  n,
  titulo,
  veredicto,
  color = "",
  children,
}: {
  n: number;
  titulo: string;
  veredicto?: string;
  color?: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 pb-2 pt-3">
      <h2 className="flex items-center gap-2 text-sm font-semibold">
        <span
          aria-hidden="true"
          className="grid size-5 shrink-0 place-items-center rounded-full bg-[var(--text)] text-xs text-[var(--surface)]"
        >
          {n}
        </span>
        {titulo}
        {veredicto && (
          <span className={`ml-auto text-right ${color}`}>{veredicto}</span>
        )}
      </h2>
      <div className="mt-2">{children}</div>
    </section>
  );
}

function Fila({ children, dato }: { children: ReactNode; dato?: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-t border-[var(--border)] py-2 text-sm">
      <span className="min-w-0">{children}</span>
      <span className="text-right tabular-nums">{dato}</span>
    </div>
  );
}

const CARRILES: Carril[] = ["left", "central", "right"];

function Variedad({
  partidos,
  mitad,
}: {
  partidos: RotacionDeAlineaciones["rivalMatches"];
  mitad: "ataque" | "defensa";
}) {
  // El más reciente, arriba.
  const recientes = [...partidos].reverse();
  const v = variedad(recientes, mitad);
  const ataque = mitad === "ataque";
  const titulo =
    partidos.length === 1
      ? ataque
        ? tx("Su ataque")
        : tx("Su defensa")
      : v.siempre
        ? (ataque ? SIEMPRE_ATACA : SIEMPRE_FLOJA)[v.siempre]
        : ataque
          ? tx("Su ataque: cambia de lado fuerte")
          : tx("Su defensa: cambia de lado flojo");
  const marca = ataque
    ? "bg-[color-mix(in_srgb,var(--danger)_28%,transparent)] font-semibold"
    : "bg-[color-mix(in_srgb,var(--positive)_28%,transparent)] font-semibold";
  return (
    <div className="border-t border-[var(--border)] py-2 text-sm">
      <b>{titulo}</b>
      <div className="mt-1.5 grid grid-cols-[1fr_repeat(3,minmax(3.5rem,auto))] gap-1 text-center text-xs tabular-nums">
        <span />
        {CARRILES.map((c) => (
          <span key={c} className="text-[var(--muted)]">
            {CARRIL[c]}
          </span>
        ))}
        {v.filas.map(({ partido, valores, destaca }) => (
          <Fragment key={partido.date}>
            <span
              className="truncate py-1 text-left text-[var(--muted)]"
              title={partido.label}
            >
              {date(partido.date)}
            </span>
            {CARRILES.map((c) => (
              <span
                key={c}
                className={`rounded py-1 ${
                  destaca.includes(c) ? marca : "bg-[var(--surface-2)]"
                }`}
              >
                {metric(valores[c])}
              </span>
            ))}
          </Fragment>
        ))}
        {partidos.length > 1 && (
          <>
            <span className="py-1 text-left text-[var(--muted)]">
              {ataque ? tx("Su lado fuerte") : tx("Su lado flojo")}
            </span>
            {CARRILES.map((c) => (
              <span key={c} className="py-1 text-[var(--muted)]">
                {nDeN(v.veces[c], partidos.length)}
              </span>
            ))}
          </>
        )}
      </div>
    </div>
  );
}

const conOrden = (puesto: string, orden: string) => `${puesto} · ${orden}`;

/** Qué hay que tocar en Hattrick para alinear la formación que se está viendo. */
function ComoMontarla({
  formacion,
  entrenamiento,
  matchId,
}: {
  formacion: FormacionEstimada;
  entrenamiento: string | null;
  matchId: number;
}) {
  const c = formacion.changes;
  const nombres = (lista: string[]) =>
    lista.length ? lista.join(" · ") : tx("Nadie");
  return (
    <Panel
      title={
        c
          ? tx("Para pasar de la enviada a la {{v0}}", { v0: formacion.key })
          : tx("Para alinear la {{v0}}", { v0: formacion.key })
      }
    >
      <div className="px-4 pb-4 pt-1">
        {c && (
          <div className="[&>*:first-child]:border-t-0">
            <Fila dato={nombres(c.enter)}>
              <b>{tx("Entran")}</b>
            </Fila>
            <Fila dato={nombres(c.leave)}>
              <b>{tx("Salen")}</b>
            </Fila>
            {c.move.map((j) => (
              <Fila
                key={j.name}
                dato={
                  <>
                    <span className="block text-xs text-[var(--muted)]">
                      {j.before === j.after
                        ? j.before
                        : conOrden(j.before, j.beforeOrder)}
                    </span>
                    {j.before === j.after
                      ? `${j.beforeOrder} → ${j.afterOrder}`
                      : `→ ${conOrden(j.after, j.afterOrder)}`}
                  </>
                }
              >
                {j.name}
              </Fila>
            ))}
          </div>
        )}
        <details
          className="border-t border-[var(--border)] py-2 text-sm"
          open={!c}
        >
          <summary className="cursor-pointer text-[var(--accent)]">
            {tx("Ver los once")}
          </summary>
          {formacion.lineup.map((j) => (
            <Fila key={j.name} dato={conOrden(j.role, j.order)}>
              {j.name}
            </Fila>
          ))}
        </details>
        {c && entrenamiento && c.loseTraining.length > 0 && (
          <p className="mb-3 rounded-md bg-[color-mix(in_srgb,var(--warning)_15%,transparent)] px-3 py-2 text-xs">
            {tx("Con ésta no entrenarían {{v0}} en este partido: {{v1}}.", {
              v0: entrenamiento,
              v1: c.loseTraining.join(", "),
            })}
          </p>
        )}
        <a
          href={`https://www.hattrick.org/goto.ashx?path=/Club/Matches/Match.aspx?matchID=${matchId}`}
          target="_blank"
          rel="noreferrer"
          className="block rounded-md bg-[var(--accent)] px-4 py-2.5 text-center text-sm font-semibold text-white hover:opacity-90"
        >
          {tx("Abrir el partido en Hattrick ›")}
        </a>
      </div>
    </Panel>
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
