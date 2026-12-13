/** Jugadores → Mapas (2026-11-28, pedido del usuario): de dónde es tu
 *  plantilla actual.
 *
 *  El mismo mapa de Transferencias (mundo y Europa ampliada, las cuatro ligas
 *  británicas por separado, Oceanía junta) con un selector de qué colorea:
 *  jugadores, TSI, sueldo, valor de mercado, HTMS o HTMS28. Jugadores, TSI,
 *  sueldo y valor de mercado se SUMAN por país; HTMS y HTMS28 se PROMEDIAN,
 *  porque sumarlos premiaría al país con más jugadores y no al mejor (regla del
 *  usuario). Al tocar un país, sus jugadores.
 *
 *  EL VALOR DE MERCADO (2026-11-30, pedido del usuario) es el precio por
 *  comparables de cada jugador, el número grande de su ficha. Quien no tiene
 *  ventas parecidas no tiene precio, y no se cuenta como cero: su país se pinta
 *  RAYADO, para que una suma incompleta no pase por completa. */
import { useMemo, useState } from "react";
import clsx from "clsx";
import { ErrorState, Loading, Panel, SinDatos } from "../components/Panels";
import { PlayerLink } from "../components/PlayerLink";
import { Tabs } from "../components/Tabs";
import {
  Bandera,
  Lamina,
  type PinturaDelMapa,
} from "../components/transferencias/Lamina";
import { useLaminas } from "../components/transferencias/mundo";
import {
  SIN_ZONA,
  nombreDeLaZona,
  paletaDelMapa,
} from "../components/transferencias/zonasDelMapa";
import { compact, decimal, money, number } from "../hooks/useFormat";
import { useIsDarkTheme } from "../hooks/useTheme";
import { usePreciosComparables, useSquad } from "../hooks/useTeam";
import { tx } from "../i18n/tx";
import type { SquadPlayer } from "../services/api";

type Metrica = "jugadores" | "tsi" | "sueldo" | "valor" | "htms" | "htms28";

interface Pais {
  clave: string;
  jugadores: SquadPlayer[];
  tsi: number;
  sueldo: number;
  /** Suma del precio por comparables de quienes lo tienen. */
  valor: number;
  /** Cuántos de sus jugadores no tienen precio por comparables. */
  sinValor: number;
  htms: number;
  htms28: number;
}

function valorDe(p: Pais, metrica: Metrica): number {
  const n = p.jugadores.length;
  switch (metrica) {
    case "jugadores":
      return n;
    case "tsi":
      return p.tsi;
    case "sueldo":
      return p.sueldo;
    case "valor":
      return p.valor;
    case "htms":
      return n ? p.htms / n : 0;
    case "htms28":
      return n ? p.htms28 / n : 0;
  }
}

