/** El grupo de un jugador en una clasificación propia, dentro de la tabla de
 *  Jugadores, y el sitio donde se cambia (2026-12-01, pedido del usuario:
 *  «que en la tabla Jugadores también sea posible asignar Grupos»).
 *
 *  Se ve la misma pastilla de siempre; encima va un desplegable invisible
 *  que ocupa toda la pastilla, así que al pulsarla se abre la lista nativa
 *  del navegador (con teclado y en el móvil, igual). Lo elegido se pinta al
 *  instante y se guarda detrás; si el servidor lo rechaza, vuelve a lo de
 *  antes. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { TEAM_ID } from "../../hooks/useTeam";
import { tx } from "../../i18n/tx";
import { api } from "../../services/api";
import type {
  ClasesDeJugador,
  ClasificacionPropia,
  JugadorDeClases,
} from "../../services/api";
import { conElJugadorMovido, grupoPropioDe } from "./clasificaciones";
import { fraseDePropia } from "./frases";
import { Pastilla } from "./comun";

const SIN_GRUPO = "sin";
const CLAVE = ["player-classes", TEAM_ID];

export function GrupoEnLaTabla({
  clasificacion,
  jugador,
}: {
  clasificacion: ClasificacionPropia;
  jugador: JugadorDeClases;
}) {
  const qc = useQueryClient();
  const cid = clasificacion.id;
  const mover = useMutation({
    mutationFn: (grupoId: number | null) =>
      api.setPlayerGroup(TEAM_ID, jugador.htPlayerId, cid, grupoId),
    onMutate: async (grupoId) => {
      await qc.cancelQueries({ queryKey: CLAVE });
      const antes = qc.getQueryData<ClasesDeJugador>(CLAVE);
      if (antes) {
        qc.setQueryData(
          CLAVE,
          conElJugadorMovido(antes, jugador.htPlayerId, cid, grupoId),
        );
      }
      return { antes };
    },
    onError: (_e, _g, ctx) => {
      if (ctx?.antes) qc.setQueryData(CLAVE, ctx.antes);
    },
    onSettled: () => qc.invalidateQueries({ queryKey: CLAVE }),
  });

  const p = fraseDePropia(clasificacion, jugador);
  if (!p) return <span className="text-[var(--muted)]">—</span>;
  const actual = grupoPropioDe(jugador, cid);
  return (
    <span
      title={p.frase}
      className="relative inline-flex rounded-full focus-within:ring-2 focus-within:ring-[var(--accent)]"
    >
      <Pastilla texto={p.grupo} color={p.color} />
      <span
        aria-hidden
        className="ml-0.5 self-center text-[10px] text-[var(--muted)]"
      >
        ▾
      </span>
      <select
        aria-label={tx("Mover a {{jugador}} a otro grupo", {
          jugador: jugador.name,
        })}
        value={actual ?? SIN_GRUPO}
        disabled={mover.isPending}
        onChange={(e) =>
          mover.mutate(
            e.target.value === SIN_GRUPO ? null : Number(e.target.value),
          )
        }
        className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
      >
        <option value={SIN_GRUPO}>{tx("Sin grupo")}</option>
        {clasificacion.groups.map((g) => (
          <option key={g.id} value={g.id}>
            {g.groupName}
          </option>
        ))}
      </select>
    </span>
  );
}
