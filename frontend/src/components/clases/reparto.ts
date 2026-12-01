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

/** Un rectángulo del treemap, en las mismas unidades que el lienzo. */
export interface Caja {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Reparte un lienzo de `ancho` × `alto` en rectángulos cuya área es
 *  proporcional a cada valor (2026-12-01, pedido del usuario: el reparto por
 *  grupo en treemap, en vez de la barra).
 *
 *  Es el algoritmo «squarified» de Bruls, Huizing y van Wijk (2000): mete los
 *  valores de mayor a menor en una tira junto al lado corto mientras eso no
 *  empeore la proporción del peor rectángulo, y cuando la empeora, cierra la
 *  tira y empieza otra en lo que queda. Así los cuadros salen lo más
 *  cuadrados posible y se leen mejor que tiras finas.
 *
 *  Devuelve una caja por valor, en el mismo orden; `null` para los que no
 *  son positivos, que no ocupan sitio. */
export function cuadricular(
  valores: number[],
  ancho: number,
  alto: number,
): (Caja | null)[] {
  const cajas: (Caja | null)[] = valores.map(() => null);
  const total = valores.reduce((t, v) => t + (v > 0 ? v : 0), 0);
  if (total <= 0 || ancho <= 0 || alto <= 0) return cajas;
  const escala = (ancho * alto) / total;
  const pendientes = valores
    .map((v, i) => ({ i, area: v * escala }))
    .filter((p) => p.area > 0)
    .sort((a, b) => b.area - a.area);

  let x = 0;
  let y = 0;
  let w = ancho;
  let h = alto;
  // La peor proporción (lado largo / lado corto) de una tira junto a `lado`.
  const peor = (tira: { area: number }[], lado: number) => {
    const suma = tira.reduce((t, p) => t + p.area, 0);
    const mayor = Math.max(...tira.map((p) => p.area));
    const menor = Math.min(...tira.map((p) => p.area));
    return Math.max(
      (lado * lado * mayor) / (suma * suma),
      (suma * suma) / (lado * lado * menor),
    );
  };
  const colocar = (tira: { i: number; area: number }[]) => {
    const suma = tira.reduce((t, p) => t + p.area, 0);
    if (w >= h) {
      // Una columna a la izquierda de lo que queda.
      const grosor = suma / h;
      let yy = y;
      for (const p of tira) {
        const alto = p.area / grosor;
        cajas[p.i] = { x, y: yy, w: grosor, h: alto };
        yy += alto;
      }
      x += grosor;
      w -= grosor;
    } else {
      // Una fila arriba de lo que queda.
      const grosor = suma / w;
      let xx = x;
      for (const p of tira) {
        const ancho = p.area / grosor;
        cajas[p.i] = { x: xx, y, w: ancho, h: grosor };
        xx += ancho;
      }
      y += grosor;
      h -= grosor;
    }
  };

  let tira: { i: number; area: number }[] = [];
  for (const p of pendientes) {
    const lado = Math.min(w, h);
    if (tira.length === 0 || peor([...tira, p], lado) <= peor(tira, lado)) {
      tira.push(p);
    } else {
      colocar(tira);
      tira = [p];
    }
  }
  if (tira.length > 0) colocar(tira);
  return cajas;
}
