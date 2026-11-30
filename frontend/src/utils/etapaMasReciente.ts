/** La fila de la etapa más reciente de un jugador en el balance.
 *
 *  El balance trae UNA FILA POR ETAPA, no por jugador: quien se fue y volvió
 *  tiene varias. La ficha de un ex-jugador tomaba la primera que encontraba,
 *  y el servidor las ordena por fecha de salida. Mientras seguía en el club su
 *  etapa actual, sin salida, iba delante; en cuanto se vendió pasó al final y
 *  la ficha enseñaba la de hace años (2026-11-30, Humberto Granada: vendido
 *  hoy, y su ficha decía «subido desde tu cantera» y «Salario acumulado ?»,
 *  que eran los de su etapa de 2021).
 *
 *  Manda la que sigue abierta; si todas están cerradas, la de salida más
 *  tardía, y a igualdad, la de llegada más tardía. */
export interface EtapaDelBalance {
  htPlayerId: number;
  purchasedAt: string | null;
  soldAt: string | null;
}

function instante(fecha: string | null): number {
  if (!fecha) return Number.NEGATIVE_INFINITY;
  const t = Date.parse(fecha);
  return Number.isNaN(t) ? Number.NEGATIVE_INFINITY : t;
}

export function etapaMasReciente<T extends EtapaDelBalance>(
  filas: readonly T[] | undefined,
  htPlayerId: number,
): T | undefined {
  let mejor: T | undefined;
  for (const f of filas ?? []) {
    if (f.htPlayerId !== htPlayerId) continue;
    if (!mejor) {
      mejor = f;
      continue;
    }
    const salida = f.soldAt ? instante(f.soldAt) : Number.POSITIVE_INFINITY;
    const salidaMejor = mejor.soldAt
      ? instante(mejor.soldAt)
      : Number.POSITIVE_INFINITY;
    if (
      salida > salidaMejor ||
      (salida === salidaMejor &&
        instante(f.purchasedAt) > instante(mejor.purchasedAt))
    )
      mejor = f;
  }
  return mejor;
}
