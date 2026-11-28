/** El filtro por clases en fichas (8.10.0, 2026-11-28, pedido del usuario):
 *  una fila por clasificación con todos sus grupos; se marcan los que se
 *  quieran. Arriba, cuando hay algo marcado, la misma franja que el filtrado
 *  cruzado de Transferencias: qué filtra, cuántos quedan y cómo quitarlo. */
import clsx from "clsx";
import i18n from "../../i18n";
import { tx } from "../../i18n/tx";
import type { ClasesDeJugador } from "../../services/api";
import {
  activosDelFiltro,
  alternarGrupo,
  clasificacionesElegibles,
  normalizarFiltro,
  quitarClasificacion,
  SIN_FILTRO,
  type ValorDelFiltro,
} from "./filtro";

/** «Titular o Suplencia», «A, B o C», en el idioma de la app. */
function unidosConO(nombres: string[]): string {
  try {
    return new Intl.ListFormat(i18n.language, {
      type: "disjunction",
    }).format(nombres);
  } catch {
    return nombres.join(" / ");
  }
}

export function FiltroDeClases({
  datos,
  valor,
  onChange,
  id,
  mostrados,
  total,
}: {
  datos: ClasesDeJugador;
  valor: ValorDelFiltro;
  onChange: (v: ValorDelFiltro) => void;
  /** Para atar la ayuda a su grupo de fichas; uno por pantalla. */
  id: string;
  /** Cuántos quedan y de cuántos, para la franja de arriba. */
  mostrados?: number;
  total?: number;
}) {
  const lista = clasificacionesElegibles(datos);
  const marcado = normalizarFiltro(valor);
  const activos = activosDelFiltro(datos, valor);
  if (lista.length === 0) return null;

  return (
    <div className="space-y-2 text-sm">
      {activos.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-[var(--accent)] bg-[var(--surface)] px-3 py-2 text-xs">
          <span className="text-[var(--muted)]">{tx("Filtrado por")}</span>
          {activos.map(({ clasificacion, grupos }) => (
            <button
              key={clasificacion.clave}
              type="button"
              onClick={() =>
                onChange(quitarClasificacion(valor, clasificacion.clave))
              }
              title={tx("Quitar este filtro")}
              className="flex items-center gap-1.5 rounded-full bg-[var(--accent-soft)] px-2.5 py-1 font-medium text-[var(--accent)] hover:opacity-80"
            >
              {`${clasificacion.nombre}: ${unidosConO(grupos.map((g) => g.nombre))}`}
              <span aria-hidden>✕</span>
            </button>
          ))}
          {mostrados != null && total != null && (
            <span className="tabular-nums text-[var(--muted)]">
              {tx("{{v0}} de {{v1}} jugadores", { v0: mostrados, v1: total })}
            </span>
          )}
          <button
            type="button"
            onClick={() => onChange(SIN_FILTRO)}
            className="ml-auto rounded-md border border-[var(--border)] px-2.5 py-1 text-[var(--muted)] hover:text-[var(--text)]"
          >
            {tx("Quitar todos")}
          </button>
        </div>
      )}

      <div
        role="group"
        aria-describedby={`${id}-ayuda`}
        className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5"
      >
        <p id={`${id}-ayuda`} className="mb-1.5 text-xs text-[var(--muted)]">
          {tx("Toca un grupo para filtrar. Puedes marcar varios.")}
        </p>
        <div className="space-y-1.5">
          {lista.map((c) => (
            <div
              key={c.clave}
              className="flex flex-wrap items-center gap-1.5 sm:flex-nowrap"
            >
              <span className="w-full shrink-0 text-xs text-[var(--muted)] sm:w-44">
                {c.nombre}
              </span>
              <div className="flex flex-wrap gap-1.5">
                {/* Sin los grupos vacíos: marcar uno no dejaría a nadie. */}
                {c.grupos
                  .filter((g) => g.jugadores.length > 0)
                  .map((g) => {
                    const on = (marcado[c.clave] ?? []).includes(g.clave);
                    return (
                      <button
                        key={g.clave}
                        type="button"
                        aria-pressed={on}
                        onClick={() =>
                          onChange(alternarGrupo(valor, c.clave, g.clave))
                        }
                        className={clsx(
                          "flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs transition-colors",
                          on
                            ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                            : "border-[var(--border)] text-[var(--muted)] hover:border-[var(--accent)] hover:text-[var(--text)]",
                        )}
                      >
                        <span
                          aria-hidden
                          className="h-2 w-2 shrink-0 rounded-full"
                          style={{ background: g.color }}
                        />
                        {g.nombre}
                        <span className="tabular-nums opacity-70">
                          {g.jugadores.length}
                        </span>
                      </button>
                    );
                  })}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
