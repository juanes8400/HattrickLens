import { useLesiones } from "../hooks/useTeam";
import { tx } from "../i18n/tx";
import { estado, filas, type Fila } from "../pages/lesionesTexto";
import { CruzRoja, Curita, Tarjeta } from "./IconosDeBaja";
import { Panel } from "./Panels";
import { Pildoras } from "./Pildoras";
import { PlayerLink } from "./PlayerLink";

/** Qué partido se prepara y quién no puede jugarlo (2027-01-02, pedido del
 *  usuario). Quien tiene tres tarjetas se pierde el próximo OFICIAL; un
 *  amistoso sí lo puede jugar, y por eso hay que decir cuál es. */
export function BajasDelOnce({
  amistoso,
  onChange,
}: {
  amistoso: boolean;
  onChange: (amistoso: boolean) => void;
}) {
  const { data } = useLesiones();
  const bajas = data ? filas(data) : [];
  return (
    <Panel
      title={tx("Bajas")}
      acciones={
        <Pildoras
          etiqueta={tx("Para qué partido es el once")}
          opciones={[
            { key: "oficial", label: tx("Partido oficial") },
            { key: "amistoso", label: tx("Amistoso") },
          ]}
          elegida={amistoso ? "amistoso" : "oficial"}
          onChange={(v) => onChange(v === "amistoso")}
        />
      }
    >
      {data && bajas.length === 0 && (
        <p className="px-4 py-3 text-sm text-[var(--muted)]">
          {tx("Nadie está lesionado, magullado ni sancionado.")}
        </p>
      )}
      <ul className="divide-y divide-[var(--border)]">
        {bajas.map((f) => {
          const fuera = noJuega(f, amistoso);
          return (
            <li
              key={`${f.tipo}-${f.htPlayerId}`}
              className="flex items-center justify-between gap-3 px-4 py-2 text-sm"
            >
              <span className="flex min-w-0 items-center gap-2">
                {f.tipo === "sancion" ? (
                  <Tarjeta color="roja" />
                ) : f.weeks >= 1 ? (
                  <CruzRoja />
                ) : (
                  <Curita />
                )}
                <PlayerLink htPlayerId={f.htPlayerId} name={f.name} />
              </span>
              <span
                className={`text-right text-xs ${fuera ? "text-[var(--danger)]" : "text-[var(--muted)]"}`}
              >
                {estado(f)} ·{" "}
                {fuera
                  ? tx("fuera del once")
                  : f.tipo === "sancion"
                    ? tx("no cuenta en amistosos")
                    : tx("puede jugar")}
              </span>
            </li>
          );
        })}
      </ul>
      {data && !data.cardsRead && (
        <p className="px-4 py-2 text-xs text-[var(--muted)]">
          {tx("Las sanciones se ven desde la próxima sincronización.")}
        </p>
      )}
    </Panel>
  );
}

function noJuega(f: Fila, amistoso: boolean): boolean {
  return f.tipo === "sancion" ? !amistoso : f.weeks >= 1;
}
