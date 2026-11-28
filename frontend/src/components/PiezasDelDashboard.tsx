/** Piezas del Dashboard: el mejor once en la cancha, el panel de
 *  entrenamiento y la banda de alertas. Vivían en la pantalla del panel
 *  anterior (/dashboard-anterior), que se retiró el 2026-11-28; el panel de
 *  hoy (`DashboardNuevo`) las sigue usando. */
import { useState } from "react";
import { useArchiveInsight, useLineup } from "../hooks/useTeam";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Empty, Loading, Panel } from "./Panels";
import { InsightRow, SeverityTally } from "./Insights";
import {
  PITCH_CARD_CLASS,
  OrientacionDeLaCancha,
  PitchField,
  PitchGrid,
} from "./PitchField";
import type { Dashboard } from "../services/api";
import { decimal } from "../hooks/useFormat";
import type { Insight } from "../services/api";
import { estadoDeAlertas } from "../utils/alertas";

/**
 * El mejor once, puesto sobre la cancha.
 *
 * Antes eran once barras horizontales ordenadas por índice: para saber quién
 * juega de lateral derecho había que leer once etiquetas. Un once se lee de un
 * vistazo cuando está en su sitio, y el índice de cada uno cabe dentro de su
 * tarjeta. La misma cancha que usan Equipo, Alineación y la Comparativa de
 * liga, para que la figura signifique siempre lo mismo.
 */
export function BestElevenPitch({
  lineup,
  formation,
}: {
  lineup: NonNullable<ReturnType<typeof useLineup>["data"]>["lineup"];
  formation: string;
}) {
  const { t } = useTranslation();
  const lineas = [
    lineup.filter((a) => a.position.startsWith("forward")),
    lineup.filter(
      (a) =>
        a.position.startsWith("inner_midfield") ||
        a.position.startsWith("winger"),
    ),
    lineup.filter(
      (a) =>
        a.position.startsWith("central_defender") ||
        a.position.startsWith("wingback"),
    ),
    lineup.filter((a) => a.position === "keeper"),
  ];
  return (
    <>
      <div className="mb-2 flex justify-end">
        <OrientacionDeLaCancha />
      </div>
      <PitchField
        ariaLabel={t(
          "dashboard.mejorOnceAria",
          "Mejor once en formación {{formacion}}",
          { formacion: formation },
        )}
      >
        <PitchGrid
          rows={lineas}
          // Gente de banda: extremos arriba y laterales atrás. Son los que
          // ocupan las dos columnas de los bordes.
          isFlank={(a) =>
            a.position.startsWith("winger") || a.position.startsWith("wingback")
          }
          render={(a) => (
            <div key={a.slot} className={PITCH_CARD_CLASS}>
              <div className="truncate text-[9px] uppercase tracking-wide text-white/70">
                {a.label}
              </div>
              <div className="truncate text-[11px] font-semibold text-white">
                {a.player}
              </div>
              <div className="tabular-nums text-sm font-semibold text-amber-300">
                {a.rating.toFixed(2)}
              </div>
            </div>
          )}
        />
      </PitchField>
    </>
  );
}

/**
 * Entrenamiento en una lectura: qué se entrena, cuánto del máximo posible se
 * está aprovechando y a qué edades les está llegando.
 *
 * El porcentaje responde a "¿podría entrenar más?" sin obligar a comparar tres
 * números sueltos (entrenador, asistentes, intensidad). 100% es el techo del
 * juego: entrenador 5/5, dos asistentes de nivel 5 y toda la intensidad en la
 * habilidad. La barra pinta ese porcentaje y debajo va lo que lo compone, para
 * que se vea DÓNDE se pierde.
 */
