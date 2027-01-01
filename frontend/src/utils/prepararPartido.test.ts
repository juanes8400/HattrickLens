import { describe, expect, it } from "vitest";
import type { PitchZoneDuel, RivalScouting } from "../services/api";
import { decisiones, tono } from "./prepararPartido";

const duelo = (
  half: PitchZoneDuel["half"],
  zone: PitchZoneDuel["zone"],
  ownValue: number,
  rivalValue: number,
): PitchZoneDuel => {
  const ownPct = ownValue / (ownValue + rivalValue);
  return { half, zone, ownValue, rivalValue, ownPct, rivalPct: 1 - ownPct };
};

const DUELOS = [
  duelo("own", "left", 26, 30),
  duelo("own", "central", 28, 20),
  duelo("own", "right", 24, 18),
  duelo("rival", "left", 29, 22),
  duelo("rival", "central", 23, 25),
  duelo("rival", "right", 18, 26),
  duelo("midfield", "midfield", 24, 27),
];

const rival = (duelos: PitchZoneDuel[] | null, flojos: string[]) =>
  ({
    pitchZoneDuels: duelos,
    defenseRotation: { defenseByMatch: flojos.map((worst) => ({ worst })) },
    sideRotation: {
      attackByMatch: ["derecha", "derecha", "izquierda"].map((best) => ({
        best,
      })),
    },
  }) as unknown as RivalScouting;

describe("lo que decide el partido", () => {
  it("cruza los lados: tu izquierda contra su derecha", () => {
    const d = decisiones(
      rival(DUELOS, ["derecha", "derecha", "centro", "derecha", "derecha"]),
    );
    expect(d?.ataca).toMatchObject({ lado: "left", veces: { n: 4, de: 5 } });
    expect(d?.cuida).toMatchObject({ lado: "left", veces: { n: 2, de: 3 } });
  });

  it("no da como motivo un lado que no es su más flojo", () => {
    // Su defensa más floja es la central, pero tu ataque por ahí es peor.
    const duelos = DUELOS.map((d) =>
      d.half === "rival" && d.zone === "central"
        ? duelo("rival", "central", 15, 20)
        : d,
    );
    const d = decisiones(rival(duelos, ["derecha", "centro"]));
    expect(d?.ataca.lado).toBe("left");
    expect(d?.ataca.veces).toBeNull();
  });

  it("el contraataque exige menos mediocampo que el rival", () => {
    expect(decisiones(rival(DUELOS, []))?.contraataque).toBe(true);
    for (const propio of [27, 30]) {
      const duelos = [
        ...DUELOS.slice(0, 6),
        duelo("midfield", "midfield", propio, 27),
      ];
      expect(decisiones(rival(duelos, []))?.contraataque).toBe(false);
    }
  });

  it("sin duelos no decide nada", () => {
    expect(decisiones(rival(null, ["derecha"]))).toBeNull();
  });

  it("el color sólo marca diferencias claras", () => {
    expect([0.56, 0.5, 0.47].map(tono)).toEqual(["bien", "parejo", "mal"]);
  });
});
