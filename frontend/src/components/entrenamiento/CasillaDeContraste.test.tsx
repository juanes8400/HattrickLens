import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import "../../i18n";
import { ContrasteDeExperiencia } from "./CasillaDeContraste";

const modelo = vi.hoisted(() => ({
  data: undefined as unknown,
  isError: false,
}));
vi.mock("../../hooks/useTeam", () => ({ useExperienceModel: () => modelo }));

const pinta = () =>
  renderToStaticMarkup(
    <MemoryRouter>
      <ContrasteDeExperiencia />
    </MemoryRouter>,
  );

/** La casilla de Entrenamiento → Experiencia (2026-12-21, pedido del usuario):
 *  la misma que ya cerraba la tabla de habilidades. */
describe("ContrasteDeExperiencia", () => {
  beforeEach(() => {
    modelo.data = undefined;
    modelo.isError = false;
  });

  it("si no se pudo leer lo dice, en vez de desaparecer", () => {
    modelo.isError = true;
    expect(pinta()).toContain("No se pudo leer la calibración de experiencia.");
  });

  it("dice la diferencia media en puntos y lleva a su cálculo", () => {
    modelo.data = { meanError: 5.9, observations: 6 };
    const html = pinta();
    expect(html).toContain("Contraste con pops reales: diferencia media de");
    expect(html).toContain("5.90 puntos");
    expect(html).toContain("sobre 6 subida(s) observada(s) de Experiencia.");
    expect(html).toContain("s=entrenamiento&amp;c=experiencia");
  });

  it("sin subidas con qué comparar lo dice, y no enseña un cero", () => {
    modelo.data = { meanError: null, observations: 0 };
    const html = pinta();
    expect(html).toContain("Todavía no hay dos subidas seguidas");
    expect(html).not.toContain("diferencia media");
  });

  it("mientras no hay datos no pinta nada", () => {
    expect(pinta()).toBe("");
  });
});
