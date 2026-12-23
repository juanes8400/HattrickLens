/** Lo que escribe la pestaña Bajas en cada celda (2026-12-21; sanciones
 *  desde el 2026-12-22). Aparte de la página para poder probarlo sin
 *  dibujarla. */
import { date } from "../hooks/useFormat";
import { tx } from "../i18n/tx";
import type { Lesiones } from "../services/api";

/** Una fila de «De baja ahora»: una lesión o una sanción. Quien está
 *  lesionado y sancionado a la vez sale dos veces: son dos motivos. */
export type Fila =
  | {
      tipo: "lesion";
      htPlayerId: number;
      name: string;
      weeks: number;
      since: string;
      startKnown: boolean;
    }
  | { tipo: "sancion"; htPlayerId: number; name: string; since: string };

export function filas(d: Lesiones): Fila[] {
  return [
    ...d.injuries.map((b) => ({ tipo: "lesion" as const, ...b })),
    ...d.suspended.map((s) => ({ tipo: "sancion" as const, ...s })),
  ];
}

export function estado(f: Fila): string {
  if (f.tipo === "sancion") return tx("Sancionado");
  return f.weeks >= 1 ? tx("Lesionado") : tx("Magullado");
}

/** Cuánto se pierde: las semanas de Hattrick, el próximo partido si está
 *  sancionado, o nada si está magullado. */
export function fuera(f: Fila): string {
  if (f.tipo === "sancion") return tx("el próximo partido");
  return f.weeks >= 1 ? String(f.weeks) : tx("puede jugar");
}

/** Para ordenar por lo que se pierde: un partido de sanción va entre una
 *  semana de lesión y un magullado, que no se pierde ninguno. */
export function ordenFuera(f: Fila): number {
  return f.tipo === "sancion" ? 0.5 : f.weeks;
}

/** Desde la primera lectura de baja, o «antes del…» si ya lo estaba la
 *  primera vez que se le leyó. */
export function desde(f: Fila): string {
  return f.tipo === "sancion" || f.startKnown
    ? date(f.since)
    : tx("antes del {{v0}}", { v0: date(f.since) });
}
