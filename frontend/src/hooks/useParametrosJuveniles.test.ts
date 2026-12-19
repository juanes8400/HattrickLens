import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { heredados, ORIGINALES, paraPuntuar } from "./useParametrosJuveniles";

/** Los Parámetros de Juveniles pasan del navegador a la cuenta (2026-12-19). */

const PLAZAS = { defending: 5, passing: 8 };
const SUGERIDO = 1 / 9;
const guarda = (clave: string, valor: unknown) =>
  localStorage.setItem(`juveniles.${clave}`, JSON.stringify(valor));

beforeEach(() => {
  const caja = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (k: string) => caja.get(k) ?? null,
    setItem: (k: string, v: string) => void caja.set(k, v),
    removeItem: (k: string) => void caja.delete(k),
  });
});
afterEach(() => vi.unstubAllGlobals());

describe("lo que se pregunta al servidor", () => {
  it("«a mano» sin escribir nada son las plazas que entrena cada cosa", () => {
    expect(paraPuntuar(ORIGINALES)).toMatchObject({
      trainableMethod: "slots",
      trainable: {},
    });
  });

  it("lo escrito a mano se manda tal cual, aunque sea todo cero", () => {
    const p = { ...ORIGINALES, trainable: { defending: 0 } };
    expect(paraPuntuar(p)).toMatchObject({
      trainableMethod: "edit",
      trainable: { defending: 0 },
    });
  });
});

describe("lo que este navegador tenía de antes", () => {
  it("un navegador sin nada no sube nada", () => {
    expect(heredados(PLAZAS, SUGERIDO)).toBeNull();
  });

  it("lo que la pantalla guardaba sola al abrirse no cuenta como ajuste", () => {
    guarda("trainable", PLAZAS);
    guarda("bonusWeight", SUGERIDO);
    expect(heredados(PLAZAS, SUGERIDO)).toBeNull();
  });

  it("un mando movido sí se sube, y sólo él deja de ser el original", () => {
    guarda("trainable", PLAZAS);
    guarda("bonusWeight", SUGERIDO);
    guarda("soonMaxDays", 70);
    expect(heredados(PLAZAS, SUGERIDO)).toEqual({
      ...ORIGINALES,
      soonMaxDays: 70,
    });
  });

  it("con otra separación, el peso que marcaba el mando no se mueve", () => {
    guarda("weightBase", 2);
    guarda("bonusWeight", SUGERIDO);
    expect(heredados(PLAZAS, SUGERIDO)).toEqual({
      ...ORIGINALES,
      weightBase: 2,
      trainableWeight: SUGERIDO,
    });
  });
});
