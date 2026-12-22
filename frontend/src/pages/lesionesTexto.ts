/** Lo que escribe la pestaña Lesiones en cada celda (2026-12-21). Aparte de
 *  la página para poder probarlo sin dibujarla. */
import { date } from "../hooks/useFormat";
import { tx } from "../i18n/tx";
import type { BajaActual } from "../services/api";

export function estado(b: BajaActual): string {
  return b.weeks >= 1 ? tx("Lesionado") : tx("Magullado");
}

/** 0 semanas es magullado: puede jugar. */
export function semanas(b: BajaActual): string {
  return b.weeks >= 1 ? String(b.weeks) : tx("puede jugar");
}

/** Desde la primera lectura de baja, o «antes del…» si ya lo estaba la
 *  primera vez que se le leyó. */
export function desde(b: BajaActual): string {
  return b.startKnown
    ? date(b.since)
    : tx("antes del {{v0}}", { v0: date(b.since) });
}
