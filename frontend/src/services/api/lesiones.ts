/** Lesiones (2026-12-21): quién de la plantilla está de baja ahora. */
import { request } from "./nucleo";

/** Un jugador de la plantilla que sigue de baja en la última lectura. */
export interface BajaActual {
  htPlayerId: number;
  name: string;
  /** Las semanas que prevé Hattrick; 0 es magullado y puede jugar. */
  weeks: number;
  /** La primera lectura en que se le vio de baja. */
  since: string;
  /** Falso si ya estaba de baja la primera vez que se le leyó. */
  startKnown: boolean;
}

export interface Lesiones {
  readings: number;
  lastReadingAt: string | null;
  injuries: BajaActual[];
}

export const apiLesiones = {
  injuries: (teamId: number) => request<Lesiones>(`/teams/${teamId}/injuries`),
};
