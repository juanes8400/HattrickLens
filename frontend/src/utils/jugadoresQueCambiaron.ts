import type { SyncChange } from "../services/api";
import { tx } from "../i18n/tx";

/** De quién es un cambio. El nombre viene en `detail.subject`; en las filas
 *  viejas y en el resultado de la sincronización, que llegan sin `detail`, hay
 *  que sacarlo de la frase: «Ana Pérez: TSI 1.000 -> 1.200». */
export function jugadorDelCambio(cambio: SyncChange): string {
  return cambio.detail?.subject ?? cambio.summary.split(":")[0]!.trim();
}

/** Cuántos JUGADORES cambiaron, no cuántos cambios hubo (2027-01-01, pedido
 *  del usuario: «no deben contar como “59 cambios” sino “x jugadores
 *  cambiaron”»). A uno solo le cambian a la vez el TSI, la forma y el sueldo,
 *  y contar cada cifra hacía parecer que se había movido media liga. */
export function jugadoresQueCambiaron(cambios: readonly SyncChange[]): number {
  const ids = new Set<number>();
  const conId = new Set<string>();
  const nombres = new Set<string>();
  for (const cambio of cambios) {
    if (cambio.category !== "jugadores") continue;
    const nombre = jugadorDelCambio(cambio);
    nombres.add(nombre);
    const id = cambio.detail?.htPlayerId;
    if (id != null) {
      ids.add(id);
      conId.add(nombre);
    }
  }
  // Dos tocayos son dos. Y el que trae id en unas filas y en otras no, uno:
  // por nombre sólo se cuenta al que no lo trae en ninguna.
  return ids.size + [...nombres].filter((n) => !conId.has(n)).length;
}

/** «1 jugador cambió», «12 jugadores cambiaron». */
export function fraseDeJugadores(cuantos: number): string {
  return cuantos === 1
    ? tx("1 jugador cambió")
    : tx("{{v0}} jugadores cambiaron", { v0: cuantos });
}
