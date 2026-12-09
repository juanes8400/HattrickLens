import { describe, expect, it } from "vitest";
import type { ClasesDeJugador, JugadorDeClases } from "../../services/api";
import {
  alternarGrupo,
  clasificacionesElegibles,
  idsDelFiltro,
  normalizarFiltro,
  quitarClasificacion,
  SIN_FILTRO,
} from "./filtro";

function jugador(
  htPlayerId: number,
  cambios: Partial<JugadorDeClases> = {},
): JugadorDeClases {
  return {
    htPlayerId,
    name: `J${htPlayerId}`,
    shortName: `J${htPlayerId}`,
    ageYears: 25,
    ageDays: 0,
    htms: 1000,
    htms28: 1000,
    salary: 1000,
    tsi: 10000,
    titularidad: "titular",
    rentabilidad: "estrellas",
    economica: "cerca",
    economia: {
      cost: 1000000,
      netMin: 700000,
      netMean: 800000,
      netMax: 900000,
      sales: 3,
    },
    etapa: {
      stage: "pico",
      confirmed: false,
      percentile: 50,
      rising: 0,
      falling: 0,
      hasSufficientHistory: true,
      side: null,
    },
    groupIds: {},
    ...cambios,
  };
}

const datos = (classifications: ClasesDeJugador["classifications"] = []) =>
  ({
    formations: ["4-4-2"],
    experience: {},
    starters: [],
    substitutes: [],
    medians: { htms28: 1000, salary: 1000 },
    currency: "€",
    classifications,
    stageRules: {
      youngMaxAge: 21,
      peakMaxAge: 27,
      rotationBelowPercentile: 40,
      splitAbove: 11,
    },
    economicNearShare: 0.75,
    players: [
      jugador(1),
      jugador(2, { rentabilidad: "caros", groupIds: { "3": 9 } }),
      jugador(3, { rentabilidad: "caros" }),
    ],
  }) as ClasesDeJugador;

describe("el filtro por fichas", () => {
  it("sin marcar nada no filtra", () => {
    expect(idsDelFiltro(datos(), SIN_FILTRO)).toBeNull();
    expect(idsDelFiltro(datos(), { rentabilidad: [] })).toBeNull();
  });

  it("con un grupo deja pasar sólo a los suyos", () => {
    const ids = idsDelFiltro(datos(), { rentabilidad: ["caros"] });
    expect([...(ids ?? [])].sort()).toEqual([2, 3]);
  });

  it("dos grupos de la misma clasificación se suman", () => {
    const ids = idsDelFiltro(datos(), {
      rentabilidad: ["caros", "estrellas"],
    });
    expect([...(ids ?? [])].sort()).toEqual([1, 2, 3]);
  });

  it("grupos de clasificaciones distintas se cruzan", () => {
    const conPropia = datos([
      {
        id: 3,
        classificationName: "Mercado",
        groups: [{ id: 9, groupName: "Vender", color: "red" }],
      },
    ]);
    const ids = idsDelFiltro(conPropia, {
      rentabilidad: ["caros"],
      "propia-3": ["9"],
    });
    expect([...(ids ?? [])]).toEqual([2]);
  });

  it("una elección guardada que ya no existe no vacía la tabla", () => {
    expect(idsDelFiltro(datos(), { "propia-3": ["9"] })).toBeNull();
  });

  it("el filtro guardado hasta la 8.9 se sigue entendiendo", () => {
    expect(
      normalizarFiltro({ clasificacion: "rentabilidad", grupo: "caros" }),
    ).toEqual({ rentabilidad: ["caros"] });
    expect(
      normalizarFiltro({ clasificacion: "rentabilidad", grupo: "" }),
    ).toEqual({});
    expect(normalizarFiltro(null)).toEqual({});
  });

  it("tocar una ficha la marca, tocarla otra vez la quita", () => {
    const uno = alternarGrupo(SIN_FILTRO, "titularidad", "titular");
    const dos = alternarGrupo(uno, "titularidad", "suplente");
    expect(dos).toEqual({ titularidad: ["titular", "suplente"] });
    expect(alternarGrupo(uno, "titularidad", "titular")).toEqual({});
    expect(quitarClasificacion(dos, "titularidad")).toEqual({});
  });

  it("una clasificación propia sólo se ofrece si tiene grupos", () => {
    const claves = (d: ClasesDeJugador) =>
      clasificacionesElegibles(d).map((c) => c.clave);
    const sinGrupos = datos([
      { id: 3, classificationName: "Mercado", groups: [] },
    ]);
    expect(claves(sinGrupos)).not.toContain("propia-3");
    const conGrupo = datos([
      {
        id: 3,
        classificationName: "Mercado",
        groups: [{ id: 9, groupName: "Vender", color: "red" }],
      },
    ]);
    expect(claves(conGrupo)).toContain("propia-3");
    expect(idsDelFiltro(conGrupo, { "propia-3": ["9"] })).toEqual(new Set([2]));
  });
});

describe("los grupos vacíos no salen en los selectores", () => {
  it("una clasificación con grupos pero ninguno con jugadores no se ofrece", () => {
    const vacia = datos([
      {
        id: 4,
        classificationName: "Rol",
        groups: [{ id: 11, groupName: "Capitán", color: "blue" }],
      },
    ]);
    expect(clasificacionesElegibles(vacia).map((c) => c.clave)).not.toContain(
      "propia-4",
    );
  });
});
