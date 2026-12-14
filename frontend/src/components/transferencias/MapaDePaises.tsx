/** El mapa de países de Transferencias (2026-11-27): a dónde se fueron las
 *  ventas, o de dónde son los jugadores, en ganancia o en ROI.
 *
 *  Un mapa del mundo y, debajo, Europa ampliada, porque ahí va casi todo y en
 *  el mundial no se distingue. Los países que a esta escala no se dibujan
 *  (Andorra, Malta, Comoras…) van como un punto. Lo que no tiene país, al
 *  círculo del Atlántico. Rayado: menos de tres ventas. Al tocar un país se
 *  abre debajo lo suyo, con la lista de jugadores si cabe. */
import { useMemo, useState } from "react";
import clsx from "clsx";
import { Bandera, Lamina, type PinturaDelMapa } from "./Lamina";
import { useLaminas } from "./mundo";
import type { PlayerBalanceRow } from "../../services/api";
import { compact, decimal, money } from "../../hooks/useFormat";
import { tx } from "../../i18n/tx";
import { Panel, Empty } from "../Panels";
import { PlayerLink } from "../PlayerLink";
import {
  LIMITE,
  MINIMO_DE_VENTAS,
  SIN_ZONA,
  agruparPorZona,
  colorDelValor,
  mejoresYPeores,
  paletaDelMapa,
  valorDeLaZona,
  type CampoDelMapa,
  type ModoDelMapa,
  type PaletaDelMapa,
  type Zona,
  nombreDeLaZona,
} from "./zonasDelMapa";

function formatoDelValor(v: number, modo: ModoDelMapa): string {
  const signo = v > 0 ? "+" : v < 0 ? "−" : "";
  return modo === "roi"
    ? `${signo}${decimal(Math.abs(v))} %`
    : `${signo}${compact(Math.abs(v))}`;
}

function Leyenda({
  modo,
  paleta,
}: {
  modo: ModoDelMapa;
  paleta: PaletaDelMapa;
}) {
  const pasos = Array.from({ length: 11 }, (_, i) =>
    colorDelValor(((i - 5) / 5) * LIMITE[modo], modo, paleta),
  );
  const extremo = modo === "roi" ? "100 %" : compact(LIMITE[modo]);
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--muted)]">
      <div className="flex items-center gap-1.5">
        <span className="tabular-nums">≤ −{extremo}</span>
        <span
          className="h-2.5 w-28 rounded-sm"
          style={{
            background: `linear-gradient(to right, ${pasos.join(",")})`,
          }}
        />
        <span className="tabular-nums">≥ +{extremo}</span>
      </div>
      <div className="flex items-center gap-1.5">
        <span
          className="h-2.5 w-4 rounded-sm border border-[var(--border)]"
          style={{
            background: `repeating-linear-gradient(45deg, ${paleta.medio} 0 2px, color-mix(in srgb, ${paleta.raya} 45%, ${paleta.medio}) 2px 3px)`,
          }}
        />
        {tx("menos de {{v0}}", { v0: MINIMO_DE_VENTAS })}
      </div>
    </div>
  );
}

