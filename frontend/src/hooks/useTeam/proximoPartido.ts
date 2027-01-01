/** Hooks de Preparar partido. La fachada `index.ts` lo reexporta. */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const useProximoPartido = () =>
  useConsulta({
    queryKey: ["next-match", TEAM_ID],
    queryFn: () => api.nextMatch(TEAM_ID),
  });
