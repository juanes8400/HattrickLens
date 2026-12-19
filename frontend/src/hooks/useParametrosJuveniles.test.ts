import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { QueryClient } from "@tanstack/react-query";
import { api, type ParametrosJuveniles } from "../services/api";
import {
  CLAVE,
  heredados,
  leer,
  mover,
  ORIGINALES,
  paraPuntuar,
  type EnPantalla,
} from "./useParametrosJuveniles";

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
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  vi.useRealTimers();
});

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

describe("llevarlos a la cuenta", () => {
  const vacia = {
    params: null,
    slotCounts: PLAZAS,
    suggestedTrainableWeight: SUGERIDO,
  };

  it("si no se puede subir lo del navegador, se dice y no se borra", async () => {
    guarda("soonMaxDays", 70);
    vi.spyOn(api, "academyParams").mockResolvedValue(vacia);
    const put = vi
      .spyOn(api, "saveAcademyParams")
      .mockRejectedValueOnce(new Error("caído"));
    const valores = { ...ORIGINALES, soonMaxDays: 70 };
    expect(await leer()).toEqual({ valores, noSeGuardo: true });
    expect(localStorage.getItem("juveniles.soonMaxDays")).toBe("70");

    put.mockImplementation((p) => Promise.resolve(p));
    expect(await leer()).toEqual({ valores, noSeGuardo: false });
    expect(localStorage.getItem("juveniles.soonMaxDays")).toBeNull();
  });

  it("un guardado espera al anterior: el viejo no puede llegar el último", async () => {
    vi.useFakeTimers();
    const cliente = new QueryClient();
    const suelta: (() => void)[] = [];
    const put = vi
      .spyOn(api, "saveAcademyParams")
      .mockImplementation(
        (p: ParametrosJuveniles) =>
          new Promise((listo) => suelta.push(() => listo(p))),
      );
    mover(cliente, { soonMaxDays: 50 });
    await vi.advanceTimersByTimeAsync(600);
    mover(cliente, { soonMaxDays: 60 });
    await vi.advanceTimersByTimeAsync(600);
    expect(put.mock.calls.map(([p]) => p.soonMaxDays)).toEqual([50]);

    suelta[0]?.();
    await vi.advanceTimersByTimeAsync(0);
    expect(put.mock.calls.map(([p]) => p.soonMaxDays)).toEqual([50, 60]);
    suelta[1]?.();
    await vi.advanceTimersByTimeAsync(0);
    cliente.clear();
  });

  it("si falla se avisa, y el siguiente guardado bueno quita el aviso", async () => {
    vi.useFakeTimers();
    const cliente = new QueryClient();
    const aviso = () => cliente.getQueryData<EnPantalla>(CLAVE)?.noSeGuardo;
    vi.spyOn(api, "saveAcademyParams")
      .mockRejectedValueOnce(new Error("caído"))
      .mockImplementation((p) => Promise.resolve(p));
    mover(cliente, { weightBase: 2 });
    await vi.advanceTimersByTimeAsync(600);
    expect(aviso()).toBe(true);

    mover(cliente, { weightBase: 2.5 });
    await vi.advanceTimersByTimeAsync(600);
    expect(aviso()).toBe(false);
    cliente.clear();
  });
});
