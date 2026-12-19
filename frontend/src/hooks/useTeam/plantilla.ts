/** Hooks de plantilla.
 *
 *  Sale de partir `hooks/useTeam.ts`, 601 lineas que abrian 26 de las 31
 *  pantallas. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../hooks/useTeam"` sigue valiendo igual.
 */
import { useConsulta } from "../useConsulta";
import { api } from "../../services/api";
import type { VentanaDeComparacion } from "../../services/api";
import { TEAM_ID } from "./nucleo";

export const useSquad = (
  position?: string,
  comparisonWindow?: VentanaDeComparacion,
  // `enabled` para quien sólo necesita la plantilla en una de sus pestañas
  // (2026-10-03). Transferencias la usa únicamente en «Plantilla actual», y
  // pedirla al abrir la pantalla era media petición de más en la pantalla
  // que ya era la más cara de la aplicación.
  opciones?: { enabled?: boolean },
) =>
  useConsulta({
    queryKey: ["squad", TEAM_ID, position, comparisonWindow ?? "change"],
    queryFn: () => api.squad(TEAM_ID, position, comparisonWindow),
    enabled: opciones?.enabled ?? true,
  });

/** Lo que ha costado la gente parecida a un jugador. No pide nada a Hattrick,
 *  así que se puede abrir y cerrar sin coste. */
/** «Precio de venta vs costo» del Comparador; sólo cuando se mira esa vista. */
export const useVentaVsCosto = (htPlayerId: number) =>
  useConsulta({
    queryKey: ["venta-vs-costo", TEAM_ID, htPlayerId],
    queryFn: () => api.ventaVsCosto(TEAM_ID, htPlayerId),
  });

export const usePrecioComparable = (
  htPlayerId: number | null,
  opciones?: { enabled?: boolean },
) =>
  useConsulta({
    queryKey: ["precio-comparable", TEAM_ID, htPlayerId],
    queryFn: () => api.precioComparable(TEAM_ID, htPlayerId as number),
    enabled: (opciones?.enabled ?? true) && htPlayerId != null,
  });

/** El precio comparable de toda la plantilla, para la tabla de Transferencias.
 *
 *  `enabled` porque sólo lo mira «Mi plantilla», una de las cuatro pestañas de
 *  la pantalla más cara de la aplicación: pedirlo al abrirla sería una petición
 *  de más, igual que pasaba con la plantilla. */
export const usePreciosComparables = (opciones?: { enabled?: boolean }) =>
  useConsulta({
    queryKey: ["precios-comparables", TEAM_ID],
    queryFn: () => api.preciosComparables(TEAM_ID),
    enabled: opciones?.enabled ?? true,
  });
