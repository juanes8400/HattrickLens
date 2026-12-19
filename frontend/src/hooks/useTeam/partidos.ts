/** Hooks de partidos.
 *
 *  Sale de partir `hooks/useTeam.ts`, 601 lineas que abrian 26 de las 31
 *  pantallas. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../hooks/useTeam"` sigue valiendo igual.
 */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const useMatches = (includeFriendlies = false, season?: number | null) =>
  useConsulta({
    queryKey: ["matches", TEAM_ID, includeFriendlies, season ?? null],
    queryFn: () => api.matches(TEAM_ID, includeFriendlies, season),
  });

export const useMatchDetail = (htMatchId: number | null) =>
  useConsulta({
    queryKey: ["match", TEAM_ID, htMatchId],
    queryFn: () => api.matchDetail(TEAM_ID, htMatchId as number),
    enabled: htMatchId != null,
  });

/** El parte del último partido jugado, contra lo que dijimos antes de jugarlo.
 *  Encabeza Cambios. Devuelve `null` mientras no haya ningún partido jugado. */
export const useLastMatchReport = () =>
  useConsulta({
    queryKey: ["last-match-report", TEAM_ID],
    queryFn: () => api.lastMatchReport(TEAM_ID),
  });

/** La autopsia del último partido, debajo de su parte (2026-11-22). */
export const useMatchAutopsy = () =>
  useConsulta({
    queryKey: ["match-autopsy", TEAM_ID],
    queryFn: () => api.matchAutopsy(TEAM_ID),
  });

/** El próximo partido oficial, de cualquier competición (2026-11-18). */
export const useNextOfficialMatch = () =>
  useConsulta({
    queryKey: ["next-official-match", TEAM_ID],
    queryFn: () => api.nextOfficialMatch(TEAM_ID),
  });