function Detalle({
  zona,
  campo,
  modo,
  moneda,
}: {
  zona: Zona | null;
  campo: CampoDelMapa;
  modo: ModoDelMapa;
  moneda: string;
}) {
  // «y N más» abre la lista entera (2026-12-14, pedido del usuario: no
  // encontraba a Ireneo Rodríguez, el 35.º de 45 ventas a Italia, porque sólo
  // se veían las 8 mejores y el resto no había forma de verlo).
  const [todos, setTodos] = useState(false);
  if (!zona)
    return (
      <p className="rounded-md border border-dashed border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)]">
        {tx("Toca un país para ver sus jugadores.")}
      </p>
    );
  const roi = valorDeLaZona(zona, "roi");
  const VISIBLES = 8;
  return (
    <div className="rounded-md border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2 text-sm">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="flex items-center gap-1.5 font-semibold">
          <Bandera clave={zona.clave} />
          {nombreDeLaZona(zona.clave, campo)}
        </span>
        <span className="text-xs text-[var(--muted)]">
          {campo === "destino"
            ? tx("{{v0}} ventas", { v0: zona.n })
            : tx("{{v0}} jugadores", { v0: zona.n })}
        </span>
        <span
          className="text-xs font-medium tabular-nums"
          style={{
            color: zona.saldo >= 0 ? "var(--positive)" : "var(--danger)",
          }}
        >
          {tx("Ganancia")} {money(zona.saldo, moneda)}
        </span>
        {roi != null && (
          <span
            className="text-xs font-medium tabular-nums"
            style={{ color: roi >= 0 ? "var(--positive)" : "var(--danger)" }}
          >
            ROI {formatoDelValor(roi, "roi")}
          </span>
        )}
      </div>
      <ul className="mt-1.5 grid gap-x-4 gap-y-0.5 text-xs sm:grid-cols-2">
        {(todos ? zona.jugadores : zona.jugadores.slice(0, VISIBLES)).map(
          (j, i) => (
            <li
              key={`${j.id}-${i}`}
              className="flex min-w-0 justify-between gap-2"
            >
              <span className="truncate">
                <PlayerLink htPlayerId={j.id} name={j.nombre} />
              </span>
              <span
                className="shrink-0 tabular-nums"
                style={{
                  color: j.saldo >= 0 ? "var(--positive)" : "var(--danger)",
                }}
              >
                {formatoDelValor(j.saldo, "absoluto")}
              </span>
            </li>
          ),
        )}
      </ul>
      {zona.jugadores.length > VISIBLES && (
        <button
          type="button"
          aria-expanded={todos}
          onClick={() => setTodos((antes) => !antes)}
          className="mt-1 text-xs text-[var(--muted)] underline decoration-[var(--border)] underline-offset-2 hover:text-[var(--accent)]"
        >
          {todos
            ? tx("Ver menos")
            : tx("y {{v0}} más", { v0: zona.jugadores.length - VISIBLES })}
        </button>
      )}
      {modo === "roi" && (
        <p className="mt-1 text-[11px] text-[var(--muted)]">
          {tx("Sólo cuentan los que costaron algo: sin inversión no hay ROI.")}
        </p>
      )}
    </div>
  );
}

