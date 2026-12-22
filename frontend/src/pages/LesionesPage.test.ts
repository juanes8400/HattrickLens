import { describe, expect, it } from "vitest";
import "../i18n";
import { desde, estado, semanas } from "./lesionesTexto";
import type { BajaActual } from "../services/api";

const baja = (weeks: number, startKnown = true): BajaActual => ({
  htPlayerId: 1,
  name: "Jugador",
  weeks,
  since: "2026-12-10T12:00:00+00:00",
  startKnown,
});

/** La pestaña Lesiones (2026-12-21): 0 semanas es magullado, que puede jugar;
 *  y si ya estaba de baja en la primera lectura, no se inventa desde cuándo. */
describe("LesionesPage", () => {
  it("con semanas, lesionado y las semanas", () => {
    expect(estado(baja(2))).toBe("Lesionado");
    expect(semanas(baja(2))).toBe("2");
  });

  it("con cero, magullado y puede jugar", () => {
    expect(estado(baja(0))).toBe("Magullado");
    expect(semanas(baja(0))).toBe("puede jugar");
  });

  it("sin comienzo conocido, «antes del…»", () => {
    expect(desde(baja(2, false))).toMatch(/^antes del /);
    expect(desde(baja(2))).not.toMatch(/antes/);
  });
});