export function TrainingPanel({
  training,
}: {
  training: NonNullable<Dashboard["training"]>;
}) {
  const { t } = useTranslation();
  const pct = Math.max(0, Math.min(100, training.efficiencyPct));
  const tono =
    pct >= 85
      ? "var(--positive)"
      : pct >= 60
        ? "var(--warning)"
        : "var(--danger)";
  return (
    <Panel
      title={t("nav.entrenamiento", "Entrenamiento")}
      meta={training.typeName}
    >
      <div className="space-y-3 p-4">
        <div>
          <div className="flex items-baseline justify-between">
            <span className="text-xs text-[var(--muted)]">
              {t("entrenamiento.delMaximo", "Del máximo posible")}
            </span>
            <span
              className="tabular-nums text-2xl font-semibold"
              style={{ color: tono }}
            >
              {decimal(pct, 1)}%
            </span>
          </div>
          <div className="mt-1 h-2 overflow-hidden rounded bg-[var(--surface-2)]">
            <div
              className="h-full rounded"
              style={{ width: `${pct}%`, background: tono }}
            />
          </div>
        </div>

        <dl className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <dt className="text-[var(--muted)]">
              {t("entrenamiento.entrenador", "Entrenador")}
            </dt>
            {/* El motor trabaja en la escala 4-8 de la fórmula pública; en la
                pantalla se muestra la de Hattrick, 1-5. */}
            <dd>
              {training.trainerName}{" "}
              <span className="text-xs text-[var(--muted)]">
                ({Math.max(1, training.coachLevel - 3)}/5)
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-[var(--muted)]">
              {t("entrenamiento.asistentes", "Asistentes")}
            </dt>
            <dd>
              {training.assistantLevelSum}{" "}
              <span className="text-xs text-[var(--muted)]">
                {t("entrenamiento.deDiez", "de 10")}
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-[var(--muted)]">
              {t("entrenamiento.intensidad", "Intensidad")}
            </dt>
            <dd>
              {training.level}%{" "}
              <span className="text-xs text-[var(--muted)]">
                ·{" "}
                {t("entrenamiento.aResistencia", "{{pct}}% a resistencia", {
                  pct: training.staminaPart,
                })}
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-[var(--muted)]">
              {t("entrenamiento.edadEntrenados", "Edad de los entrenados")}
            </dt>
            <dd>
              {training.trainedAvgAge != null ? (
                <>
                  {t("entrenamiento.anios", "{{edad}} años", {
                    edad: decimal(training.trainedAvgAge, 1),
                  })}{" "}
                  <span className="text-xs text-[var(--muted)]">
                    ·{" "}
                    {t("entrenamiento.nJugadores", "{{n}} jugadores", {
                      n: training.trainedPlayers,
                    })}
                  </span>
                </>
              ) : (
                <span className="text-[var(--muted)]">
                  {t("entrenamiento.sinPartidos", "sin partidos esta semana")}
                </span>
              )}
            </dd>
          </div>
        </dl>
      </div>
    </Panel>
  );
}

/**
 * Alertas, arriba del todo, 2026-08-15, pedido explícito: "las alertas están
 * como muy sueltas, no se les ve importantes, posiblemente tengan sentido en
 * el Dashboard".
 *
 * Estaban en un panel lateral, después del radar y las gráficas, con las 5
 * primeras en gris y sin severidad ni acción. Ahora son lo primero que se lee
 * y sólo se muestran las que de verdad piden algo (peligro y aviso): las
 * oportunidades e info viven en el centro de alertas, un clic más allá, para
 * que este bloque no pierda fuerza por saturación.
 */