function hex(c: string): [number, number, number] {
  const v = parseInt(c.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

function mezcla(a: string, b: string, t: number): string {
  const [r1, g1, b1] = hex(a);
  const [r2, g2, b2] = hex(b);
  const m = (x: number, y: number) => Math.round(x + (y - x) * t);
  return `rgb(${m(r1, r2)}, ${m(g1, g2)}, ${m(b1, b2)})`;
}

export function MapaDeLaPlantillaPage() {
  const isDark = useIsDarkTheme();
  const squad = useSquad();
  const precios = usePreciosComparables();
  const dibujos = useLaminas();
  const [metrica, setMetrica] = useState<Metrica>("jugadores");
  const [encima, setEncima] = useState<string | null>(null);
  const [elegida, setElegida] = useState<string | null>(null);

  // El precio de cada jugador; `null` si no tiene ventas parecidas o si
  // todavía no se pudo medir. Mientras la consulta no llega, mapa vacío.
  const precioDe = useMemo(() => {
    const porId = new Map<number, number | null>();
    for (const j of precios.data?.jugadores ?? [])
      porId.set(j.htPlayerId, j.media);
    return porId;
  }, [precios.data]);

  const paises = useMemo(() => {
    const porClave = new Map<string, Pais>();
    for (const j of squad.data?.players ?? []) {
      const clave = j.mapRegion ?? SIN_ZONA;
      const p = porClave.get(clave) ?? {
        clave,
        jugadores: [],
        tsi: 0,
        sueldo: 0,
        valor: 0,
        sinValor: 0,
        htms: 0,
        htms28: 0,
      };
      p.jugadores.push(j);
      p.tsi += j.tsi;
      p.sueldo += j.salary;
      const precio = precioDe.get(j.htPlayerId) ?? null;
      if (precio == null) p.sinValor += 1;
      else p.valor += precio;
      p.htms += j.htms;
      p.htms28 += j.htms28;
      porClave.set(clave, p);
    }
    return porClave;
  }, [squad.data, precioDe]);

  if (squad.isLoading) return <Loading />;
  if (squad.isError) return <ErrorState error={squad.error} />;
  if (!squad.data) return <SinDatos />;

  const moneda = squad.data.currency;
  const paleta = paletaDelMapa(isDark);
  // Un solo tono, de claro a oscuro: aquí no hay «ganar» ni «perder», sólo
  // más o menos.
  const claro = isDark ? "#22304f" : "#dbe4fb";
  const fuerte = isDark ? "#6f95ff" : "#2f55c9";
  const conPais = [...paises.values()].filter((p) => p.clave !== SIN_ZONA);
  const valores = conPais.map((p) => valorDe(p, metrica));
  // Las sumas, desde cero; los promedios, de su mínimo a su máximo: un HTMS
  // medio de 900 contra 1.000 no es «casi lo mismo», es lo que se quiere ver.
  const promedio = metrica === "htms" || metrica === "htms28";
  const minimo = promedio && valores.length ? Math.min(...valores) : 0;
  const maximo = valores.length ? Math.max(...valores) : 0;
  const tono = (v: number) =>
    mezcla(
      claro,
      fuerte,
      // Desde un 20 %: el más bajo con dato no debe confundirse con «sin
      // jugadores», que va en el color de la tierra.
      0.2 + 0.8 * (maximo > minimo ? (v - minimo) / (maximo - minimo) : 1),
    );
  const pintura: PinturaDelMapa = {
    relleno: (clave) => {
      const p = paises.get(clave);
      return p ? tono(valorDe(p, metrica)) : paleta.tierra;
    },
    // Sólo con el valor de mercado: una suma a la que le falta alguien.
    rayada: (clave) =>
      metrica === "valor" &&
      precios.data != null &&
      (paises.get(clave)?.sinValor ?? 0) > 0,
    tiene: (clave) => paises.has(clave),
  };
  const formato = (v: number) =>
    metrica === "sueldo" || metrica === "valor"
      ? money(v, moneda)
      : metrica === "jugadores"
        ? number(v)
        : metrica === "tsi"
          ? compact(v)
          : decimal(v, 2);
  const activa = encima ?? elegida;
  const tocar = (clave: string) =>
    setElegida((antes) => (antes === clave ? null : clave));
  const sinZona = paises.get(SIN_ZONA);
  const orden = [...conPais].sort(
    (a, b) => valorDe(b, metrica) - valorDe(a, metrica),
  );
  const detalle = activa ? (paises.get(activa) ?? null) : null;
  const titulo = tx("De dónde es tu plantilla");

  return (
    <div className="space-y-4">
      <p className="text-sm text-[var(--muted)]">
        {tx(
          "La nacionalidad de los jugadores que tienes hoy. Jugadores, TSI, sueldo y valor de mercado se suman por país; HTMS y HTMS28 se promedian.",
        )}
      </p>
      <Panel
        title={titulo}
        meta={tx("{{v0}} jugadores · {{v1}} nacionalidades", {
          v0: squad.data.players.length,
          v1: conPais.length,
        })}
        acciones={
          <Tabs
            modo="filtro"
            label={tx("Qué colorea el mapa")}
            active={metrica}
            onChange={setMetrica}
            tabs={[
              { key: "jugadores", label: tx("Jugadores") },
              { key: "tsi", label: "TSI" },
              { key: "sueldo", label: tx("Sueldo") },
              { key: "valor", label: tx("Valor de mercado") },
              { key: "htms", label: "HTMS" },
              { key: "htms28", label: "HTMS28" },
            ]}
          />
        }
      >
        <div className="grid gap-4 p-4 xl:grid-cols-[3fr_2fr]">
          <div className="min-w-0 space-y-3">
            {!dibujos ? (
              <div className="aspect-[2/1] w-full animate-pulse rounded-md bg-[var(--surface-2)]" />
            ) : (
              <>
                <Lamina
                  dibujo={dibujos.mundo}
                  pintura={pintura}
                  colores={paleta}
                  activa={activa}
                  onEncima={setEncima}
                  onToca={tocar}
                  circulo={
                    sinZona
                      ? {
                          n: sinZona.jugadores.length,
                          etiqueta: nombreDeLaZona(SIN_ZONA, "nacionalidad"),
                        }
                      : null
                  }
                  europa={false}
                  etiqueta={titulo}
                />
                <p className="text-xs text-[var(--muted)]">
                  {tx("Europa, ampliada")}
                </p>
                <Lamina
                  dibujo={dibujos.europa}
                  pintura={pintura}
                  colores={paleta}
                  activa={activa}
                  onEncima={setEncima}
                  onToca={tocar}
                  europa
                  etiqueta={tx("{{v0}}, Europa ampliada", { v0: titulo })}
                />
              </>
            )}
            <div className="flex items-center gap-1.5 text-xs text-[var(--muted)]">
              <span className="tabular-nums">{formato(minimo)}</span>
              <span
                className="h-2.5 w-28 rounded-sm"
                style={{
                  background: `linear-gradient(to right, ${mezcla(claro, fuerte, 0.2)}, ${fuerte})`,
                }}
              />
              <span className="tabular-nums">{formato(maximo)}</span>
            </div>
            {metrica === "valor" && (
              <p className="text-xs text-[var(--muted)]">
                {precios.isLoading
                  ? tx("Calculando el precio por comparables…")
                  : precios.isError
                    ? tx("No se pudo calcular el precio por comparables.")
                    : tx(
                        "Rayado: algún jugador de ese país no tiene precio por comparables; la suma es sólo de los que lo tienen.",
                      )}
              </p>
            )}
          </div>

          <div className="min-w-0 space-y-3">
            {detalle ? (
              <div className="rounded-md border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2 text-sm">
                <div className="flex items-center gap-1.5 font-semibold">
                  <Bandera clave={detalle.clave} />
                  {nombreDeLaZona(detalle.clave, "nacionalidad")}
                  <span className="text-xs font-normal text-[var(--muted)]">
                    · {tx("{{v0}} jugadores", { v0: detalle.jugadores.length })}
                  </span>
                </div>
                <table className="mt-1.5 w-full text-xs">
                  <thead>
                    <tr className="text-[var(--muted)]">
                      <th className="py-0.5 text-left font-normal">
                        {tx("Jugador")}
                      </th>
                      <th className="py-0.5 pl-2 text-right font-normal">
                        TSI
                      </th>
                      <th className="py-0.5 pl-2 text-right font-normal">
                        {tx("Sueldo")}
                      </th>
                      <th className="py-0.5 pl-2 text-right font-normal">
                        {tx("Valor")}
                      </th>
                      <th className="py-0.5 pl-2 text-right font-normal">
                        HTMS
                      </th>
                      <th className="py-0.5 pl-2 text-right font-normal">
                        HTMS28
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...detalle.jugadores]
                      .sort((a, b) => b.tsi - a.tsi)
                      .map((j) => (
                        <tr
                          key={j.htPlayerId}
                          className="border-t border-[var(--border)]"
                        >
                          <td className="py-1">
                            <PlayerLink
                              htPlayerId={j.htPlayerId}
                              name={j.name}
                            />
                          </td>
                          <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                            {number(j.tsi)}
                          </td>
                          <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                            {money(j.salary, moneda)}
                          </td>
                          <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                            {precioDe.get(j.htPlayerId) != null
                              ? money(precioDe.get(j.htPlayerId)!, moneda)
                              : "-"}
                          </td>
                          <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                            {number(j.htms)}
                          </td>
                          <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                            {number(j.htms28)}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="rounded-md border border-dashed border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)]">
                {tx("Toca un país para ver sus jugadores.")}
              </p>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-[var(--muted)]">
                    <th className="py-1 text-left font-normal">
                      {tx("Nacionalidad")}
                    </th>
                    <th className="py-1 pl-2 text-right font-normal">
                      {tx("Jugadores")}
                    </th>
                    <th className="py-1 pl-2 text-right font-normal">TSI</th>
                    <th className="py-1 pl-2 text-right font-normal">
                      {tx("Sueldo")}
                    </th>
                    <th className="py-1 pl-2 text-right font-normal">
                      {tx("Valor")}
                    </th>
                    <th className="py-1 pl-2 text-right font-normal">HTMS</th>
                    <th className="py-1 pl-2 text-right font-normal">HTMS28</th>
                  </tr>
                </thead>
                <tbody>
                  {[...orden, ...(sinZona ? [sinZona] : [])].map((p) => {
                    const n = p.jugadores.length;
                    return (
                      <tr
                        key={p.clave}
                        onClick={() => tocar(p.clave)}
                        className={clsx(
                          "cursor-pointer border-t border-[var(--border)] hover:bg-[var(--surface-2)]",
                          activa === p.clave && "bg-[var(--surface-2)]",
                        )}
                      >
                        <td className="py-1">
                          <span className="flex items-center gap-1.5">
                            <span
                              className="inline-block h-2 w-2 shrink-0 rounded-[2px]"
                              style={{ background: pintura.relleno(p.clave) }}
                            />
                            <Bandera clave={p.clave} />
                            {nombreDeLaZona(p.clave, "nacionalidad")}
                          </span>
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {n}
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {compact(p.tsi)}
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {compact(p.sueldo)}
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {!precios.data
                            ? "?"
                            : p.sinValor === n
                              ? "-"
                              : compact(p.valor)}
                          {precios.data && p.sinValor > 0 && p.sinValor < n
                            ? "*"
                            : ""}
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {n ? decimal(p.htms / n, 2) : "-"}
                        </td>
                        <td className="whitespace-nowrap py-1 pl-2 text-right tabular-nums">
                          {n ? decimal(p.htms28 / n, 2) : "-"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-[var(--muted)]">
              {tx(
                "TSI, sueldo y valor, sumados por país; HTMS y HTMS28, la media de sus jugadores. * a algún jugador le falta el precio por comparables.",
              )}
            </p>
          </div>
        </div>
      </Panel>
    </div>
  );
}
