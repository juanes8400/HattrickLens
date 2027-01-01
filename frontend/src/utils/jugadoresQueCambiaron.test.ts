import { describe, expect, it } from "vitest";
import { jugadoresQueCambiaron } from "./jugadoresQueCambiaron";

describe("jugadoresQueCambiaron", () => {
  it("cuenta personas, no cifras", () => {
    expect(
      jugadoresQueCambiaron([
        { category: "jugadores", summary: "Ana: TSI 1.000 -> 1.200" },
        { category: "jugadores", summary: "Ana: salario 300 -> 320" },
        { category: "jugadores", summary: "Luis: lesión de nivel 0 a 1" },
      ]),
    ).toBe(2);
  });

  it("junta la fila con detalle y la que sólo trae la frase", () => {
    expect(
      jugadoresQueCambiaron([
        {
          category: "jugadores",
          summary: "Ana: TSI 1.000 -> 1.200",
          detail: { subject: "Ana" },
        },
        { category: "jugadores", summary: "Ana: forma 5 -> 6" },
      ]),
    ).toBe(1);
  });

  it("lo que no es de jugadores no suma", () => {
    expect(
      jugadoresQueCambiaron([
        { category: "economía", summary: "Caja: 1 -> 2" },
        { category: "partidos", summary: "Ganaste 2-0" },
      ]),
    ).toBe(0);
  });
});
