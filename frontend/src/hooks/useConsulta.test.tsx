import { renderToStaticMarkup } from "react-dom/server";
import {
  QueryClient,
  QueryClientProvider,
  QueryObserver,
} from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import { esperaPorLoNuevo, useConsulta } from "./useConsulta";
import { hayDatosDeAntes } from "../components/VeloDeEspera";

/** «En todas las pantallas: no mostrar lo viejo» (2026-12-19). */

function Pantalla() {
  const { data, isLoading } = useConsulta({
    queryKey: ["dato"],
    queryFn: () => new Promise<string>(() => {}),
    staleTime: 60_000,
  });
  return <p>{isLoading ? "esperando" : data}</p>;
}

const pintar = (cliente: QueryClient) =>
  renderToStaticMarkup(
    <QueryClientProvider client={cliente}>
      <Pantalla />
    </QueryClientProvider>,
  );

describe("useConsulta", () => {
  it("lo guardado que ya caducó no se enseña: se espera", () => {
    const cliente = new QueryClient();
    cliente.setQueryData(["dato"], "lo de ayer", {
      updatedAt: Date.now() - 24 * 60 * 60 * 1000,
    });
    expect(pintar(cliente)).toBe("<p>esperando</p>");
  });

  it("lo recién traído sale al instante, sin espera", () => {
    const cliente = new QueryClient();
    cliente.setQueryData(["dato"], "lo de ahora");
    expect(pintar(cliente)).toBe("<p>lo de ahora</p>");
  });

  it("tras sincronizar, lo invalidado tampoco se enseña", async () => {
    const cliente = new QueryClient();
    cliente.setQueryData(["dato"], "lo de antes de sincronizar");
    await cliente.invalidateQueries();
    expect(pintar(cliente)).toBe("<p>esperando</p>");
  });

  it("un refresco de lo que ya se está viendo no lo retira", () => {
    expect(
      esperaPorLoNuevo({
        data: "x",
        isFetching: true,
        isFetchedAfterMount: true,
        isPlaceholderData: false,
      }),
    ).toBe(false);
  });
});

describe("velo de espera", () => {
  it("sale mientras se ve la respuesta del mando anterior", () => {
    const cliente = new QueryClient();
    cliente.setQueryData(["once", "4-4-2"], "el de antes");
    const opciones = (formacion: string) => ({
      queryKey: ["once", formacion],
      queryFn: () => new Promise<string>(() => {}),
      staleTime: 60_000,
      placeholderData: (previo: string | undefined) => previo,
    });
    const mira = new QueryObserver<string>(cliente, opciones("4-4-2"));
    const suelta = mira.subscribe(() => {});
    expect(hayDatosDeAntes(cliente)).toBe(false);
    mira.setOptions(opciones("3-5-2"));
    expect(mira.getCurrentResult().data).toBe("el de antes");
    expect(hayDatosDeAntes(cliente)).toBe(true);
    suelta();
  });
});
