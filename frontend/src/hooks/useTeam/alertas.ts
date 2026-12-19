/** Hooks de alertas.
 *
 *  Sale de partir `hooks/useTeam.ts`, 601 lineas que abrian 26 de las 31
 *  pantallas. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../hooks/useTeam"` sigue valiendo igual.
 */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID, useInsightArchiveMutation } from "./nucleo";

export const useInsights = () =>
  useConsulta({
    queryKey: ["insights", TEAM_ID],
    queryFn: () => api.insights(TEAM_ID),
  });

export const useArchivedInsights = () =>
  useConsulta({
    queryKey: ["insights-archived", TEAM_ID],
    queryFn: () => api.archivedInsights(TEAM_ID),
  });

export const useArchiveInsight = () =>
  useInsightArchiveMutation(api.archiveInsight);
export const useRestoreInsight = () =>
  useInsightArchiveMutation(api.restoreInsight);
