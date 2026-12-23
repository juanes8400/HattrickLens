/** Bajas (2026-12-21; tarjetas desde el 2026-12-22): quién de la plantilla
 *  está lesionado, magullado o sancionado ahora. */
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

/** Sancionado en la última lectura: no juega el próximo partido. */
export interface Sancion {
  htPlayerId: number;
  name: string;
  since: string;
}

/** Con dos amarillas: una más y se pierde el siguiente partido. */
export interface Amonestado {
  htPlayerId: number;
  name: string;
  cards: number;
}

export interface Lesiones {
  readings: number;
  lastReadingAt: string | null;
  injuries: BajaActual[];
  suspended: Sancion[];
  oneYellowAway: Amonestado[];
  /** Falso hasta la primera sincronización que trae tarjetas. */
  cardsRead: boolean;
}

export const apiLesiones = {
  injuries: (teamId: number) => request<Lesiones>(`/teams/${teamId}/injuries`),
};
