import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { decimal } from "../../hooks/useFormat";
import { useExperienceModel } from "../../hooks/useTeam";
import { tx } from "../../i18n/tx";
import { Note } from "../Panels";

/** La casilla que cierra una tabla de Entrenamiento: cuánto falla de media la
 *  fórmula contra las subidas de verdad, y el enlace a su detalle. */
export function CasillaDeContraste({
  diferencia,
  sobre,
  vacio,
  calculo,
}: {
  /** `null` = todavía no hay subidas con qué comparar. */
  diferencia: string | null;
  sobre: ReactNode;
  vacio: ReactNode;
  calculo: string;
}) {
  const { t } = useTranslation();
  return (
    <div className="prosa rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 py-3 text-xs text-[var(--muted)]">
      {diferencia != null ? (
        <>
          {t(
            "entrenamiento.contraste",
            "Contraste con pops reales: diferencia media de",
          )}{" "}
          <b className="text-[var(--text)]">{diferencia}</b> {sobre}
        </>
      ) : (
        vacio
      )}{" "}
      {/* AL CÁLCULO, no a la pantalla: `/engine` es el nombre viejo de
          Transparencia y su redirección se come la querystring, así que este
          enlace aterrizaba en la primera sección del catálogo --«Qué hace
          cada módulo»-- y había que buscar Entrenamiento a mano (2026-11-01,
          dicho por un usuario). La clave de i18n sigue llamándose `verMotor`
          para no mover cinco ficheros por un nombre interno. */}
      <Link
        to={`/transparency?s=entrenamiento&c=${calculo}`}
        className="underline hover:text-[var(--text)]"
      >
        {t("entrenamiento.verMotor", "ver el detalle en Transparencia")}
      </Link>
      .
    </div>
  );
}

/** La de Experiencia (2026-12-21, pedido del usuario). En puntos, que es lo
 *  que predice la tabla de Hattrick. */
export function ContrasteDeExperiencia() {
  const { t } = useTranslation();
  const { data, isError } = useExperienceModel();
  // Si no se pudo leer, se dice: una casilla que desaparece se confunde con
  // no tener subidas todavía.
  if (!data)
    return isError ? (
      <Note>{tx("No se pudo leer la calibración de experiencia.")}</Note>
    ) : null;
  return (
    <CasillaDeContraste
      diferencia={
        data.meanError == null
          ? null
          : t("entrenamiento.nPuntos", "{{n}} puntos", {
              n: decimal(data.meanError, 2),
            })
      }
      sobre={t(
        "entrenamiento.sobreSubidasExperiencia",
        "sobre {{n}} subida(s) observada(s) de Experiencia.",
        { n: data.observations },
      )}
      vacio={t(
        "entrenamiento.sinDosSubidasExperiencia",
        "Todavía no hay dos subidas seguidas de Experiencia de un mismo jugador para contrastar los puntos por nivel.",
      )}
      calculo="experiencia"
    />
  );
}
