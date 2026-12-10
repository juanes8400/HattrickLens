import { useState } from "react";
import { Link } from "react-router-dom";
import { BarraDePrediccion } from "../components/BarraDePrediccion";
import { EnlaceATransparencia } from "../components/EnlaceATransparencia";
import { Column, DataTable } from "../components/DataTable";
import {
  ErrorState,
  Kpi,
  Loading,
  Note,
  Panel,
  ProjectionPanel,
  SinDatos,
} from "../components/Panels";
import { Tabs, PanelDePestanas } from "../components/Tabs";
import { PitchZoneMethodSelector } from "../components/PitchZoneMethodSelector";
import {
  PITCH_ZONE_METHODS,
  SUBMITTED_METHOD,
} from "../components/pitchZoneMethods";
import { useCup } from "../hooks/useTeam";
import { date, money, number } from "../hooks/useFormat";
import type {
  Cup,
  CupHistoryRow,
  CupLadderRound,
  CupLadderStep,
  CupNextMatch,
  CupPenaltyCandidate,
  CupPrizeStage,
  CupReadinessVariant,
  PitchZoneMethod,
} from "../services/api";

import { tx } from "../i18n/tx";
type CupSection = "resumen" | "preparacion" | "historial";

export function CupPage() {
  // LOS MISMOS DOS SELECTORES QUE LA FICHA DE RIVAL (2026-09-09, pedido del
  // usuario: «hereda también esos selectores»). Uno por lado: lo que quieres
  // saber de ti no tiene por qué ser lo mismo que quieres saber del rival, y
  // de tu lado existe además la alineación ya enviada.
  const [metodoPropio, setMetodoPropio] =
    useState<PitchZoneMethod>("submitted");
  const [metodoRival, setMetodoRival] = useState<PitchZoneMethod>("average");
  const { data, isLoading, isError, error } = useCup(metodoPropio, metodoRival);
  const nextOpponentId = data?.nextMatches[0]?.opponentHtTeamId ?? null;
  // Oficiales, dicho a las claras. Antes iba `false` y se apoyaba en que el
  // otro toggle abría en amistosos: un rival de Copa descrito por sus
  // amistosos. Desde que los dos son un selector excluyente eso ya no se
  // sostiene solo, y tampoco debería haberse sostenido nunca.
  const [section, setSection] = useState<CupSection>("resumen");

  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data) return <SinDatos />;

  const next = data.nextMatches[0];
  const statusTone = data.status.stillInCup ? "positive" : "danger";

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-semibold">{tx("Copa")}</h1>
            <Badge tone={data.status.stillInCup ? "positive" : "muted"}>
              {data.status.stillInCup
                ? tx("En competencia")
                : tx("Participación cerrada")}
            </Badge>
            <Badge>{data.status.scopeLabel}</Badge>
            <Badge>{data.status.tierLabel}</Badge>
          </div>
          <p className="mt-1 text-sm text-[var(--muted)]">
            {data.currentCupName ?? tx("Historial de Copa")}
          </p>
        </div>
        <div className="text-right text-xs text-[var(--muted)]">
          <div>
            {tx("Estado:")}{" "}
            {data.status.source === "teamdetails"
              ? tx("confirmado por Hattrick")
              : tx("calendario")}
          </div>
          {data.status.nextCupMatchDate && (
            <div>
              {tx("Jornada de Copa:")} {date(data.status.nextCupMatchDate)}
            </div>
          )}
        </div>
      </header>

      <Tabs
        grupo="copa"
        tabs={[
          { key: "resumen", label: tx("Resumen") },
          { key: "preparacion", label: tx("Preparación") },
          { key: "historial", label: tx("Historial") },
        ]}
        active={section}
        onChange={setSection}
      />

      <PanelDePestanas grupo="copa" activa={section} className="space-y-4">
        {section === "resumen" && (
          <>
            {/* Eliminado significa que NADA de lo que sigue está en juego.
                Hasta el 2026-08-31 la pestaña se pintaba igual estuvieras
                dentro o fuera: enseñaba el camino al título, el próximo
                cruce y una probabilidad de avanzar «que se activará cuando
                Hattrick publique el rival» --y no se iba a activar nunca--. */}
            {/* ELIMINADO: UNA TARJETA Y NADA MÁS (2026-09-13). Quedaban cinco
                tarjetas con «, », el cuadro de premios entero y una
                probabilidad de avanzar «participación cerrada»: todo lo que
                ya no está en juego, enseñado como si lo estuviera. */}
            {data.status.stillInCup ? (
              <>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5 [&>*]:min-w-0">
                  <Kpi
                    label={tx("Estado")}
                    value={
                      data.status.stillInCup ? tx("Seguimos") : tx("Eliminado")
                    }
                    hint={data.status.cupName ?? tx("sin Copa activa")}
                    tone={statusTone}
                  />
                  <Kpi
                    label={tx("Instancia actual")}
                    value={data.status.stageLabel ?? "-"}
                    hint={
                      data.status.officialRound != null
                        ? tx("ronda oficial {{v0}}", {
                            v0: data.status.officialRound,
                          })
                        : tx("ronda oficial pendiente de sincronizar")
                    }
                  />
                  <Kpi
                    label={
                      data.status.stillInCup
                        ? tx("Camino al título")
                        : tx("Llegaste hasta")
                    }
                    value={
                      !data.status.stillInCup
                        ? (data.status.stageLabel ?? "-")
                        : data.goal.winsToTitle != null
                          ? tx("{{v0}} victorias", {
                              v0: data.goal.winsToTitle,
                            })
                          : "-"
                    }
                    hint={
                      data.status.stillInCup
                        ? tx("desde la instancia actual")
                        : tx("la instancia donde se acabó")
                    }
                  />
                  <Kpi
                    label={
                      data.status.stillInCup
                        ? tx("Premio mínimo actual")
                        : tx("Premio conseguido")
                    }
                    value={
                      data.goal.trophyOnly
                        ? tx("Trofeo")
                        : data.goal.securedAmount > 0
                          ? money(data.goal.securedAmount, data.currency)
                          : tx("Aún ninguno")
                    }
                    hint={
                      data.status.stillInCup
                        ? tx("si la participación terminara en esta instancia")
                        : tx("lo que dejó la participación")
                    }
                  />
                  {/* Sin copa viva no hay «próximo cruce» que esperar: el hueco
                  se cambia por la fecha en que se acabó. */}
                  <Kpi
                    label={
                      data.status.stillInCup
                        ? tx("Próximo cruce")
                        : tx("Participación")
                    }
                    value={
                      data.status.stillInCup
                        ? (next?.opponent ?? "-")
                        : tx("Cerrada")
                    }
                    hint={
                      data.status.stillInCup
                        ? next
                          ? `${date(next.date)} · ${next.venueLabel}`
                          : tx("sin partido programado")
                        : tx("hasta la próxima temporada")
                    }
                  />
                </div>

                {data.prizeTable.length > 0 && (
                  <Panel
                    title={
                      data.status.stillInCup
                        ? tx("Camino hacia la meta")
                        : tx("El cuadro de premios")
                    }
                    meta={
                      data.status.stillInCup
                        ? undefined
                        : tx("referencia: ya no hay nada que recorrer")
                    }
                  >
                    <PrizeRoad
                      stages={data.prizeTable}
                      currency={data.currency}
                    />
                  </Panel>
                )}

                {data.scenarios && data.status.stillInCup && (
                  <Panel title={tx("Qué ocurre con el próximo resultado")}>
                    <ResultRoutes data={data} />
                  </Panel>
                )}

                {nextOpponentId != null ? (
                  <ProjectionPanel
                    title={tx("Probabilidad de avanzar vs. {{v0}}", {
                      v0: next?.opponent ?? "el rival",
                    })}
                    meta={
                      data.prediction
                        ? tx("modelo de zonas · sin empate: hay prórroga")
                        : tx("sin datos con los que predecir")
                    }
                  >
                    {data.prediction ? (
                      <div className="space-y-3 p-4">
                        {/* Los dos mandos, arriba del todo: son lo que mueve la
                        barra que viene debajo. */}
                        <div className="grid gap-2 sm:grid-cols-2">
                          <div className="rounded border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2">
                            <div className="text-[10px] uppercase text-[var(--muted)]">
                              {tx("Tu fuente")}
                            </div>
                            <PitchZoneMethodSelector
                              method={data.prediction.metodoPropio}
                              onMethodChange={setMetodoPropio}
                              options={[
                                SUBMITTED_METHOD,
                                ...PITCH_ZONE_METHODS,
                              ]}
                              noDisponibles={
                                data.readiness.referenceVariants.some(
                                  (v) => v.mode === "submitted",
                                )
                                  ? []
                                  : ["submitted"]
                              }
                            />
                          </div>
                          <div className="rounded border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2">
                            <div className="text-[10px] uppercase text-[var(--muted)]">
                              {tx("Fuente rival")}
                            </div>
                            <PitchZoneMethodSelector
                              method={data.prediction.metodoRival}
                              onMethodChange={setMetodoRival}
                            />
                          </div>
                        </div>
                        <div className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
                          <span>
                            <span className="font-medium">{data.teamName}</span>
                            <span className="mx-2 text-[var(--muted)]">
                              {tx("vs")}
                            </span>
                            <span>{next?.opponent}</span>
                          </span>
                          <span className="text-xs text-[var(--muted)]">
                            {tx("goles esperados")}{" "}
                            {data.prediction.expectedOwnGoals} –{" "}
                            {data.prediction.expectedRivalGoals}{" "}
                            {tx("· resultado más probable")}{" "}
                            {data.prediction.mostLikelyScore}
                          </span>
                        </div>
                        {/* Sin tramo de empate: en Copa hay prórroga y penaltis,
                        alguien pasa. Enseñar un empate sería enseñar algo
                        imposible, medido: 0 empates en 862 partidos. */}
                        <BarraDePrediccion
                          tuLabel={data.teamName}
                          tuValor={data.prediction.ownProbability}
                          rivalLabel={next?.opponent ?? tx("el rival")}
                          rivalValor={data.prediction.rivalProbability}
                        />
                        <p className="prosa text-xs leading-relaxed text-[var(--muted)]">
                          {tx("Comparando zona por zona")}{" "}
                          {data.prediction.indirectasPrestadas
                            ? tx("tu alineación enviada")
                            : tx("tus {{v0}} partido(s) oficiales", {
                                v0: data.prediction.ownMatches,
                              })}{" "}
                          {tx("contra sus {{v0}} partido(s) oficiales", {
                            v0: data.prediction.rivalMatches,
                          })}
                          {tx(
                            ". Es la misma predicción que su ficha en Rivales",
                          )}
                          {tx(
                            ". El empate se reparte entre los dos porque en Copa alguien tiene que pasar. Tiene en cuenta la táctica, estimada; no sabe de bajas.",
                          )}{" "}
                          <EnlaceATransparencia
                            seccion="pronostico"
                            calculo="pronostico-resumen"
                          />
                        </p>
                        {/* AQUÍ VIVÍA EL AVISO DE «SE HAN LEÍDO LOS DE LIGA».
                        Copa resumía sólo partidos de Copa y caía a la Liga
                        cuando no había. Desde el 2026-11-09 pinta la
                        predicción de la ficha de rival --«debe ser la misma de
                        si me voy a Rivales»--, que resume los oficiales de
                        cada lado sin separar competiciones: ya no hay una
                        fuente peor que avisar. */}
                        {/* Aquí iba un aviso, en color de alerta, cada vez que
                        había órdenes enviadas: las dos acciones indirectas a
                        balón parado salen del promedio de lo ya jugado. Se
                        quitó el 2026-12-07 (letra pequeña que sobraba); la
                        explicación sigue en Transparencia. */}
                      </div>
                    ) : (
                      /* YA NO HAY MODELO POR TSI (2026-11-05, pedido del
                      usuario: «no debe ser predicho el resultado como se hacía
                      antes con TSI sino con el método actual de las Poisson»).
                      Aquí caía una estimación por suma de TSI, sin calibrar y
                      sin zonas, que se parecía a una predicción sin serlo.

                      Con el respaldo por Liga en el servidor, llegar hasta aquí
                      significa que de verdad no hay con qué: sin sesión de
                      Hattrick, o sin un solo partido con el que resumir a
                      alguno de los dos. Un hueco honesto, y dicho. */
                      <div className="p-4">
                        <div className="text-lg font-semibold">
                          {tx("Sin predicción")}
                        </div>
                        <p className="prosa mt-2 text-xs leading-relaxed text-[var(--muted)]">
                          {tx(
                            "Hace falta una sesión de Hattrick activa y al menos un partido de alguno de los dos equipos con el que medir sus zonas. La fecha y el rival de arriba sí son datos sincronizados; aquí no se pone un número inventado para rellenar el hueco.",
                          )}
                        </p>
                      </div>
                    )}
                  </ProjectionPanel>
                ) : (
                  <Panel
                    title={tx("Probabilidad de avanzar")}
                    meta={
                      data.status.stillInCup
                        ? tx("sin rival confirmado")
                        : tx("participación cerrada")
                    }
                  >
                    <Note>
                      {data.status.stillInCup
                        ? tx(
                            "Se activará cuando Hattrick publique el próximo cruce.",
                          )
                        : tx(
                            "No hay más cruces: la participación terminó esta temporada.",
                          )}
                    </Note>
                  </Panel>
                )}
              </>
            ) : (
              <TarjetaDeEliminacion data={data} />
            )}

            <Panel
              title={tx("Impacto del tipo de Copa")}
              meta={tx("reglas aplicadas a esta competición")}
            >
              <div className="grid gap-px bg-[var(--border)] sm:grid-cols-3">
                <ImpactFact
                  label={tx("Experiencia")}
                  value={tx("{{v0}}× Liga", {
                    v0: data.impact.experienceMultiplierVsLeague,
                  })}
                  detail={tx("{{v0}} puntos por 90 minutos", {
                    v0: data.impact.experiencePointsPer90,
                  })}
                />
                <ImpactFact
                  label={tx("Club")}
                  value={
                    data.impact.affectsClubMood
                      ? tx("Efecto completo")
                      : tx("Como amistoso")
                  }
                  detail={tx("espíritu, confianza y aficionados")}
                />
                <ImpactFact
                  label={tx("Lesiones")}
                  value={tx("Impacto completo")}
                  detail={data.impact.injuryEffect}
                />
              </div>
            </Panel>
          </>
        )}

        {section === "preparacion" && (
          <>
            <Panel
              title={tx("Próximo partido")}
              meta={tx("fecha y rival confirmados por Hattrick")}
            >
              <NextMatchesPanel matches={data.nextMatches} />
            </Panel>

            <ReferenceElevenPanels data={data} />
          </>
        )}

        {section === "historial" && (
          <>
            <div className="grid items-start gap-4 xl:grid-cols-2">
              <Panel
                title={tx("Economía observada de Copa")}
                meta={tx("público real · taquilla calculada")}
              >
                <div className="grid gap-3 p-4 sm:grid-cols-2">
                  <MiniMetric
                    label={tx("Mejor entrada")}
                    value={number(data.economy.bestAttendance)}
                    detail={tx("{{v0}} partido(s) de local medidos", {
                      v0: data.economy.observedHomeMatches,
                    })}
                  />
                  <MiniMetric
                    label={tx("Taquilla observada")}
                    value={money(data.economy.observedGrossGate, data.currency)}
                    detail={
                      data.economy.awayMatchesWithGate > 0
                        ? tx("{{v0}} partido(s), {{v1}} de ellos fuera", {
                            v0: data.economy.matchesWithGate,
                            v1: data.economy.awayMatchesWithGate,
                          })
                        : tx("{{v0}} partido(s) en casa", {
                            v0: data.economy.matchesWithGate,
                          })
                    }
                  />
                  <MiniMetric
                    label={tx("Tu participación")}
                    value={money(data.economy.observedShare, data.currency)}
                    detail={tx(
                      "{{v0}}% de lo tuyo en casa y {{v1}}% de lo del rival fuera",
                      {
                        v0: data.economy.sharePercent,
                        v1: 100 - data.economy.sharePercent,
                      },
                    )}
                  />
                  <MiniMetric
                    label={tx("Media de público")}
                    value={number(data.economy.averageAttendance)}
                    detail={tx("{{v0}} espectadores en total", {
                      v0: number(data.economy.observedAttendance),
                    })}
                  />
                </div>
              </Panel>
            </div>

            {data.ladder.length > 0 && (
              <Panel
                title={tx("Trayectoria de la temporada")}
                meta={
                  tx("copas y partidos realmente sincronizados") +
                  (data.seriesName
                    ? tx(" · tú: {{v0}}", { v0: data.seriesName })
                    : "")
                }
              >
                {/* El único aviso que sobrevive aquí: aparece sólo cuando la
                    ronda que dice Hattrick y la que sale de contar estos
                    partidos no coinciden, y explica un hueco que se VE en el
                    panel de al lado (una copa con menos partidos de los que
                    de verdad se jugaron). */}
                {data.status.countedRounds != null &&
                  data.status.officialRound != null &&
                  data.status.countedRounds !== data.status.officialRound && (
                    <p className="prosa border-b border-[var(--border)] px-4 py-3 text-xs leading-relaxed text-[var(--warning)]">
                      {tx("Vas por la ronda")} {data.status.officialRound}{" "}
                      {tx("y aquí sólo hay")} {data.status.countedRounds}
                      {tx(
                        ": faltan partidos por sincronizar y la trayectoria se queda corta hasta que la próxima sincronización los rescate.",
                      )}
                    </p>
                  )}
                <Ladder steps={data.ladder} />
              </Panel>
            )}

            <Panel
              title={tx("Historial")}
              meta={
                tx("{{v0}} partido(s) jugados esta temporada", {
                  v0: data.history.length,
                }) +
                (data.seriesName
                  ? tx(" · tú: {{v0}}", { v0: data.seriesName })
                  : "")
              }
            >
              <HistoryTable data={data} />
            </Panel>
          </>
        )}
      </PanelDePestanas>
    </div>
  );
}

function Badge({
  children,
  tone = "accent",
}: {
  children: React.ReactNode;
  tone?: "accent" | "positive" | "muted";
}) {
  const classes = {
    accent:
      "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]",
    positive:
      "border-[var(--positive)] bg-[color-mix(in_srgb,var(--positive)_12%,transparent)] text-[var(--positive)]",
    muted: "border-[var(--border)] bg-[var(--surface-2)] text-[var(--muted)]",
  };
  return (
    <span
      className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${classes[tone]}`}
    >
      {children}
    </span>
  );
}

function PrizeRoad({
  stages,
  currency,
}: {
  stages: CupPrizeStage[];
  currency: string;
}) {
  return (
    <div className="overflow-x-auto p-4">
      <div className="flex min-w-max items-stretch gap-2">
        {stages.map((stage, index) => {
          const current = stage.status === "current";
          const passed = stage.status === "passed";
          return (
            <div key={stage.stage} className="flex items-center gap-2">
              <div
                className={`w-36 rounded-lg border p-3 ${
                  current
                    ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                    : passed
                      ? "border-[var(--positive)] bg-[color-mix(in_srgb,var(--positive)_8%,transparent)]"
                      : "border-[var(--border)] bg-[var(--surface-2)]"
                }`}
              >
                <div
                  className={`text-[10px] font-semibold uppercase tracking-wide ${current ? "text-[var(--accent)]" : passed ? "text-[var(--positive)]" : "text-[var(--muted)]"}`}
                >
                  {current
                    ? tx("Estás aquí")
                    : passed
                      ? tx("Superado")
                      : stage.winsNeeded != null
                        ? tx("A {{v0}} victoria(s)", { v0: stage.winsNeeded })
                        : tx("Meta")}
                </div>
                <div className="mt-1 text-sm font-semibold">{stage.stage}</div>
                <div className="mt-2 text-xs tabular-nums text-[var(--muted)]">
                  {stage.trophyOnly
                    ? tx("Trofeo · sin premio monetario")
                    : money(stage.amount, currency)}
                </div>
              </div>
              {index < stages.length - 1 && (
                <span className="text-lg text-[var(--muted)]">→</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function ResultRoutes({ data }: { data: Cup }) {
  if (!data.scenarios) return null;
  return (
    <div className="grid gap-3 p-4 md:grid-cols-2">
      <div className="rounded-lg border border-[var(--positive)] bg-[color-mix(in_srgb,var(--positive)_7%,transparent)] p-4">
        <div className="text-xs font-semibold uppercase tracking-wide text-[var(--positive)]">
          {tx("Si ganamos")}
        </div>
        <div className="mt-2 text-lg font-semibold">
          {data.scenarios.win.nextStage ?? tx("Siguiente paso")}
        </div>
        <p className="mt-1 text-sm text-[var(--muted)]">
          {data.scenarios.win.description}
        </p>
        {data.scenarios.win.prizeAmount > 0 && (
          <div className="mt-3 text-xs tabular-nums text-[var(--positive)]">
            {tx("Meta económica:")}{" "}
            {money(data.scenarios.win.prizeAmount, data.currency)}
          </div>
        )}
      </div>
      <div className="rounded-lg border border-[var(--border)] bg-[var(--surface-2)] p-4">
        <div className="text-xs font-semibold uppercase tracking-wide text-[var(--muted)]">
          {tx("Si perdemos")}
        </div>
        <div className="mt-2 text-lg font-semibold">
          {data.scenarios.loss.continues === true
            ? data.scenarios.loss.destination
            : data.scenarios.loss.continues === false
              ? tx("Fin de la trayectoria")
              : tx("Ruta pendiente")}
        </div>
        <p className="mt-1 text-sm text-[var(--muted)]">
          {data.scenarios.loss.description}
        </p>
        {data.scenarios.loss.prizeAmount > 0 && (
          <div className="mt-3 text-xs tabular-nums text-[var(--muted)]">
            {tx("Premio de esta instancia:")}{" "}
            {money(data.scenarios.loss.prizeAmount, data.currency)}
          </div>
        )}
      </div>
    </div>
  );
}

function NextMatchesPanel({ matches }: { matches: CupNextMatch[] }) {
  if (!matches.length)
    return <Note>{tx("No hay ningún partido de Copa programado.")}</Note>;
  return (
    <ul className="divide-y divide-[var(--border)]">
      {matches.map((match) => (
        <li
          key={match.htMatchId}
          className="flex items-center justify-between gap-3 p-4"
        >
          <div>
            <div className="font-medium">
              <Link
                to={`/rivals/${match.opponentHtTeamId}`}
                className="hover:text-[var(--accent)] hover:underline"
              >
                {match.opponent}
              </Link>
            </div>
            <div className="mt-1 text-xs text-[var(--muted)]">
              {date(match.date)} · {match.venueLabel}
              {match.officialRound != null &&
                tx(" · ronda {{v0}}", { v0: match.officialRound })}
            </div>
          </div>
          <Link
            to={`/rivals/${match.opponentHtTeamId}`}
            className="shrink-0 rounded-md border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--muted)] hover:text-[var(--text)]"
          >
            {tx("Analizar rival")}
          </Link>
        </li>
      ))}
    </ul>
  );
}

function ImpactFact({
  label,
  value,
  detail,
}: {
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <div className="bg-[var(--surface)] p-4">
      <div className="text-xs text-[var(--muted)]">{label}</div>
      <div className="mt-1 text-lg font-semibold">{value}</div>
      <div className="mt-1 text-xs text-[var(--muted)]">{detail}</div>
    </div>
  );
}

function MiniMetric({
  label,
  value,
  detail,
}: {
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <div className="rounded-lg bg-[var(--surface-2)] p-3">
      <div className="text-xs text-[var(--muted)]">{label}</div>
      <div className="mt-1 text-xl font-semibold tabular-nums">{value}</div>
      <div className="mt-1 text-[10px] text-[var(--muted)]">{detail}</div>
    </div>
  );
}

/**
 * Las dos tarjetas que dependen del once de referencia, con UN solo selector.
 *
 * 2026-08-19, pedido explícito: el orden de penaltis tiene que moverse con el
 * mismo toggle. Antes el estado vivía dentro de la tarjeta de resistencia y el
 * orden salía de toda la plantilla, así que podía proponer de tirador a
 * alguien que no está en el campo cuando llegan los penaltis.
 */
function ReferenceElevenPanels({ data }: { data: Cup }) {
  const variants = data.readiness.referenceVariants;
  const [mode, setMode] = useState(data.readiness.defaultMode);
  const active = variants.find((v) => v.mode === mode) ?? variants[0];
  return (
    <div className="grid items-start gap-4 xl:grid-cols-2">
      {/* La del rival, justo debajo de la tuya y no tras los penaltis
          (2026-11-27, pedido del usuario): había que bajar mucho para verla. */}
      <div className="space-y-4">
        <ProjectionPanel
          title={tx("Preparación para 120 minutos")}
          meta={tx("elige el once de referencia")}
        >
          <StaminaReadiness
            variants={variants}
            mode={mode}
            onModeChange={setMode}
          />
        </ProjectionPanel>
        <RivalReadinessPanel data={data} />
      </div>
      <ProjectionPanel
        title={tx("Orden orientativo de penaltis")}
        meta={active ? active.label.toLowerCase() : ""}
      >
        <PenaltyOrder
          candidates={
            active?.penaltyCandidates ?? data.readiness.penaltyCandidates
          }
          data={data}
        />
      </ProjectionPanel>
    </div>
  );
}

type ReferenceMode = Cup["readiness"]["defaultMode"];
type VarianteDePreparacion = Omit<CupReadinessVariant, "penaltyCandidates">;

/** La preparación del próximo rival de Copa (2026-11-27, pedido del usuario):
 *  la misma ficha que la tuya, con su propio selector de referencia. */
function RivalReadinessPanel({ data }: { data: Cup }) {
  const rival = data.rivalReadiness;
  const [mode, setMode] = useState<ReferenceMode>(
    rival?.defaultMode ?? "top_tsi",
  );
  if (!rival) return null;
  return (
    <ProjectionPanel
      title={tx("Preparación para 120 minutos de {{v0}}", {
        v0: rival.opponent,
      })}
      meta={tx("tu próximo rival de Copa")}
    >
      <StaminaReadiness
        variants={rival.referenceVariants}
        mode={mode}
        onModeChange={setMode}
      />
    </ProjectionPanel>
  );
}

function StaminaReadiness({
  variants,
  mode,
  onModeChange,
}: {
  variants: VarianteDePreparacion[];
  mode: ReferenceMode;
  onModeChange: (v: ReferenceMode) => void;
}) {
  const active = variants.find((v) => v.mode === mode) ?? variants[0];
  const colors = ["var(--danger)", "var(--warning)", "var(--positive)"];
  if (!active)
    return (
      <Note>
        {tx("No hay jugadores activos para calcular la preparación.")}
      </Note>
    );
  const total =
    active.staminaBands.reduce((sum, band) => sum + band.count, 0) || 1;
  return (
    <div className="p-4">
      {/* Las dos variantes enseñan la MISMA preparación calculada contra otra
          referencia: es un parámetro, no una sección. */}
      {variants.length > 1 && (
        <Tabs
          modo="filtro"
          label={tx("Referencia de la preparación")}
          tabs={variants.map((v) => ({ key: v.mode, label: v.label }))}
          active={mode}
          onChange={(v) => onModeChange(v as ReferenceMode)}
        />
      )}
      <div className="mt-4 flex items-end justify-between gap-3">
        <div>
          <div className="text-xs text-[var(--muted)]">
            {tx("Resistencia media")}
          </div>
          <div className="mt-1 text-3xl font-semibold tabular-nums">
            {active.averageStamina != null
              ? active.averageStamina.toFixed(2)
              : "-"}
            <span className="text-sm text-[var(--muted)]"> / 9</span>
          </div>
        </div>
        <div className="text-right text-xs text-[var(--muted)]">
          {active.mode === "top_tsi" ? (
            <>
              {active.startersCount} {tx("jugadores activos con mayor TSI")}
            </>
          ) : (
            <>
              {tx("vs.")} {active.sourceOpponent}
              {active.sourceDate ? (
                <span className="block">{date(active.sourceDate)}</span>
              ) : null}
            </>
          )}
        </div>
      </div>
      <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-[var(--surface-2)]">
        {active.staminaBands.map((band, index) => (
          <div
            key={band.label}
            style={{
              width: `${(band.count / total) * 100}%`,
              background: colors[index],
            }}
          />
        ))}
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        {active.staminaBands.map((band, index) => (
          <div
            key={band.label}
            className="rounded-lg bg-[var(--surface-2)] p-3"
          >
            <div
              className="text-xl font-semibold tabular-nums"
              style={{ color: colors[index] }}
            >
              {band.count}
            </div>
            <div className="text-xs text-[var(--muted)]">{band.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function PenaltyOrder({
  candidates,
  data,
}: {
  candidates: CupPenaltyCandidate[];
  data: Cup;
}) {
  return (
    <div>
      <ol className="divide-y divide-[var(--border)]">
        {candidates.map((player, index) => (
          <li
            key={player.htPlayerId}
            className="grid grid-cols-[2rem_1fr_auto] items-center gap-2 px-4 py-2.5"
          >
            <span className="text-lg font-semibold tabular-nums text-[var(--accent)]">
              {index + 1}
            </span>
            <div>
              <Link
                to={`/players/${player.htPlayerId}`}
                className="text-sm font-medium hover:text-[var(--accent)] hover:underline"
              >
                {player.name}
              </Link>
              <div className="text-[10px] text-[var(--muted)]">
                BP {player.setPieces} {tx("· Anotación")} {player.scoring}{" "}
                {tx("· Experiencia")} {player.experience}
                {player.technical && tx(" · Técnico")}
                {player.starter && tx(" · En el once")}
              </div>
            </div>
            <span className="tabular-nums text-sm font-semibold">
              {player.readinessIndex.toFixed(2)}
            </span>
          </li>
        ))}
      </ol>
      {data.readiness.goalkeeper && (
        <div className="border-t border-[var(--border)] px-4 py-3 text-xs text-[var(--muted)]">
          {tx("Portero de referencia:")}{" "}
          <Link
            to={`/players/${data.readiness.goalkeeper.htPlayerId}`}
            className="font-medium text-[var(--text)] hover:text-[var(--accent)]"
          >
            {data.readiness.goalkeeper.name}
          </Link>
          {tx(" · Portería {{v0}}", { v0: data.readiness.goalkeeper.keeper })}
        </div>
      )}
    </div>
  );
}

/** La trayectoria como lista de rondas (2026-12-10, la opción B que eligió
 *  el usuario): un punto por ronda --verde ganada, rojo perdida, punteado la
 *  que se saltó, azul la próxima-- unidos por una línea, y entre una copa y
 *  la siguiente, en rojo, dónde se perdió y adónde se pasó. */
function Ladder({ steps }: { steps: CupLadderStep[] }) {
  return (
    <div className="p-4">
      {steps.map((step, index) => {
        const siguiente = steps[index + 1];
        return (
          <div key={`${step.cupLevel}-${step.cupLevelIndex}-${step.fromDate}`}>
            <div className="mb-2 flex flex-wrap items-center gap-2 text-sm font-semibold">
              {step.cupName ?? tx("Nivel {{v0}}", { v0: step.cupLevel })}
              <Badge>{step.tierLabel}</Badge>
            </div>
            <RondasDeLaCopa rounds={step.rounds} />
            {step.champion && (
              <p className="mt-3 rounded-lg border border-[color-mix(in_srgb,var(--positive)_35%,transparent)] bg-[color-mix(in_srgb,var(--positive)_10%,transparent)] px-3 py-2 text-sm font-semibold text-[var(--positive)]">
                🏆{" "}
                {tx("Campeón de la {{v0}}", {
                  v0: step.cupName ?? tx("Nivel {{v0}}", { v0: step.cupLevel }),
                })}
              </p>
            )}
            {siguiente && <Paso desde={step} hacia={siguiente} />}
          </div>
        );
      })}
    </div>
  );
}

function RondasDeLaCopa({ rounds }: { rounds: CupLadderRound[] }) {
  return (
    <div className="relative ml-2.5">
      <div className="absolute top-3.5 bottom-3.5 left-[10px] w-0.5 -translate-x-1/2 bg-[var(--border)]" />
      {rounds.map((r, i) => (
        <div
          key={r.htMatchId ?? `saltada-${r.round ?? i}`}
          className="relative grid grid-cols-[20px_1.75rem_auto_minmax(0,1fr)_auto] items-center gap-x-2 border-b border-[var(--border)] py-1.5 text-sm last:border-b-0"
        >
          <PuntoDeRonda ronda={r} />
          <span
            className={
              r.status === "skipped" ? "text-[var(--muted)]" : undefined
            }
          >
            {r.round != null ? tx("R{{v0}}", { v0: r.round }) : "-"}
          </span>
          <span className="text-xs text-[var(--muted)] tabular-nums">
            {r.status === "skipped" ? "—" : date(r.date)}
          </span>
          {r.status === "skipped" ? (
            <span className="text-xs text-[var(--muted)]">{tx("saltada")}</span>
          ) : (
            <span className="min-w-0">
              <Link
                to={`/rivals/${r.opponentHtTeamId}`}
                className="block truncate hover:text-[var(--accent)] hover:underline"
              >
                {r.isHome ? "" : "@ "}
                {r.opponent}
              </Link>
              {r.opponentSeries && (
                <span className="block text-xs text-[var(--muted)]">
                  {r.opponentSeries}
                </span>
              )}
            </span>
          )}
          {r.status === "played" ? (
            <span
              className={`text-right font-semibold tabular-nums ${
                r.result === "D"
                  ? "text-[var(--danger)]"
                  : r.result === "V"
                    ? "text-[var(--positive)]"
                    : ""
              }`}
            >
              {r.goalsFor}-{r.goalsAgainst}
            </span>
          ) : r.status === "upcoming" ? (
            <span className="text-right text-xs text-[var(--accent)]">
              {tx("próximo")}
            </span>
          ) : (
            <span />
          )}
        </div>
      ))}
    </div>
  );
}

function PuntoDeRonda({ ronda }: { ronda: CupLadderRound }) {
  const clase =
    ronda.status === "skipped"
      ? "border-[1.5px] border-dashed border-[var(--muted)] bg-[var(--surface)]"
      : ronda.status === "upcoming"
        ? "border-2 border-[var(--accent)] bg-[var(--surface)]"
        : ronda.result === "D"
          ? "bg-[var(--danger)]"
          : ronda.result === "V"
            ? "bg-[var(--positive)]"
            : "bg-[var(--muted)]";
  return (
    <span
      className={`relative z-[1] h-3.5 w-3.5 justify-self-center rounded-full ${clase}`}
    />
  );
}

/** Lo que pasó entre dos copas: si la última ronda jugada de la primera fue
 *  una derrota, dónde, adónde se pasó y qué rondas se saltó al entrar. */
function Paso({
  desde,
  hacia,
}: {
  desde: CupLadderStep;
  hacia: CupLadderStep;
}) {
  const jugadas = desde.rounds.filter((r) => r.status === "played");
  const ultima = jugadas[jugadas.length - 1];
  const saltadas = hacia.rounds.filter((r) => r.status === "skipped");
  if (!ultima || ultima.result !== "D" || ultima.round == null)
    return <div className="mb-4" />;
  const destino = hacia.cupName ?? tx("Nivel {{v0}}", { v0: hacia.cupLevel });
  const primera = saltadas[0]?.round ?? 1;
  const ultimaSaltada = saltadas[saltadas.length - 1]?.round ?? saltadas.length;
  const salto =
    saltadas.length === 1
      ? tx(", que te salta la R{{v0}}", { v0: primera })
      : saltadas.length > 1
        ? tx(", que te salta de la R{{v0}} a la R{{v1}}", {
            v0: primera,
            v1: ultimaSaltada,
          })
        : "";
  return (
    <p className="my-3 text-xs text-[var(--danger)]">
      ↓{" "}
      {tx("Perdiste en la R{{v0}} y pasaste a la {{v1}}", {
        v0: ultima.round,
        v1: destino,
      })}
      {salto}
    </p>
  );
}

function HistoryTable({ data }: { data: Cup }) {
  if (!data.history.length)
    return (
      <Note>
        {tx("Todavía no hay partidos de Copa jugados sincronizados.")}
      </Note>
    );
  const columns: Column<CupHistoryRow>[] = [
    {
      key: "date",
      header: tx("Fecha"),
      value: (row) => row.date,
      render: (row) => date(row.date),
    },
    {
      key: "opponent",
      header: tx("Rival"),
      value: (row) => row.opponent,
      render: (row) => (
        <>
          <Link
            to={`/rivals/${row.opponentHtTeamId}`}
            className="hover:text-[var(--accent)] hover:underline"
          >
            {row.isHome ? "" : "@ "}
            {row.opponent}
          </Link>
          {row.opponentSeries && (
            <div className="text-xs text-[var(--muted)]">
              {row.opponentSeries}
            </div>
          )}
        </>
      ),
    },
    {
      key: "result",
      header: tx("Resultado"),
      value: (row) => `${row.goalsFor}-${row.goalsAgainst}`,
      render: (row) => (
        <span
          className={
            row.result === "V"
              ? "tabular-nums text-[var(--positive)]"
              : row.result === "D"
                ? "tabular-nums text-[var(--danger)]"
                : "tabular-nums"
          }
        >
          {row.goalsFor}-{row.goalsAgainst}
        </span>
      ),
    },
    {
      key: "hatstats",
      header: tx("HatStats"),
      align: "right",
      value: (row) => row.hatstats ?? -1,
      render: (row) =>
        row.hatstats == null ? (
          <span className="text-[var(--muted)]">-</span>
        ) : (
          <span>{row.hatstats}</span>
        ),
    },
    {
      key: "round",
      header: tx("Ronda"),
      align: "right",
      value: (row) => row.round ?? -1,
      render: (row) =>
        row.round == null ? (
          <span className="text-[var(--muted)]">-</span>
        ) : (
          <span>{row.round}</span>
        ),
    },
    {
      key: "cupName",
      header: tx("Copa"),
      align: "left",
      value: (row) => row.cupName ?? "",
      render: (row) => (
        <span className="text-[var(--muted)]">{row.cupName ?? "-"}</span>
      ),
    },
  ];
  return (
    <DataTable
      emptyMessage={tx("Todavía no hay partidos de copa jugados.")}
      rows={data.history}
      columns={columns}
      rowKey={(row) => row.htMatchId}
      filterPlaceholder={tx("Filtrar por rival…")}
    />
  );
}

/** Dónde se acabó la Copa: la ronda, el rival, el marcador y la fecha, del
 *  último partido de ESA copa en el historial. */
function TarjetaDeEliminacion({ data }: { data: Cup }) {
  const deEstaCopa = data.history
    .filter(
      (h) => data.status.cupName == null || h.cupName === data.status.cupName,
    )
    .sort((a, b) => a.date.localeCompare(b.date));
  const ultimo = deEstaCopa[deEstaCopa.length - 1] ?? null;
  return (
    <Panel
      title={tx("Eliminado de {{v0}}", {
        v0: data.status.cupName ?? "la Copa",
      })}
    >
      <div className="space-y-2 p-4 text-sm">
        {ultimo ? (
          <p>
            {tx("Eliminado")}
            {ultimo.round != null
              ? tx(" en la ronda {{v0}}", { v0: ultimo.round })
              : ""}{" "}
            {tx("contra")} <b>{ultimo.opponent}</b>,{" "}
            <b className="tabular-nums">
              {ultimo.goalsFor} - {ultimo.goalsAgainst}
            </b>{" "}
            ({ultimo.isHome ? tx("en casa") : tx("fuera")}
            {tx("), el")} {date(ultimo.date)}.
          </p>
        ) : (
          <p>{tx("No quedan cruces esta temporada.")}</p>
        )}
        {data.goal.securedAmount > 0 && (
          <p>
            {tx("Premio conseguido:")}{" "}
            <b className="tabular-nums">
              {money(data.goal.securedAmount, data.currency)}
            </b>
            .
          </p>
        )}
        <p className="text-xs text-[var(--muted)]">
          {tx(
            "No quedan cruces esta temporada. Todos los partidos están en la pestaña Historial.",
          )}
        </p>
      </div>
    </Panel>
  );
}