export function AlertsBand({
  insights,
  loading,
  failed,
}: {
  insights: Insight[];
  loading: boolean;
  /** Se pidieron y no llegaron. NO es lo mismo que no haber ninguna. */
  failed: boolean;
}) {
  const { t } = useTranslation();
  const titulo = t("alertas.atencion", "Qué requiere tu atención");
  // 2026-08-16, pedido explícito: cada alerta se quita con una X y queda
  // guardada en el buzón, que vive en el centro de alertas.
  const archive = useArchiveInsight();
  // 2026-09-05: y una X que las cierra TODAS de una vez. Con catorce alertas
  // abiertas, quitarlas de una en una son catorce clics para volver a la
  // pantalla que uno quería mirar.
  //
  // Las archiva EN SERIE y no en paralelo: cada archivado retoca la lista en
  // caché antes de que responda el servidor, y catorce a la vez se pisan esos
  // retoques entre sí y dejan filas resucitadas.
  //
  // Sin confirmación a propósito: archivar no borra nada --todo queda en el
  // buzón y se puede devolver-- y un diálogo por una acción reversible es
  // pedir permiso para nada.
  const [cerrandoTodo, setCerrandoTodo] = useState(false);
  const cerrarTodo = async (todas: Insight[]) => {
    setCerrandoTodo(true);
    try {
      for (const i of todas) await archive.mutateAsync(i.key);
    } finally {
      setCerrandoTodo(false);
    }
  };
  if (loading) {
    return (
      <Panel title={titulo}>
        <div className="p-4">
          <Loading />
        </div>
      </Panel>
    );
  }
  if (
    estadoDeAlertas({ loading, failed, cuantas: insights.length }) === "fallo"
  ) {
    return (
      <Panel title={titulo}>
        <Empty>
          {t("alertas.noConsultadas", "No se pudieron consultar las alertas.")}{" "}
          <b className="text-[var(--text)]">
            {t("alertas.avisosSinVer", "Puede haber avisos sin ver.")}
          </b>
        </Empty>
      </Panel>
    );
  }
  if (insights.length === 0) {
    return (
      <Panel title={titulo}>
        <Empty>
          {t("alertas.nada", "Nada requiere tu atención ahora mismo.")}
        </Empty>
      </Panel>
    );
  }

  const urgent = insights.filter(
    (i) => i.severity === "danger" || i.severity === "warning",
  );
  // Sin nada urgente, la mejor primera lectura son las oportunidades: es la
  // diferencia entre "no hay incendios" y "no hay nada que hacer".
  const shown = (urgent.length > 0 ? urgent : insights).slice(0, 6);
  const rest = insights.length - shown.length;

  return (
    <Panel
      title={titulo}
      meta={
        <span className="flex items-center gap-3">
          {insights.length === 1
            ? t("alertas.activa", "{{n}} activa", { n: 1 })
            : t("alertas.activas", "{{n}} activas", { n: insights.length })}
          <button
            onClick={() => cerrarTodo(insights)}
            disabled={cerrandoTodo}
            title={t(
              "alertas.archivarTodasTitle",
              "Archivarlas todas. Quedan en el buzón del centro de alertas y puedes devolverlas.",
            )}
            aria-label={t(
              "alertas.archivarTodas",
              "Archivar todas las alertas",
            )}
            className="rounded border border-[var(--border)] px-1.5 py-0.5 text-[var(--muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--text)] disabled:opacity-50"
          >
            {cerrandoTodo ? "…" : "✕"}
          </button>
        </span>
      }
    >
      <div className="border-b border-[var(--border)] px-4 py-3">
        <SeverityTally insights={insights} />
      </div>
      <ul>
        {shown.map((i) => (
          <InsightRow
            key={i.key}
            insight={i}
            onArchive={archive.mutate}
            // Sólo la que se está archivando (8.3.3, 2026-11-27). Antes se
            // apagaban TODAS las X mientras el servidor contestaba, y en
            // producción eso tarda: cerrar una y enseguida la siguiente --la
            // última de la lista, en el caso del usuario-- caía sobre un botón
            // deshabilitado y no hacía nada. Es lo que ya hacía el centro de
            // alertas.
            busy={archive.isPending && archive.variables === i.key}
          />
        ))}
      </ul>
      <div className="px-4 py-3 text-xs">
        <Link to="/insights" className="text-[var(--accent)] hover:underline">
          {rest > 0
            ? t(
                "alertas.verRestantes",
                "Ver las {{n}} restantes en el centro de alertas →",
                { n: rest },
              )
            : t("alertas.abrirCentro", "Abrir el centro de alertas →")}
        </Link>
      </div>
    </Panel>
  );
}
