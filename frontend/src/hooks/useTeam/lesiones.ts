/** Hooks de lesiones. La fachada `index.ts` lo reexporta. */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const useLesiones = () =>
  useConsulta({
    queryKey: ["injuries", TEAM_ID],
    queryFn: () => api.injuries(TEAM_ID),
  });
