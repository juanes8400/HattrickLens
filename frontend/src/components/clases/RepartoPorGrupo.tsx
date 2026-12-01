/** Reparto por grupo: a qué grupo de cada clasificación se va el salario
 *  semanal de la plantilla, o su TSI.
 *
 *  Es una suma, no un modelo: el salario o el TSI de cada jugador, tal como
 *  los da su ficha, repartidos según la clase que ya calcula
 *  `/player-classes`. Nació el 2026-11-18 como «Distribución del salario»
 *  (nombre del usuario), en Profundidad de plantilla; desde la 8.0.0
 *  (2026-11-26) vive en Jugadores, y desde la 8.12.0 (2026-11-28) suma
 *  también el TSI y se llama «Reparto por grupo». Desde la 8.18.0
 *  (2026-12-01, pedido del usuario) se dibuja en treemap, un rectángulo por
 *  grupo, en vez de la barra apilada. */
import { useEffect, useRef, useState } from "react";
import { ErrorState, Loading, Panel } from "../Panels";
import { Tabs } from "../Tabs";
import { money, number } from "../../hooks/useFormat";
import { usePlayerClasses } from "../../hooks/useTeam";
import i18n from "../../i18n";
import { tx } from "../../i18n/tx";
import { clasificacionesElegibles } from "./filtro";
import { Punto } from "./comun";
import {
  cuadricular,
  repartoPorGrupo,
  type Medida,
  type ParteDelReparto,
} from "./reparto";

export function RepartoPorGrupo() {
  const { data, isLoading, isError, error } = usePlayerClasses();
  const [clave, setClave] = useState("rentabilidad");
  const [medida, setMedida] = useState<Medida>("salario");
  if (isLoading) return <Loading />;
  if (isError || !data) return <ErrorState error={error} />;

  const lista = clasificacionesElegibles(data);
  const elegida = lista.find((c) => c.clave === clave) ?? lista[0];
  if (!elegida) return null;
  const { total, partes } = repartoPorGrupo(elegida.grupos, medida);
  const moneda = data.currency;
  const esSalario = medida === "salario";
  const cifra = (v: number) =>
    esSalario ? money(v, moneda) : tx("{{n}} TSI", { n: number(v) });

  return (
    <Panel
      title={
        esSalario
          ? tx("A quién va el salario, por clase")
          : tx("A quién va el TSI, por clase")
      }
      meta={
        esSalario
          ? tx("{{total}} por semana", { total: money(total, moneda) })
          : tx("{{total}} en total", { total: cifra(total) })
      }
      acciones={
        <div className="flex flex-wrap items-center gap-2">
          <Tabs
            modo="filtro"
            label={tx("Qué se reparte")}
            tabs={[
              { key: "salario", label: tx("Salario") },
              { key: "tsi", label: "TSI" },
            ]}
            active={medida}
            onChange={setMedida}
          />
          <Tabs
            modo="filtro"
            label={i18n.t("modulos.jugadores.clasificacion", "Clasificación")}
            tabs={lista.map((c) => ({ key: c.clave, label: c.nombre }))}
            active={elegida.clave}
            onChange={setClave}
          />
        </div>
      }
    >
      <div className="space-y-4 p-4">
        <Treemap
          partes={partes}
          cifra={cifra}
          ariaLabel={
            esSalario
              ? tx("Reparto del salario semanal por {{clasificacion}}", {
                  clasificacion: elegida.nombre,
                })
              : tx("Reparto del TSI por {{clasificacion}}", {
                  clasificacion: elegida.nombre,
                })
          }
        />
        <ul className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
          {partes.map((p) => (
            <li
              key={p.grupo.clave}
              className="flex items-baseline gap-2 text-sm"
            >
              <Punto color={p.grupo.color} />
              <span className="min-w-0 flex-1">
                <span className="font-medium">{p.grupo.nombre}</span>{" "}
                <span className="text-[var(--muted)]">
                  ·{" "}
                  {tx("{{n}} jugadores", {
                    n: number(p.grupo.jugadores.length),
                  })}
                </span>
              </span>
              <span className="whitespace-nowrap tabular-nums">
                {cifra(p.valor)}
              </span>
              <span className="w-16 whitespace-nowrap text-right font-medium tabular-nums">
                {`${p.pct.toFixed(2)} %`}
              </span>
            </li>
          ))}
        </ul>
        <p className="text-xs text-[var(--muted)]">
          {esSalario
            ? tx(
                "El salario semanal de cada jugador, sumado por grupo. Los grupos son los de Clasificación de jugadores.",
              )
            : tx(
                "El TSI de cada jugador, sumado por grupo. Los grupos son los de Clasificación de jugadores.",
              )}
        </p>
      </div>
    </Panel>
  );
}

