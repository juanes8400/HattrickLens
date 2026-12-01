import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type { ClasificacionPropia, JugadorDeClases } from "../../services/api";
import { GrupoEnLaTabla } from "./GrupoEnLaTabla";

const mercado: ClasificacionPropia = {
  id: 7,
  classificationName: "Mercado",
  groups: [
    { id: 70, groupName: "Vender", color: "red" },
    { id: 71, groupName: "Quedarse", color: "blue" },
  ],
};

const pintar = (groupIds: Record<string, number>) =>
  renderToStaticMarkup(
    <QueryClientProvider client={new QueryClient()}>
      <GrupoEnLaTabla
        clasificacion={mercado}
        jugador={
          { htPlayerId: 1, name: "Ana", groupIds } as unknown as JugadorDeClases
        }
      />
    </QueryClientProvider>,
  );

describe("el grupo propio en la tabla de Jugadores", () => {
  it("es una pastilla con un desplegable de sus grupos y «Sin grupo»", () => {
    const html = pintar({ "7": 71 });
    expect(html).toContain("Quedarse");
    expect(html).toContain("<select");
    expect(html).toMatch(/<option value="sin">[^<]+<\/option>/);
    expect(html).toContain('<option value="70">Vender</option>');
    expect(html).toContain('<option value="71" selected="">Quedarse</option>');
  });

  it("sin grupo, el desplegable parte de «Sin grupo»", () => {
    expect(pintar({})).toContain('<option value="sin" selected="">');
  });
});
