/** Las sumas de «Reparto por grupo», aparte del componente para poder
 *  probarlas. Desde el 2026-11-28 sirven para el salario y para el TSI: la
 *  medida es la que se le pasa. */
import type { JugadorDeClases } from "../../services/api";
import type { Grupo } from "./colores";

export type Medida = "salario" | "tsi";

export const VALOR_DE: Record<Medida, (j: JugadorDeClases) => number> = {
  salario: (j) => j.salary,
  tsi: (j) => j.tsi,
};

export interface ParteDelReparto {
  grupo: Grupo;
  /** La suma de la medida en el grupo. */
  valor: number;
  /** Sobre el total de la plantilla, de 0 a 100. */
  pct: number;
}

export function repartoPorGrupo(
  grupos: Grupo[],
  medida: Medida,
): { total: number; partes: ParteDelReparto[] } {
  const valorDe = VALOR_DE[medida];
  const sumas = grupos.map((g) => ({
    grupo: g,
    valor: g.jugadores.reduce((t, j) => t + valorDe(j), 0),
  }));
  const total = sumas.reduce((t, s) => t + s.valor, 0);
  return {
    total,
    partes: sumas.map((s) => ({
      ...s,
      pct: total > 0 ? (s.valor / total) * 100 : 0,
    })),
  };
}
