/** Reparto por grupo: a qué grupo de cada clasificación se va el salario
 *  semanal de la plantilla, o su TSI.
 *
 *  Es una suma, no un modelo: el salario o el TSI de cada jugador, tal como
 *  los da su ficha, repartidos según la clase que ya calcula
 *  `/player-classes`. Nació el 2026-11-18 como «Distribución del salario»
 *  (nombre del usuario), en Profundidad de plantilla; desde la 8.0.0
 *  (2026-11-26) vive en Jugadores, y desde la 8.12.0 (2026-11-28) suma
 *  también el TSI y se llama «Reparto por grupo». */
import { useState } from "react";
import { ErrorState, Loading, Panel } from "../Panels";
import { Tabs } from "../Tabs";
import { money, number } from "../../hooks/useFormat";
import { usePlayerClasses } from "../../hooks/useTeam";
import i18n from "../../i18n";
import { tx } from "../../i18n/tx";
import { clasificacionesElegibles } from "./filtro";
import { Punto } from "./comun";
import { repartoPorGrupo, type Medida } from "./reparto";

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
        {/* La barra suma el 100 % de la medida elegida. Cada tramo lleva un
            hueco de 2px del color de fondo, para que dos grupos vecinos no
            se confundan aunque sus colores se parezcan. */}
        <div
          className="flex h-6 w-full gap-[2px] overflow-hidden rounded"
          role="img"
          aria-label={
            esSalario
              ? tx("Reparto del salario semanal por {{clasificacion}}", {
                  clasificacion: elegida.nombre,
                })
              : tx("Reparto del TSI por {{clasificacion}}", {
                  clasificacion: elegida.nombre,
                })
          }
        >
          {partes
            .filter((p) => p.valor > 0)
            .map((p) => (
              <div
                key={p.grupo.clave}
                className="h-full first:rounded-l last:rounded-r"
                style={{ width: `${p.pct}%`, background: p.grupo.color }}
                title={`${p.grupo.nombre} · ${Math.round(p.pct)} % · ${cifra(p.valor)}`}
              />
            ))}
        </div>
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
              <span className="w-12 text-right font-medium tabular-nums">
                {`${Math.round(p.pct)} %`}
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
