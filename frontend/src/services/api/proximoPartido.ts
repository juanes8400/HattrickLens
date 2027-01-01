/** Preparar partido (2027-01-02): tu próximo partido y el once que mandaste.
 *  Lo del rival lo da `rivalScouting`. */
import { request } from "./nucleo";

/** Alguien del once enviado que no puede jugar, o que juega tocado. */
export interface BajaDelOnceEnviado {
  htPlayerId: number;
  name: string;
  kind: "suspended" | "injured" | "bruised";
  weeks: number;
}

export interface ProximoPartido {
  matchId: number;
  playedAt: string;
  competition: string;
  isFriendly: boolean;
  isHome: boolean;
  homeName: string;
  awayName: string;
  rivalHtTeamId: number;
  rivalName: string;
  /** `null` si falta más de un día: Hattrick no lo pronostica antes. */
  weather: { label: string; icon: string } | null;
  /** Lo que dice Hattrick; `null` si no lo dijo. */
  ordersGiven: boolean | null;
  lineup: {
    formation: string | null;
    tactic: string | null;
    absences: BajaDelOnceEnviado[];
  } | null;
}

export const apiProximoPartido = {
  nextMatch: (teamId: number) =>
    request<{ match: ProximoPartido | null }>(`/teams/${teamId}/next-match`),
};
