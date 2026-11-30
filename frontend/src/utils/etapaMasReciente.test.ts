import { describe, expect, it } from "vitest";
import { etapaMasReciente } from "./etapaMasReciente";

// Las tres etapas de Humberto Granada, en el orden en que las manda el
// servidor (por fecha de salida) después de venderlo el 2026-11-30.
const granada = [
  {
    htPlayerId: 7,
    purchasedAt: "2021-08-03T13:58:00",
    soldAt: "2021-08-03T13:58:00",
    etapa: "cantera",
  },
  {
    htPlayerId: 7,
    purchasedAt: null,
    soldAt: "2022-07-17T00:20:00",
    etapa: "primera",
  },
  {
    htPlayerId: 7,
    purchasedAt: "2026-08-01T12:30:00",
    soldAt: "2026-11-30T19:47:00",
    etapa: "vuelta",
  },
  {
    htPlayerId: 8,
    purchasedAt: null,
    soldAt: "2027-01-01T00:00:00",
    etapa: "otro",
  },
];

describe("la etapa más reciente de un jugador", () => {
  it("vendido tras volver: la de la vuelta, no la primera de la lista", () => {
    expect(etapaMasReciente(granada, 7)?.etapa).toBe("vuelta");
  });

  it("la etapa abierta manda sobre cualquier cerrada", () => {
    const abierta = {
      htPlayerId: 7,
      purchasedAt: "2026-08-01T12:30:00",
      soldAt: null,
      etapa: "abierta",
    };
    expect(etapaMasReciente([abierta, ...granada.slice(0, 2)], 7)?.etapa).toBe(
      "abierta",
    );
    expect(etapaMasReciente([...granada.slice(0, 2), abierta], 7)?.etapa).toBe(
      "abierta",
    );
  });

  it("con una sola etapa, ésa; sin ninguna, nada", () => {
    expect(etapaMasReciente(granada, 8)?.etapa).toBe("otro");
    expect(etapaMasReciente(granada, 9)).toBeUndefined();
    expect(etapaMasReciente(undefined, 7)).toBeUndefined();
  });
});