/** El treemap: un rectángulo por grupo con área proporcional a su parte.
 *
 *  Va a mano y no con ECharts: son cuatro o cinco cajas, y registrar el tipo
 *  «treemap» habría sumado su peso al trozo de gráficas de toda la app. Se
 *  mide el ancho real para que la cuenta salga en píxeles y cada etiqueta
 *  sepa si cabe.
 *
 *  Cada caja lleva un hueco de 2px del color de fondo, para que dos grupos
 *  vecinos no se confundan aunque sus colores se parezcan; el relleno es el
 *  color del grupo rebajado, y el texto va en tinta normal para que se lea en
 *  claro y en oscuro. */
function Treemap({
  partes,
  cifra,
  ariaLabel,
}: {
  partes: ParteDelReparto[];
  cifra: (v: number) => string;
  ariaLabel: string;
}) {
  const lienzo = useRef<HTMLDivElement>(null);
  const [ancho, setAncho] = useState(0);
  useEffect(() => {
    const el = lienzo.current;
    if (!el) return;
    setAncho(el.clientWidth);
    const vigia = new ResizeObserver(() => setAncho(el.clientWidth));
    vigia.observe(el);
    return () => vigia.disconnect();
  }, []);
  // Más ancho que alto, pero sin pasarse en un móvil ni en una pantalla
  // grande.
  const alto = Math.round(Math.min(320, Math.max(180, ancho * 0.4)));
  const cajas = cuadricular(
    partes.map((p) => p.valor),
    ancho,
    alto,
  );

  return (
    <div
      ref={lienzo}
      className="relative w-full overflow-hidden rounded"
      style={{ height: alto }}
      role="img"
      aria-label={ariaLabel}
    >
      {partes.map((p, i) => {
        const c = cajas[i];
        if (!c) return null;
        const w = c.w - 2;
        const h = c.h - 2;
        const conNombre = w >= 72 && h >= 36;
        const conCifra = conNombre && h >= 58;
        return (
          <div
            key={p.grupo.clave}
            className="absolute overflow-hidden rounded px-2 py-1.5 text-xs"
            style={{
              left: c.x + 1,
              top: c.y + 1,
              width: Math.max(0, w),
              height: Math.max(0, h),
              background: `color-mix(in srgb, ${p.grupo.color} 30%, var(--surface))`,
              boxShadow: `inset 0 0 0 1px color-mix(in srgb, ${p.grupo.color} 60%, transparent)`,
            }}
            title={`${p.grupo.nombre} · ${p.pct.toFixed(2)} % · ${cifra(p.valor)}`}
          >
            {conNombre && (
              <>
                <div className="truncate font-medium text-[var(--text)]">
                  {p.grupo.nombre}
                </div>
                <div className="font-semibold tabular-nums text-[var(--text)]">
                  {`${p.pct.toFixed(2)} %`}
                </div>
                {conCifra && (
                  <div className="truncate tabular-nums text-[var(--muted)]">
                    {cifra(p.valor)}
                  </div>
                )}
              </>
            )}
          </div>
        );
      })}
    </div>
  );
}
