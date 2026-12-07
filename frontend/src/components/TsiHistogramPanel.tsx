import { Chart } from "../charts/Chart";
import { Empty, Note, Panel } from "./Panels";

import { tx } from "../i18n/tx";
const OWN_COLOR = "#4f7cff";
const RIVAL_COLOR = "#e5484d";

export interface TsiHistogramData {
  grid: number[];
  ownDensity: number[];
  rivalDensity: number[];
  ownValues: number[];
  rivalValues: number[];
}

/**
 * Histograma KDE superpuesto (propia plantilla vs. otra) con los controles
 * de TSI/log y once titular / plantilla completa. Compartido
 * entre la ficha de un rival puntual y la comparativa de toda la liga: es el
 * mismo motor (`tsi_kde_comparison`) mirando a un solo equipo o a varios.
 */
export function TsiHistogramPanel({
  title,
  meta = "",
  rivalLabel,
  histogram: h,
  logTsi,
  onLogTsiChange,
  top11,
  onTop11Change,
  noteSuffix,
}: {
  title: string;
  meta?: string;
  rivalLabel: string;
  histogram: TsiHistogramData;
  logTsi: boolean;
  onLogTsiChange: (v: boolean) => void;
  top11: boolean;
  onTop11Change: (v: boolean) => void;
  noteSuffix: string;
}) {
  const maxDensity = Math.max(1e-9, ...h.ownDensity, ...h.rivalDensity);
  const rugY = -maxDensity * 0.06;
  const inicioDelEje = logTsi ? inicioLogaritmico(h, maxDensity) : 0;

  return (
    <Panel title={title} meta={meta}>
      <div className="flex flex-wrap items-center gap-3 border-b border-[var(--border)] px-4 py-3">
        <div className="flex overflow-hidden rounded border border-[var(--border)] text-xs">
          <button
            className={`px-3 py-1 ${!logTsi ? "bg-[var(--accent)] text-white" : "bg-[var(--surface)]"}`}
            onClick={() => onLogTsiChange(false)}
          >
            TSI
          </button>
          <button
            className={`px-3 py-1 ${logTsi ? "bg-[var(--accent)] text-white" : "bg-[var(--surface)]"}`}
            onClick={() => onLogTsiChange(true)}
          >
            {tx("Log(TSI+1)")}
          </button>
        </div>
        <div className="flex overflow-hidden rounded border border-[var(--border)] text-xs">
          <button
            className={`px-3 py-1 ${!top11 ? "bg-[var(--accent)] text-white" : "bg-[var(--surface)]"}`}
            onClick={() => onTop11Change(false)}
          >
            {tx("Plantilla completa")}
          </button>
          <button
            className={`px-3 py-1 ${top11 ? "bg-[var(--accent)] text-white" : "bg-[var(--surface)]"}`}
            onClick={() => onTop11Change(true)}
          >
            {tx("Los 11 mejores")}
          </button>
        </div>
      </div>
      {h.ownValues.length === 0 && h.rivalValues.length === 0 ? (
        <Empty>{tx("Sin jugadores para comparar.")}</Empty>
      ) : (
        <Chart
          ariaLabel={tx("Distribución de TSI, propia vs. otra, superpuestas")}
          height={300}
          option={{
            legend: { data: [tx("Tu plantilla"), rivalLabel], bottom: 0 },
            grid: {
              left: 48,
              right: 16,
              top: 28,
              bottom: 56,
              containLabel: true,
            },
            xAxis: {
              type: "value",
              name: logTsi ? "log(TSI + 1)" : "TSI",
              nameLocation: "middle",
              nameGap: 28,
              // El suavizado alarga la curva por debajo de cero y el eje
              // llegaba a -50.000: no hay TSI negativo. En logaritmo, en
              // cambio, empezar en 0 dejaba dos tercios del ancho vacíos: los
              // datos arrancan cerca de 9 (2026-12-07, pedido del usuario).
              min: inicioDelEje,
            },
            yAxis: { type: "value", show: false },
            tooltip: {
              trigger: "item",
              formatter: (p: unknown) => {
                const item = p as {
                  seriesName: string;
                  value: [number, number];
                };
                return `${item.seriesName}<br/>${item.value[0].toFixed(2)}`;
              },
            },
            series: [
              {
                name: tx("Tu plantilla"),
                type: "line",
                data: h.grid.map((x, i) => [x, h.ownDensity[i]]),
                smooth: true,
                symbol: "none",
                // Sin esto la leyenda toma el color de la paleta y no el de la
                // curva: el rival salía verde en la leyenda y rojo en la gráfica.
                itemStyle: { color: OWN_COLOR },
                lineStyle: { width: 2, color: OWN_COLOR },
                areaStyle: { color: OWN_COLOR, opacity: 0.32 },
                z: 2,
              },
              {
                name: rivalLabel,
                type: "line",
                data: h.grid.map((x, i) => [x, h.rivalDensity[i]]),
                smooth: true,
                symbol: "none",
                itemStyle: { color: RIVAL_COLOR },
                lineStyle: { width: 2, color: RIVAL_COLOR },
                areaStyle: { color: RIVAL_COLOR, opacity: 0.32 },
                z: 1,
              },
              {
                name: tx("Tu plantilla"),
                type: "scatter",
                data: h.ownValues.map((v) => [v, rugY]),
                symbolSize: 6,
                itemStyle: { color: OWN_COLOR, opacity: 0.7 },
                tooltip: { formatter: () => "" },
                z: 3,
              },
              {
                name: rivalLabel,
                type: "scatter",
                data: h.rivalValues.map((v) => [v, rugY]),
                symbolSize: 6,
                itemStyle: { color: RIVAL_COLOR, opacity: 0.7 },
                tooltip: { formatter: () => "" },
                z: 3,
              },
            ],
          }}
        />
      )}
      <Note>
        {tx(
          "Las curvas están suavizadas; los puntos en la base son cada jugador real:",
        )}{" "}
        {h.ownValues.length} {tx("propios y")} {h.rivalValues.length}{" "}
        {noteSuffix}.
      </Note>
    </Panel>
  );
}

/** Dónde empieza el eje en logaritmo: el entero de debajo del primer punto
 *  donde alguna curva ya se ve (1 % de la altura máxima) o del primer
 *  jugador, lo que llegue antes. Nunca por debajo de 0. */
function inicioLogaritmico(h: TsiHistogramData, maxDensity: number): number {
  const umbral = maxDensity * 0.01;
  const visible = h.grid.find(
    (_, i) =>
      (h.ownDensity[i] ?? 0) > umbral || (h.rivalDensity[i] ?? 0) > umbral,
  );
  const candidatos = [...h.ownValues, ...h.rivalValues];
  if (visible != null) candidatos.push(visible);
  if (candidatos.length === 0) return 0;
  return Math.max(0, Math.floor(Math.min(...candidatos)));
}
