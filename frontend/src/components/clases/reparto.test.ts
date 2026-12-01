import { describe, expect, it } from "vitest";
import type { JugadorDeClases } from "../../services/api";
import { cuadricular, repartoPorGrupo } from "./reparto";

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

describe("el treemap del reparto", () => {
  const area = (c: { w: number; h: number } | null) => (c ? c.w * c.h : 0);

  it("cada caja tiene el área de su valor y todas llenan el lienzo", () => {
    const valores = [46, 31, 14, 9];
    const cajas = cuadricular(valores, 500, 200);
    const total = 500 * 200;
    cajas.forEach((c, i) => {
      expect(area(c)).toBeCloseTo((valores[i]! / 100) * total, 6);
      expect(c!.x).toBeGreaterThanOrEqual(-1e-9);
      expect(c!.y).toBeGreaterThanOrEqual(-1e-9);
      expect(c!.x + c!.w).toBeLessThanOrEqual(500 + 1e-9);
      expect(c!.y + c!.h).toBeLessThanOrEqual(200 + 1e-9);
    });
    expect(cajas.reduce((t, c) => t + area(c), 0)).toBeCloseTo(total, 6);
  });

  it("no se pisan entre sí", () => {
    const cajas = cuadricular([5, 40, 20, 20, 10, 5], 400, 300).filter(
      (c) => c != null,
    );
    for (let a = 0; a < cajas.length; a++)
      for (let b = a + 1; b < cajas.length; b++) {
        const p = cajas[a]!;
        const q = cajas[b]!;
        const solapeX = Math.min(p.x + p.w, q.x + q.w) - Math.max(p.x, q.x);
        const solapeY = Math.min(p.y + p.h, q.y + q.h) - Math.max(p.y, q.y);
        expect(solapeX <= 1e-9 || solapeY <= 1e-9).toBe(true);
      }
  });

  it("el grupo sin nada no ocupa sitio, y sin total no hay cajas", () => {
    expect(cuadricular([10, 0, 10], 100, 100)[1]).toBeNull();
    expect(cuadricular([0, 0], 100, 100)).toEqual([null, null]);
  });

  it("los cuadros salen cuadrados, no en tiras finas", () => {
    const cajas = cuadricular([25, 25, 25, 25], 200, 200);
    for (const c of cajas) expect(c!.w).toBeCloseTo(c!.h, 6);
  });
});
