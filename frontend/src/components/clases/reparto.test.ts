import { describe, expect, it } from "vitest";
import type { JugadorDeClases } from "../../services/api";
import { repartoPorGrupo } from "./reparto";

const jugador = (salary: number, tsi = 0) =>
  ({ salary, tsi }) as JugadorDeClases;

describe("el reparto por grupo", () => {
  it("suma el salario de cada grupo y reparte el 100 %", () => {
    const { total, partes } = repartoPorGrupo(
      [
        {
          clave: "a",
          nombre: "A",
          color: "x",
          jugadores: [jugador(30), jugador(25)],
        },
        { clave: "b", nombre: "B", color: "y", jugadores: [jugador(45)] },
        { clave: "c", nombre: "C", color: "z", jugadores: [] },
      ],
      "salario",
    );
    expect(total).toBe(100);
    expect(partes.map((p) => p.valor)).toEqual([55, 45, 0]);
    expect(partes.map((p) => Math.round(p.pct * 1e6) / 1e6)).toEqual([
      55, 45, 0,
    ]);
  });

  it("con el TSI suma el TSI, no el salario", () => {
    const { total, partes } = repartoPorGrupo(
      [
        {
          clave: "a",
          nombre: "A",
          color: "x",
          jugadores: [jugador(90, 1000), jugador(10, 2000)],
        },
        { clave: "b", nombre: "B", color: "y", jugadores: [jugador(0, 1000)] },
      ],
      "tsi",
    );
    expect(total).toBe(4000);
    expect(partes.map((p) => p.valor)).toEqual([3000, 1000]);
    expect(partes.map((p) => p.pct)).toEqual([75, 25]);
  });

  it("sin nada que sumar no divide por cero", () => {
    const { partes } = repartoPorGrupo(
      [{ clave: "a", nombre: "A", color: "x", jugadores: [jugador(0)] }],
      "salario",
    );
    expect(partes[0]?.pct).toBe(0);
  });
});
