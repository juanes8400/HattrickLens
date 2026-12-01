import { describe, expect, it } from "vitest";
import type { ClasesDeJugador, JugadorDeClases } from "../../services/api";
import { conElJugadorMovido } from "./clasificaciones";

const jugador = (htPlayerId: number, groupIds: Record<string, number>) =>
  ({ htPlayerId, groupIds }) as unknown as JugadorDeClases;

const datos = {
  players: [jugador(1, { "7": 70 }), jugador(2, { "7": 71, "8": 80 })],
} as unknown as ClasesDeJugador;

describe("mover a un jugador desde la tabla de Jugadores", () => {
  it("lo pasa al grupo elegido sin tocar a los demás", () => {
    const nuevo = conElJugadorMovido(datos, 1, 7, 71);
    expect(nuevo.players[0]?.groupIds).toEqual({ "7": 71 });
    expect(nuevo.players[1]).toBe(datos.players[1]);
  });

  it("«Sin grupo» quita sólo esa clasificación", () => {
    const nuevo = conElJugadorMovido(datos, 2, 7, null);
    expect(nuevo.players[1]?.groupIds).toEqual({ "8": 80 });
  });

  it("no cambia los datos de partida", () => {
    conElJugadorMovido(datos, 1, 9, 90);
    expect(datos.players[0]?.groupIds).toEqual({ "7": 70 });
  });
});
