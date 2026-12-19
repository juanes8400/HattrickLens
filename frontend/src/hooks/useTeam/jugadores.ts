/** Hooks de jugadores.
 *
 *  Sale de partir `hooks/useTeam.ts`, 601 lineas que abrian 26 de las 31
 *  pantallas. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../hooks/useTeam"` sigue valiendo igual.
 */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const usePlayerDetail = (htPlayerId: number) =>
  useConsulta({
    queryKey: ["player", TEAM_ID, htPlayerId],
    queryFn: () => api.playerDetail(TEAM_ID, htPlayerId),
  });

export const usePositionModel = () =>
  useConsulta({ queryKey: ["position-model"], queryFn: api.positionModel });

export const usePlayerTrainingLevels = (
  htPlayerId: number | null,
  trainingType?: number | null,
) =>
  useConsulta({
    queryKey: [
      "player-training-levels",
      TEAM_ID,
      htPlayerId,
      trainingType ?? "default",
    ],
    queryFn: () =>
      api.playerTrainingLevels(TEAM_ID, htPlayerId as number, trainingType),
    enabled: htPlayerId != null,
  });