export function MapaDePaises({
  filas,
  campo,
  modo,
  moneda,
  isDark,
  filtro,
}: {
  filas: PlayerBalanceRow[];
  campo: CampoDelMapa;
  modo: ModoDelMapa;
  moneda: string;
  isDark: boolean;
  /** Tocar un país filtra la página por él (2026-11-28). Con esto, el país
   *  elegido ES el filtro: quitarlo desde arriba también lo deselecciona. */
  filtro?: { seleccion: string | null; onToca: (zona: string) => void };
}) {
  const dibujos = useLaminas();
  const [encima, setEncima] = useState<string | null>(null);
  const [tocada, setTocada] = useState<string | null>(null);
  const datos = useMemo(
    () => agruparPorZona(filas, campo, modo),
    [filas, campo, modo],
  );
  const paleta = paletaDelMapa(isDark);
  const pintura: PinturaDelMapa = {
    relleno: (clave) => {
      const z = datos.get(clave);
      const v = z ? valorDeLaZona(z, modo) : null;
      return v == null ? paleta.tierra : colorDelValor(v, modo, paleta);
    },
    rayada: (clave) => {
      const z = datos.get(clave);
      return z != null && z.n < MINIMO_DE_VENTAS;
    },
    tiene: (clave) => datos.has(clave),
  };

  const titulo =
    campo === "destino"
      ? modo === "absoluto"
        ? tx("Ganancia por país de destino")
        : tx("ROI por país de destino")
      : modo === "absoluto"
        ? tx("Ganancia por nacionalidad")
        : tx("ROI por nacionalidad");
  const ayuda =
    campo === "destino"
      ? modo === "absoluto"
        ? tx(
            "Suma el saldo de los jugadores según el país del club que los compró. El círculo del Atlántico reúne las salidas sin venta y las ventas cuyo destino no se conoce.",
          )
        : tx(
            "El saldo dividido entre lo invertido, según el país del club que compró a cada jugador. El círculo del Atlántico reúne las salidas sin venta y las ventas cuyo destino no se conoce.",
          )
      : modo === "absoluto"
        ? tx(
            "Suma el saldo según el país de nacimiento de cada jugador. El círculo del Atlántico reúne a los que no se les conoce.",
          )
        : tx(
            "El saldo dividido entre lo invertido, según el país de nacimiento de cada jugador. El círculo del Atlántico reúne a los que no se les conoce.",
          );

  if (datos.size === 0)
    return (
      <Panel title={titulo} ayuda={ayuda}>
        <Empty>{tx("Todavía no hay ventas con estos datos.")}</Empty>
      </Panel>
    );

  const elegida = filtro ? filtro.seleccion : tocada;
  const activa = encima ?? elegida;
  const tocar = (clave: string) =>
    filtro
      ? filtro.onToca(clave)
      : setTocada((antes) => (antes === clave ? null : clave));
  const tabla = mejoresYPeores(datos, modo);
  const sinZona = datos.get(SIN_ZONA);
  const conPais = [...datos.values()].filter((z) => z.clave !== SIN_ZONA);
  const meta =
    campo === "destino"
      ? tx("{{v0}} países · {{v1}} sin determinar", {
          v0: conPais.length,
          v1: sinZona?.n ?? 0,
        })
      : tx("{{v0}} nacionalidades · {{v1}} sin determinar", {
          v0: conPais.length,
          v1: sinZona?.n ?? 0,
        });
  const etiquetaDelValor = modo === "roi" ? tx("ROI") : tx("Ganancia");

  return (
    <Panel title={titulo} ayuda={ayuda} meta={meta}>
      <div className="space-y-3 p-4">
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
                  ? { n: sinZona.n, etiqueta: nombreDeLaZona(SIN_ZONA, campo) }
                  : null
              }
              europa={false}
              etiqueta={titulo}
            />
            <div>
              <p className="mb-1 text-xs text-[var(--muted)]">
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
            </div>
          </>
        )}
        <Leyenda modo={modo} paleta={paleta} />
        <Detalle
          key={activa ?? ""}
          zona={activa ? (datos.get(activa) ?? null) : null}
          campo={campo}
          modo={modo}
          moneda={moneda}
        />
        <div>
          <p className="mb-1 text-xs text-[var(--muted)]">
            {tx("Los mejores y los peores, entre los que tienen {{v0}} o más", {
              v0: MINIMO_DE_VENTAS,
            })}
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[var(--muted)]">
                  <th className="py-1 text-left font-normal">
                    {campo === "destino" ? tx("País") : tx("Nacionalidad")}
                  </th>
                  <th className="py-1 text-right font-normal">
                    {campo === "destino" ? tx("Ventas") : tx("Jugadores")}
                  </th>
                  <th className="py-1 text-right font-normal">
                    {etiquetaDelValor}
                  </th>
                </tr>
              </thead>
              <tbody>
                {[...tabla, ...(sinZona ? [sinZona] : [])].map((z, i) =>
                  z == null ? (
                    <tr key={`…${i}`}>
                      <td
                        colSpan={3}
                        className="py-0.5 text-center text-[var(--muted)]"
                      >
                        …
                      </td>
                    </tr>
                  ) : (
                    <tr
                      key={z.clave}
                      onClick={() => tocar(z.clave)}
                      className={clsx(
                        "cursor-pointer border-t border-[var(--border)] hover:bg-[var(--surface-2)]",
                        activa === z.clave && "bg-[var(--surface-2)]",
                      )}
                    >
                      <td className="py-1">
                        <span className="flex items-center gap-1.5">
                          <span
                            className="inline-block h-2 w-2 shrink-0 rounded-[2px]"
                            style={{
                              background: colorDelValor(
                                valorDeLaZona(z, modo) ?? 0,
                                modo,
                                paleta,
                              ),
                            }}
                          />
                          <Bandera clave={z.clave} />
                          {nombreDeLaZona(z.clave, campo)}
                        </span>
                      </td>
                      <td className="py-1 text-right tabular-nums">{z.n}</td>
                      <td className="py-1 text-right tabular-nums">
                        {valorDeLaZona(z, modo) == null
                          ? "?"
                          : formatoDelValor(valorDeLaZona(z, modo)!, modo)}
                      </td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Panel>
  );
}
