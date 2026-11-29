/** Reparto por grupo: pestaña de Jugadores desde la 8.0.0 (2026-11-26).
 *
 *  Antes era «Distribución del salario», la tercera pestaña de Profundidad de
 *  plantilla. Se mudó a Jugadores porque se parte por los grupos de las
 *  clasificaciones, que viven en la pestaña de al lado. Hasta la 8.12.0
 *  (2026-11-28) se llamaba «Salario por grupo» y sólo sumaba el salario; desde
 *  entonces también el TSI. La ruta sigue siendo `/team/salary`, para no
 *  romper marcadores. */
import { RepartoPorGrupo } from "../components/clases/RepartoPorGrupo";
import { tx } from "../i18n/tx";

export function RepartoPorGrupoPage() {
  return (
    <>
      <p className="text-sm text-[var(--muted)]">
        {tx(
          "A qué grupo de cada clasificación se va el salario semanal de la plantilla, o su TSI.",
        )}
      </p>
      <RepartoPorGrupo />
    </>
  );
}
