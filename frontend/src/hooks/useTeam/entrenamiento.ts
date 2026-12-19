/** Hooks de entrenamiento.
 *
 *  Sale de partir `hooks/useTeam.ts`, 601 lineas que abrian 26 de las 31
 *  pantallas. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../hooks/useTeam"` sigue valiendo igual.
 */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const useTrainingForecast = () =>
  useConsulta({
    queryKey: ["training", TEAM_ID],
    queryFn: () => api.trainingForecast(TEAM_ID),
  });

/** El parte del último entrenamiento. Se pide sólo con su pestaña abierta:
 *  es una pregunta puntual, no parte de la pantalla. */
export const useUltimoEntrenamiento = (enabled = true) =>
  useConsulta({
    queryKey: ["ultimo-entrenamiento", TEAM_ID],
    queryFn: () => api.ultimoEntrenamiento(TEAM_ID),
    enabled,
    // Una sincronización desde otra pestaña cambia la respuesta.
    refetchOnMount: "always",
  });

export const usePostMatchTraining = () =>
  useConsulta({
    queryKey: ["post-match-training", TEAM_ID],
    queryFn: () => api.postMatchTraining(TEAM_ID),
    // El porcentaje/tipo de entrenamiento puede haber cambiado mediante un
    // sync hecho en otra pestaña. Al volver a Entrenamiento no debe sobrevivir
    // la configuración anterior durante el staleTime global.
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });

/** El A posteriori (8.3.0). Sólo con su pestaña abierta; como el de antes,
 *  se vuelve a pedir al volver: un sync en otra pestaña lo cambia. */
export const useAprovechamiento = (enabled = true) =>
  useConsulta({
    queryKey: ["aprovechamiento", TEAM_ID],
    queryFn: () => api.aprovechamiento(TEAM_ID),
    enabled,
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });

export const useTrainingFormula = () =>
  useConsulta({
    queryKey: ["training-formula", TEAM_ID],
    queryFn: () => api.trainingFormula(TEAM_ID),
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });

export const useTrainingSquad = (
  trainingType?: number | null,
  includeThisWeek = true,
) =>
  useConsulta({
    queryKey: [
      "training-squad",
      TEAM_ID,
      trainingType ?? "default",
      includeThisWeek,
    ],
    queryFn: () => api.trainingSquad(TEAM_ID, trainingType, includeThisWeek),
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });

export const useTrainingDevelopment = (enabled = true) =>
  useConsulta({
    queryKey: ["training-development", TEAM_ID],
    queryFn: () => api.trainingDevelopment(TEAM_ID),
    enabled,
    // La tabla Ocerin depende de la configuración de training.xml. Una
    // pestaña ya abierta debe volver a calcularla después de que otro tab
    // sincronice un nuevo % de condición.
    staleTime: 0,
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });
