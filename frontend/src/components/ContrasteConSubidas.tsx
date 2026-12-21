import { Chart } from "../charts/Chart";
import {
  histogramaDeErrorOption,
  type EscalaDelError,
} from "../charts/chartOptions";
import { tx } from "../i18n/tx";
import { Kpi } from "./Panels";

/** Una subida observada contra lo que predecía la fórmula. */
export interface SubidaContrastada {
  subida: string;
  observado: string;
  predicho: string;
  error: string;
}

/** El contraste de una fórmula con las subidas que ya ocurrieron: cuánto falla
 *  de media y como mucho, de qué lado cae el error, y dónde.
 *
 *  Nació dentro de la fórmula de entrenamiento. Es su propio componente desde
 *  el 2026-12-21, cuando el usuario pidió el mismo análisis para Experiencia:
 *  dos copias acabarían siendo dos análisis distintos.
 *
 *  EL HISTOGRAMA DEL ERROR (2026-11-01, pedido del usuario: «sería bonito»).
 *  Va entre los números y la tabla porque es lo que los une: la media dice
 *  cuánto se falla, la tabla dice dónde, y esto dice de qué lado.
 *
 *  CON SIGNO: a la izquierda las subidas que costaron más de lo previsto, a
 *  la derecha las que llegaron antes. El error absoluto de los KPIs no puede
 *  enseñar eso, y es lo único que un histograma añade a dos números.
 *
 *  Y NO SIRVE PARA AJUSTAR NADA: las dos fórmulas son externas y se
 *  contrastan, no se reajustan con esto. */
export function ContrasteConSubidas({
  errorMedio,
  errorMaximo,
  unidad,
  errores,
  escala,
  ariaLabel,
  filas,
}: {
  errorMedio: number | null;
  errorMaximo: number | null;
  unidad: string;
  /** Con signo: predicho menos observado. */
  errores: number[];
  escala?: EscalaDelError;
  ariaLabel: string;
  filas: SubidaContrastada[];
}) {
  return (
    <>
      <div className="mt-3 grid gap-3 sm:grid-cols-3">
        <Kpi label={tx("Subidas comparadas")} value={String(filas.length)} />
        <Kpi
          label={tx("Error medio")}
          value={errorMedio == null ? "-" : `${errorMedio} ${unidad}`}
          tone="positive"
        />
        <Kpi
          label={tx("Error máximo")}
          value={errorMaximo == null ? "-" : `${errorMaximo} ${unidad}`}
        />
      </div>
      <div className="mt-3">
        <div className="flex items-baseline justify-between">
          <span className="text-xs font-medium">{tx("Reparto del error")}</span>
          <span className="text-[11px] text-[var(--muted)]">
            {tx("← costó más · llegó antes →")}
          </span>
        </div>
        <Chart
          option={histogramaDeErrorOption(errores, escala)}
          height={160}
          ariaLabel={ariaLabel}
        />
        {filas.length < 5 && (
          <p className="text-[11px] text-[var(--muted)]">
            {tx(
              "Con tan pocas subidas el reparto es una anécdota, no una medida: cada sincronización con subidas nuevas lo va llenando.",
            )}
          </p>
        )}
      </div>
      <table className="mt-3 w-full text-xs">
        <thead className="text-[var(--muted)]">
          <tr className="text-left">
            <th className="py-1">{tx("Subida")}</th>
            <th className="py-1 text-right">{tx("Observado")}</th>
            <th className="py-1 text-right">{tx("Predicho")}</th>
            <th className="py-1 text-right">{tx("Error")}</th>
          </tr>
        </thead>
        <tbody className="tabular-nums">
          {filas.map((f, i) => (
            <tr key={i} className="border-t border-[var(--border)]">
              <td className="py-1">{f.subida}</td>
              <td className="py-1 text-right">{f.observado}</td>
              <td className="py-1 text-right">{f.predicho}</td>
              <td className="py-1 text-right">{f.error}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
