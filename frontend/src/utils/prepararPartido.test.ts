import { describe, expect, it } from "vitest";
import type { RotacionDeAlineaciones, Zonas } from "../services/api";
import {
  ZONAS,
  alternar,
  contraataque,
  gana,
  laMasJusta,
  porProbabilidad,
  variedad,
  vecesQueGanas,
} from "./prepararPartido";

const zonas = (z: Partial<Zonas> = {}): Zonas => ({
  ...(Object.fromEntries(ZONAS.map((k) => [k, 40])) as Zonas),
  ...z,
});

describe("tus alineaciones contra el rival", () => {
  it("cruza los lados: tu izquierda contra su derecha", () => {
    const rival = zonas({ rightDef: 30, leftAtt: 50 });
    const mias = zonas();
    expect(ZONAS.filter((z) => gana(mias, rival, z))).toEqual(["leftAtt"]);
    // Su ataque izquierdo cae en tu defensa derecha.
    expect(gana(zonas({ rightDef: 51 }), rival, "rightDef")).toBe(true);
    expect(gana(zonas({ rightDef: 50 }), rival, "rightDef")).toBe(false);
  });

  it("cuenta en cuántos de sus partidos le ganas una zona", () => {
    const partidos = [45, 39, 30, 40].map((rightDef) => ({
      zones: zonas({ rightDef }),
    }));
    expect(vecesQueGanas(zonas(), partidos, "leftAtt")).toBe(2);
  });

  it("la más justa no es nunca el mediocampo", () => {
    const rival = zonas({
      ...Object.fromEntries(ZONAS.map((z) => [z, 20])),
      midfield: 40,
      centralDef: 42,
    });
    expect(laMasJusta(zonas(), rival)).toBe("centralAtt");
  });

  it("el contraataque exige perder el medio y que aguante la defensa", () => {
    const rival = zonas({ leftAtt: 30, centralAtt: 30, rightAtt: 30 });
    const con = (z: Partial<Zonas>) => contraataque(zonas(z), rival).veredicto;
    expect(con({ midfield: 39 })).toBe("si");
    expect(con({ midfield: 39, leftDef: 25 })).toBe("arriesgado");
    expect(con({ midfield: 40 })).toBe("no");
  });

  it("dice si el rival varía de lado, y con empates cuentan los dos", () => {
    const partidos = [
      { zones: zonas({ centralAtt: 50, leftDef: 30 }) },
      { zones: zonas({ centralAtt: 48, rightAtt: 48, rightDef: 35 }) },
    ];
    expect(variedad(partidos, "ataque")).toMatchObject({
      siempre: "central",
      veces: { left: 0, central: 2, right: 1 },
    });
    expect(variedad(partidos, "defensa")).toMatchObject({
      siempre: null,
      veces: { left: 1, central: 0, right: 1 },
    });
    // De un solo partido no se puede decir que sea siempre.
    expect(variedad(partidos.slice(0, 1), "ataque").siempre).toBeNull();
  });
});

describe("las formaciones de la tabla", () => {
  it("van de la que más gana a la que menos contra ese resumen", () => {
    const f = (key: string, average: number | null, max: number) => ({
      key,
      chance: { average, max, last: null },
    });
    const r = {
      formations: [
        f("4-4-2", 0.4, 0.5),
        f("3-5-2", 0.6, 0.3),
        f("5-3-2", null, 0.1),
      ],
    } as unknown as RotacionDeAlineaciones;
    const claves = (contra: "average" | "max") =>
      porProbabilidad(r, contra).map((x) => x.key);
    expect(claves("average")).toEqual(["3-5-2", "4-4-2", "5-3-2"]);
    expect(claves("max")).toEqual(["4-4-2", "3-5-2", "5-3-2"]);
  });

  it("caben tres: al poner otra sale la más antigua", () => {
    expect(alternar(["a", "b", "c"], "b")).toEqual(["a", "c"]);
    expect(alternar(["a", "b", "c"], "d")).toEqual(["b", "c", "d"]);
  });
});
