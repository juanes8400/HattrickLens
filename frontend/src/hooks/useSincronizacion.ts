import { useEffect, useSyncExternalStore } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../services/api";
import { creaSincronizacion } from "../services/sincronizacionEnCurso";
import { TEAM_ID } from "./useTeam";

const sincronizacion = creaSincronizacion({
  iniciar: () => api.startSync(TEAM_ID),
  progreso: (desde) => api.syncProgress(TEAM_ID, desde),
});

/** Cómo va la sincronización, desde cualquier pantalla. */
export function useSincronizacion() {
  const estado = useSyncExternalStore(
    sincronizacion.subscribe,
    sincronizacion.getSnapshot,
    sincronizacion.getSnapshot,
  );
  return {
    ...estado,
    corriendo: estado.fase === "corriendo",
    empezar: sincronizacion.empezar,
  };
}

/** Lo que hay que vigilar mientras la app está abierta, esté en la pantalla
 *  que esté: retomar la que siguiera en marcha, refrescar los datos al acabar
 *  y ponerse al día al volver a la ventana. Lo monta quien envuelve las
 *  pantallas, no cada una. */
export function useVigilarSincronizacion() {
  const qc = useQueryClient();
  useEffect(() => {
    void sincronizacion.retomar();
    const alVolver = () => {
      if (document.visibilityState === "visible") sincronizacion.asomarse();
    };
    document.addEventListener("visibilitychange", alVolver);
    const soltar = sincronizacion.alTerminar(() => {
      void qc.invalidateQueries();
    });
    return () => {
      document.removeEventListener("visibilitychange", alVolver);
      soltar();
    };
  }, [qc]);
}
