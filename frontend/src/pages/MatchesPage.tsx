import { EnlaceATransparencia } from "../components/EnlaceATransparencia";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Chart } from "../charts/Chart";
import {
  facingBarsOption,
  radarOption,
  resultsPieOption,
} from "../charts/chartOptions";
import { Column, DataTable } from "../components/DataTable";
import { MatchSectorMap } from "../components/MatchSectorMap";
import {
  Empty,
  ErrorState,
  Kpi,
  Loading,
  Note,
  Panel,
  SinDatos,
} from "../components/Panels";
import {
  useLastMatchReport,
  useMatchDetail,
  useMatches,
} from "../hooks/useTeam";
import { usePersistido } from "../hooks/usePersistido";
import { PanelDePestanas, Tabs } from "../components/Tabs";
import { ParteDelPartido } from "../components/ParteDelPartido";
import { AutopsiaDelPartido } from "../components/AutopsiaDelPartido";
import type {
  BestRating,
  HomeAwayRow,
  MatchRow,
  Matches,
  RatingSeriesPoint,
} from "../services/api";

import { tx } from "../i18n/tx";
import { terminoOficial } from "../i18n/glosario";
function renderStatOrDash(v: number | null) {
  return v == null ? (
    <span className="text-[var(--muted)]">-</span>
  ) : (
    <span>{v}</span>
  );
}

/**
 * Partidos. HL-071, HL-072, HL-073, HL-075, HL-076.
 *
 * El eje de la pantalla es separar generación de definición. «Llegamos nueve
 * veces y metimos una» y «llegamos tres y metimos dos» son el mismo 1-2 y
 * piden decisiones opuestas: la primera pide un delantero, la segunda pide
 * mediocampo. Un marcador solo no distingue las dos situaciones.
 *
 * Escaleras/Duelos/Torneos/Preparación no aparecen aquí ni en ningún otro
 * lugar de la herramienta, no son partidos oficiales y no hay botón que los
 * reactive (2026-08-12, pedido explícito). El botón que antes los mostraba
 * ahora controla los Amistosos, que sí son partidos reales.
 *
 * DOS PESTAÑAS desde el 2026-11-18, pedido del usuario: «Historial», lo de
 * siempre, y «Último partido», el mismo parte que encabeza Cambios --el
 * resultado contra lo que dijimos antes de jugarlo--. Está en los dos
 * sitios a propósito («que esté en ambas partes»).
 */
export function MatchesPage() {
  const [vista, setVista] = usePersistido<"historial" | "ultimo">(
    "partidos.vista",
    "historial",
  );
  // `?tab=ultimo` abre en «Último partido»: es a donde lleva el parte de
  // Cambios (2026-12-13). Se guarda como la pestaña elegida y se quita de la
  // dirección, para que luego «Historial» se pueda pulsar sin que la URL la
  // vuelva a imponer. Antes de pintar, para no enseñar un instante la otra.
  const [parametros, setParametros] = useSearchParams();
  const pedida = parametros.get("tab");
  useLayoutEffect(() => {
    if (pedida !== "ultimo") return;
    setVista("ultimo");
    setParametros({}, { replace: true });
  }, [pedida, setVista, setParametros]);
  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-xl font-semibold">{tx("Partidos")}</h1>
        <p className="text-sm text-[var(--muted)]">
          {tx("Por qué se ganó o se perdió")}
        </p>
        <EnlaceATransparencia seccion="partidos" calculo="hatstats" />
      </header>
      <Tabs
        grupo="partidos"
        label={tx("Qué partidos se miran")}
        tabs={[
          { key: "historial", label: tx("Historial") },
          { key: "ultimo", label: tx("Último partido") },
        ]}
        active={vista}
        onChange={setVista}
      />
      <PanelDePestanas grupo="partidos" activa={vista} className="space-y-4">
        {vista === "ultimo" ? <UltimoPartido /> : <HistorialDePartidos />}
      </PanelDePestanas>
    </div>
  );
}

/** El parte del último partido jugado, el mismo componente que en Cambios. */
function UltimoPartido() {
  const parte = useLastMatchReport();
  if (parte.isLoading) return <Loading />;
  if (parte.isError) return <ErrorState error={parte.error} />;
  if (parte.data == null)
    return (
      <Panel title={tx("Último partido")}>
        <Empty>
          {tx(
            "Todavía no hay ningún partido jugado. Aparece aquí en cuanto se juegue el primero y sincronices.",
          )}
        </Empty>
      </Panel>
    );
  // El parte de siempre arriba y la autopsia debajo (2026-11-22, decisión
  // del usuario: aunque repita el resultado y lo que dijimos).
  return (
    <div className="space-y-4">
      <ParteDelPartido parte={parte.data} />
      <AutopsiaDelPartido parte={parte.data} />
    </div>
  );
}

function HistorialDePartidos() {
  const [includeFriendlies, setIncludeFriendlies] = useState(false);
  const [season, setSeason] = useState<number | null>(null);
  const { data, isLoading, isError, error } = useMatches(
    includeFriendlies,
    season,
  );
  const [selected, setSelected] = useState<number | null>(null);
  // EL ANÁLISIS VIENE A BUSCARTE (2026-09-20, pedido del usuario). El panel
  // de un partido se abre debajo del historial, así que pulsar una fila de
  // arriba dejaba el análisis a una pantalla larga de distancia y parecía que
  // no había pasado nada. Se puede tener el historial entero a la vista o el
  // análisis pegado a la fila, no las dos cosas; lo que se elige es llevar la
  // vista al análisis en cuanto se abre, que es lo que se acaba de pedir.
  const analisis = useRef<HTMLDivElement>(null);
  // Cuenta las pulsaciones, no sólo qué partido está abierto: volver a pulsar
  // el que ya estaba abierto también tiene que llevar la vista al análisis.
  const [pulsaciones, setPulsaciones] = useState(0);
  const abrir = (htMatchId: number) => {
    setSelected(htMatchId);
    setPulsaciones((n) => n + 1);
  };
  useEffect(() => {
    const panel = analisis.current;
    if (selected == null || !panel) return;
    // DE UN SALTO, SIN ANIMAR: animar un viaje de setecientos partidos no
    // ayuda a nadie a seguir la vista, y así se respeta de paso a quien pide
    // menos movimiento.
    panel.scrollIntoView({ block: "start" });
  }, [selected, pulsaciones]);

  const missingDetails =
    data?.matches.filter((r) => r.hatstats == null).length ?? 0;

  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data) return <SinDatos />;

  return (
    <div className="space-y-4">
      {/* La cabecera envuelve en pantalla estrecha. Antes los controles
          llevaban `shrink-0` dentro de una fila que no envolvía: en un móvil
          sobresalían 110 px y arrastraban la página de lado (2026-08-31). */}
      {/* El título y el enlace a Transparencia subieron a MatchesPage, por
          encima de las pestañas; aquí quedan los controles del historial. */}
      <header className="flex flex-wrap items-start justify-end gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label={tx("Filtrar los partidos por temporada")}
            value={season ?? "all"}
            onChange={(e) =>
              setSeason(
                e.target.value === "all" ? null : Number(e.target.value),
              )
            }
            className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-1.5 text-xs text-[var(--text)]"
          >
            <option value="all">{tx("Todas las temporadas")}</option>
            {data.availableSeasons.map((s) => (
              <option key={s} value={s}>
                {s === data.currentSeason
                  ? tx("Temporada actual ({{v0}})", { v0: s })
                  : tx("Temporada {{v0}}", { v0: s })}
              </option>
            ))}
          </select>
          <button
            onClick={() => setIncludeFriendlies((v) => !v)}
            className={
              includeFriendlies
                ? "rounded-md border border-[var(--accent)] px-3 py-1.5 text-xs text-[var(--accent)]"
                : "rounded-md border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--muted)] hover:text-[var(--text)]"
            }
          >
            {includeFriendlies
              ? tx("Ocultar amistosos")
              : tx("Mostrar amistosos")}
          </button>
          {missingDetails > 0 && (
            // 2026-09-14: ya no hay nada que cargar a mano. Cada
            // sincronización completa una tanda de partidos antiguos hasta
            // terminar; esto sólo dice cuántos faltan.
            <Link
              to="/sync"
              className="rounded-md border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--muted)] hover:border-[var(--accent)] hover:text-[var(--text)]"
            >
              {missingDetails} {tx("sin ratings · se completan al sincronizar")}
            </Link>
          )}
        </div>
      </header>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4 [&>*]:min-w-0">
        <Kpi
          label={tx("Jugados")}
          value={String(data.matchesPlayed)}
          hint={`${data.record} · ${data.seasonLabel}`}
        />
        <Kpi
          label={tx("Goles")}
          value={`${data.goalsFor} : ${data.goalsAgainst}`}
          hint={tx("a favor y en contra · {{v0}}", { v0: data.seasonLabel })}
          tone={data.goalsFor >= data.goalsAgainst ? "positive" : "danger"}
        />
        <Kpi
          label={tx("HatStats medio")}
          value={data.avgHatstats == null ? "-" : data.avgHatstats.toFixed(2)}
          hint={
            data.avgHatstats == null
              ? tx("faltan ratings")
              : tx("mediocampo pesa triple · {{v0}}", { v0: data.seasonLabel })
          }
        />
        <Kpi
          label={tx("Mejor partido")}
          value={data.bestMatch ? String(data.bestMatch.hatstats) : "-"}
          hint={
            data.bestMatch
              ? tx("vs {{v0}} · {{v1}}", {
                  v0: data.bestMatch.opponent,
                  v1: data.seasonLabel,
                })
              : undefined
          }
          tone={data.bestMatch ? "positive" : undefined}
        />
      </div>

      {data.notes.map((n, i) => (
        <Note key={i}>{n}</Note>
      ))}

      <Panel
        title={tx("Resumen")}
        meta={tx("local/visitante y mejores marcas")}
      >
        <ResumenPanel data={data} />
      </Panel>

      <Panel
        title={tx("Conversión")}
        meta={tx("generación frente a definición")}
      >
        <ConversionPanel data={data} />
      </Panel>

      {data.ratingSeries.length > 0 && (
        <Panel
          title={tx("Evolución de los ratings")}
          meta={tx("{{v0}} partidos · tt-ss", { v0: data.ratingSeries.length })}
        >
          <RatingSeriesChart points={data.ratingSeries} />
        </Panel>
      )}

      <Panel
        title={tx("Historial")}
        meta={tx("pulsa un partido para analizarlo")}
      >
        <MatchTable data={data} onSelect={abrir} selected={selected} />
      </Panel>

      {selected != null && (
        // `scroll-mt` deja un respiro entre el borde de arriba y el título
        // del panel cuando la vista aterriza aquí.
        //
        // Y `min-h` PARA QUE EL SALTO LLEGUE. El panel nace con un
        // «Cargando...» de dos líneas: al abrir un partido del final del
        // historial la página ya estaba en su tope y no podía subir más, así
        // que el análisis aterrizaba a media pantalla y al llegar el
        // contenido se quedaba ahí. Reservando una pantalla de alto hay
        // sitio desde el primer momento, y no hace falta recolocar nada
        // después.
        <div ref={analisis} className="min-h-[calc(100vh-5rem)] scroll-mt-4">
          <MatchDetailPanel htMatchId={selected} />
        </div>
      )}
    </div>
  );
}

function ResumenPanel({ data }: { data: Matches }) {
  const homeAwayColumns: Column<HomeAwayRow>[] = [
    { key: "label", header: tx("Ámbito"), value: (r) => r.label },
    {
      key: "played",
      header: tx("Partidos"),
      align: "right",
      value: (r) => r.played,
    },
    { key: "won", header: tx("Ganados"), align: "right", value: (r) => r.won },
    {
      key: "drawn",
      header: tx("Empatados"),
      align: "right",
      value: (r) => r.drawn,
    },
    {
      key: "lost",
      header: tx("Perdidos"),
      align: "right",
      value: (r) => r.lost,
    },
    { key: "gf", header: tx("Gf"), align: "right", value: (r) => r.goalsFor },
    {
      key: "ga",
      header: tx("Gc"),
      align: "right",
      value: (r) => r.goalsAgainst,
    },
  ];
  const bestColumns: Column<BestRating>[] = [
    { key: "label", header: tx("Métrica"), value: (r) => r.label },
    {
      key: "value",
      header: tx("Mejor valor"),
      align: "right",
      value: (r) => r.value,
    },
    { key: "date", header: tx("Fecha"), value: (r) => r.date },
    {
      key: "opponent",
      header: tx("Partido"),
      value: (r) => r.opponent,
      render: (r) => (
        <span>
          {tx("vs")} {r.opponent}
        </span>
      ),
    },
  ];

  return (
    <div className="grid gap-4 p-4 lg:grid-cols-2 [&>*]:min-w-0">
      <div className="space-y-4">
        <DataTable
          emptyMessage={tx(
            "Sin partidos jugados como local ni como visitante.",
          )}
          rows={data.homeAway}
          columns={homeAwayColumns}
          rowKey={(r) => r.scope}
          initialSort="label"
          initialDescending={false}
          filterPlaceholder={tx("Filtrar…")}
        />
        <Chart
          ariaLabel={tx(
            "Distribución de resultados: ganados, empatados y perdidos",
          )}
          option={resultsPieOption(
            data.resultsPie.won,
            data.resultsPie.drawn,
            data.resultsPie.lost,
          )}
          height={220}
        />
      </div>
      <div>
        <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-[var(--muted)]">
          {tx("Mejores calificaciones")}
        </h3>
        {data.bestRatings.length ? (
          <DataTable
            emptyMessage={tx("Sin valoraciones guardadas todavía.")}
            rows={data.bestRatings}
            columns={bestColumns}
            rowKey={(r) => r.metric}
            initialSort="value"
            filterPlaceholder={tx("Filtrar…")}
          />
        ) : (
          <p className="text-xs text-[var(--muted)]">
            {tx("Todavía no hay ratings por sector sincronizados.")}
          </p>
        )}
      </div>
    </div>
  );
}

function ConversionPanel({ data }: { data: Matches }) {
  const c = data.conversion;
  if (!c.ownChances && !c.opponentChances) {
    return (
      <p className="p-4 text-xs text-[var(--muted)]">
        {tx(
          "Todavía no hay ocasiones por zona sincronizadas, así que no se puede calcular la conversión. Llegan con el detalle del partido.",
        )}
      </p>
    );
  }
  return (
    <div className="space-y-4 p-4">
      <div className="grid gap-4 sm:grid-cols-2 [&>*]:min-w-0">
        <div className="rounded-lg border border-[var(--border)] p-3">
          <div className="text-xs text-[var(--muted)]">{tx("Nosotros")}</div>
          <div
            className={
              c.isReliable
                ? "mt-2 text-2xl font-semibold tabular-nums"
                : "mt-2 text-2xl font-semibold tabular-nums text-[var(--muted)]"
            }
          >
            {(c.ownConversion * 100).toFixed(2)}%
          </div>
          <div className="mt-1 text-xs text-[var(--muted)]">
            {c.ownGoals} {tx("de")} {c.ownChances} {tx("ocasiones")}
            {!c.isReliable && (
              <span className="block text-[var(--danger)]">
                {tx("muestra corta: es ruido")}
              </span>
            )}
          </div>
        </div>
        <div className="rounded-lg border border-[var(--border)] p-3">
          <div className="text-xs text-[var(--muted)]">{tx("Rival")}</div>
          <div
            className={
              c.isReliable
                ? "mt-2 text-2xl font-semibold tabular-nums"
                : "mt-2 text-2xl font-semibold tabular-nums text-[var(--muted)]"
            }
          >
            {(c.opponentConversion * 100).toFixed(2)}%
          </div>
          <div className="mt-1 text-xs text-[var(--muted)]">
            {c.opponentGoals} {tx("de")} {c.opponentChances} {tx("ocasiones")}
          </div>
        </div>
      </div>
      <div>
        <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-[var(--muted)]">
          {tx("Ocasiones por zona")}
        </h3>
        {/* Barras enfrentadas desde el centro: por dónde atacas tú a la
            izquierda, por dónde te atacan a la derecha. Antes eran dos barras
            sueltas por zona escaladas al mismo máximo, y comparar obligaba a
            medir dos longitudes separadas y restarlas de cabeza. */}
        <Chart
          ariaLabel={tx(
            "Ocasiones generadas y concedidas por zona de la cancha",
          )}
          height={Math.max(150, c.zones.length * 42)}
          option={facingBarsOption(
            c.zones.map((z) => z.label),
            c.zones.map((z) => z.own),
            c.zones.map((z) => z.opponent),
            "Generadas",
            "Concedidas",
          )}
        />
      </div>
    </div>
  );
}

function RatingSeriesChart({ points }: { points: RatingSeriesPoint[] }) {
  // Dos renglones por partido: la fecha corta arriba y contra quién debajo.
  // Antes el eje traía solo la semana de temporada, y para saber a qué partido
  // correspondía un pico había que abrir el tooltip uno por uno.
  const labels = points.map((p) => {
    const fecha = p.date.slice(5).replace("-", "/");
    return `${fecha}
${p.opponent.length > 14 ? `${p.opponent.slice(0, 13)}…` : p.opponent}`;
  });
  return (
    <Chart
      ariaLabel={tx(
        "Evolución de los ratings de mediocampo, defensa y ataque por partido",
      )}
      option={{
        xAxis: {
          type: "category",
          data: labels,
          axisLabel: {
            fontSize: 10,
            lineHeight: 13,
            interval: 0,
            hideOverlap: true,
          },
        },
        yAxis: { type: "value", splitLine: { lineStyle: { opacity: 0.15 } } },
        tooltip: {
          trigger: "axis",
          formatter: (params: unknown) => {
            const arr = params as { dataIndex: number }[];
            const idx = arr[0]?.dataIndex;
            if (idx == null) return "";
            const p = points[idx];
            if (!p) return "";
            const label = p.seasonWeek ?? p.date;
            return [
              `<b>${label} · vs ${p.opponent}</b>`,
              `${p.result} ${p.goalsFor}-${p.goalsAgainst} · ${p.date}`,
              tx("Medio: {{v0}} · Defensa: {{v1}} · Ataque: {{v2}}", {
                v0: p.midfield,
                v1: p.defence,
                v2: p.attack,
              }),
              `HatStats: ${p.hatstats}`,
            ].join("<br/>");
          },
        },
        legend: { bottom: 0 },
        // `symbol` explícito: cada partido es una observación, no un punto
        // interpolado de una curva continua, y verlos marcados evita leer un
        // tramo recto como si hubiera datos intermedios.
        series: [
          {
            name: terminoOficial("sectores", "Midfield", "Mediocampo"),
            type: "line",
            data: points.map((p) => p.midfield),
            smooth: true,
            symbol: "circle",
            symbolSize: 7,
            showSymbol: true,
          },
          {
            name: terminoOficial("sectores", "Defense", "Defensa"),
            type: "line",
            data: points.map((p) => p.defence),
            smooth: true,
            symbol: "circle",
            symbolSize: 7,
            showSymbol: true,
          },
          {
            name: terminoOficial("sectores", "Attack", "Ataque"),
            type: "line",
            data: points.map((p) => p.attack),
            smooth: true,
            symbol: "circle",
            symbolSize: 7,
            showSymbol: true,
          },
        ],
      }}
      height={320}
    />
  );
}

function MatchTable({
  data,
  onSelect,
  selected,
}: {
  data: Matches;
  onSelect: (id: number) => void;
  selected: number | null;
}) {
  const columns: Column<MatchRow>[] = [
    { key: "date", header: tx("Fecha"), value: (r) => r.date },
    {
      key: "opponent",
      header: tx("Rival"),
      value: (r) => r.opponent,
      render: (r) => (
        <button
          onClick={() => onSelect(r.htMatchId)}
          className={
            selected === r.htMatchId
              ? "text-left font-medium underline"
              : "text-left hover:underline"
          }
        >
          {r.isHome ? "" : "@ "}
          {r.opponent}
        </button>
      ),
    },
    // En copa, cuál: «Copa Cocuy Rubí», no «Copa» (2026-09-14).
    { key: "tournament", header: tx("Torneo"), value: (r) => r.tournament },
    {
      key: "result",
      header: tx("Resultado"),
      value: (r) => `${r.goalsFor}-${r.goalsAgainst}`,
      render: (r) => (
        <span
          className={
            r.result === "V"
              ? "tabular-nums text-[var(--positive)]"
              : r.result === "D"
                ? "tabular-nums text-[var(--danger)]"
                : "tabular-nums"
          }
        >
          {r.goalsFor}-{r.goalsAgainst}
        </span>
      ),
    },
    // Propio antes que rival, y los dos juntos: la comparación que interesa es
    // entre esas dos cifras, y con "Resultado" en medio había que saltársela.
    {
      key: "hatstats",
      header: tx("HatStats propio"),
      align: "right",
      value: (r) => r.hatstats ?? -1,
      render: (r) => renderStatOrDash(r.hatstats),
    },
    {
      key: "hatstatsOpponent",
      header: tx("HatStats rival"),
      align: "right",
      value: (r) => r.hatstatsOpponent ?? -1,
      render: (r) => renderStatOrDash(r.hatstatsOpponent),
    },
  ];
  return (
    <DataTable
      emptyMessage={tx(
        "Ningún partido jugado. Sincroniza para traer el historial.",
      )}
      rows={data.matches}
      columns={columns}
      rowKey={(r) => r.htMatchId}
      filterPlaceholder={tx("Filtrar por rival…")}
    />
  );
}

