import { describe, expect, it } from "vitest";
import "../i18n";
import {
  desde,
  estado,
  filas,
  fuera,
  ordenFuera,
  type Fila,
} from "./lesionesTexto";
import type { Lesiones } from "../services/api";

const datos = (weeks: number[], suspended = 0): Lesiones => ({
  readings: 3,
  lastReadingAt: "2026-12-19T12:00:00+00:00",
  injuries: weeks.map((w, i) => ({
    htPlayerId: i + 1,
    name: `J${i + 1}`,
    weeks: w,
    since: "2026-12-10T12:00:00+00:00",
    startKnown: i % 2 === 0,
  })),
  suspended: Array.from({ length: suspended }, (_, i) => ({
    htPlayerId: 100 + i,
    name: `S${i}`,
    since: "2026-12-19T12:00:00+00:00",
  })),
  oneYellowAway: [],
  cardsRead: true,
});

/** La pestaña Bajas (2026-12-21; sanciones desde el 2026-12-22): 0 semanas
 *  es magullado, que puede jugar; sancionado se pierde el próximo partido; y
 *  si ya estaba de baja en la primera lectura, no se inventa desde cuándo. */
describe("pestaña Bajas", () => {
  it("con semanas, lesionado y las semanas", () => {
    const f = filas(datos([2]))[0]!;
    expect(estado(f)).toBe("Lesionado");
    expect(fuera(f)).toBe("2");
  });

  it("con cero, magullado y puede jugar", () => {
    const f = filas(datos([0]))[0]!;
    expect(estado(f)).toBe("Magullado");
    expect(fuera(f)).toBe("puede jugar");
  });

  it("sancionado, el próximo partido, entre lesionado y magullado", () => {
    const todas = filas(datos([1, 0], 1));
    const s = todas.find((f) => f.tipo === "sancion")!;
    expect(estado(s)).toBe("Sancionado");
    expect(fuera(s)).toBe("el próximo partido");
    const orden = [...todas]
      .sort((a, b) => ordenFuera(b) - ordenFuera(a))
      .map(estado);
    expect(orden).toEqual(["Lesionado", "Sancionado", "Magullado"]);
  });

  it("sin comienzo conocido, «antes del…»", () => {
    const [conocido, sin] = filas(datos([2, 2])) as [Fila, Fila];
    expect(desde(sin)).toMatch(/^antes del /);
    expect(desde(conocido)).not.toMatch(/antes/);
  });
});