function MatchDetailPanel({ htMatchId }: { htMatchId: number }) {
  const { data, isLoading, isError } = useMatchDetail(htMatchId);
  if (isLoading)
    return (
      <Panel title={tx("Análisis del partido")}>
        <Loading />
      </Panel>
    );
  if (isError || !data) {
    return (
      <Panel title={tx("Análisis del partido")}>
        <Empty>{tx("Sin ratings por sector.")}</Empty>
      </Panel>
    );
  }

  const indicators = data.sectors.map((s) => ({
    name: s.label,
    max: Math.max(...data.sectors.flatMap((x) => [x.own, x.opponent])) + 4,
  }));

  const hasChances =
    data.ownChances.total > 0 || data.opponentChances.total > 0;

  return (
    <Panel
      title={`${data.isHome ? "vs" : "@"} ${data.opponent} · ${data.score}`}
      meta={data.date}
    >
      <div className="grid gap-4 p-4 lg:grid-cols-2 [&>*]:min-w-0">
        <div className="space-y-4">
          <MatchSectorMap data={data} />
          <Chart
            ariaLabel={tx("Comparativa de ratings por sector frente al rival")}
            option={radarOption(indicators, [
              { name: tx("Nosotros"), value: data.sectors.map((s) => s.own) },
              {
                name: data.opponent,
                value: data.sectors.map((s) => s.opponent),
              },
            ])}
            height={280}
          />
        </div>
        <div className="space-y-3 text-xs leading-relaxed text-[var(--muted)]">
          <p className="text-sm font-medium text-[var(--text)]">
            {data.verdict}
          </p>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <div className="text-[var(--muted)]">{tx("HatStats")}</div>
              <div className="text-lg tabular-nums text-[var(--text)]">
                {data.hatstats}{" "}
                <span className="text-[var(--muted)]">{tx("vs")}</span>{" "}
                {data.hatstatsOpponent}
              </div>
            </div>
            <div>
              <div className="text-[var(--muted)]">{tx("Posesión")}</div>
              <div className="text-lg tabular-nums text-[var(--text)]">
                {data.possession[0]}% / {data.possession[1]}%
              </div>
            </div>
            {hasChances && (
              <div>
                <div className="text-[var(--muted)]">{tx("Conversión")}</div>
                <div className="text-lg tabular-nums text-[var(--text)]">
                  {(data.ownChances.conversion * 100).toFixed(2)}%{" "}
                  <span className="text-[var(--muted)]">{tx("vs")}</span>{" "}
                  {(data.opponentChances.conversion * 100).toFixed(2)}%
                </div>
                <div className="text-[10px] text-[var(--muted)]">
                  {data.ownChances.goals}/{data.ownChances.total}{" "}
                  {tx("ocasiones propias ·")} {data.opponentChances.goals}/
                  {data.opponentChances.total} {tx("rivales")}
                </div>
              </div>
            )}
          </div>
          {data.strengths.length > 0 && (
            <p>
              <b className="text-[var(--positive)]">{tx("Dominamos:")}</b>{" "}
              {data.strengths.join(", ")}.
            </p>
          )}
          {data.weaknesses.length > 0 && (
            <p>
              <b className="text-[var(--danger)]">{tx("Nos superaron en:")}</b>{" "}
              {data.weaknesses.join(", ")}.
            </p>
          )}
          {!data.strengths.length && !data.weaknesses.length && (
            <p>
              {tx(
                "Ningún sector se decidió por más de 10 puntos: partido equilibrado.",
              )}
            </p>
          )}
        </div>
      </div>
    </Panel>
  );
}
