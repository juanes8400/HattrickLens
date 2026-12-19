import { useCallback, useSyncExternalStore, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import {
  notifyManager,
  useQueryClient,
  type QueryClient,
} from "@tanstack/react-query";
import clsx from "clsx";

/** ¿Hay algo en pantalla que ya no corresponde a lo que se acaba de pedir?
 *
 *  Al mover un mando --la formación, un deslizador, el método de zonas-- la
 *  respuesta anterior se queda puesta mientras llega la nueva, para que los
 *  mandos no desaparezcan ni la página salte. React Query la marca como
 *  `isPlaceholderData`, y eso es justo lo que aquí se busca. */
export function hayDatosDeAntes(cliente: QueryClient): boolean {
  return cliente
    .getQueryCache()
    .getAll()
    .some((consulta) =>
      consulta.observers.some((o) => {
        const r = o.getCurrentResult();
        return r.isPlaceholderData && r.isFetching;
      }),
    );
}

/** «Esperando…» encima de la pantalla mientras lo que hay debajo es de antes
 *  (2026-12-19, pedido del usuario: «no mostrar lo viejo»).
 *
 *  Envuelve el contenido UNA vez, en el marco, así que ninguna pantalla puede
 *  quedarse sin él por olvido. Lo de debajo se desenfoca en vez de quitarse: los
 *  números viejos no se pueden leer, pero el deslizador que tienes agarrado
 *  sigue ahí y la página no pierde su sitio. El cambio tarda 150 ms en
 *  empezar: una respuesta inmediata no debe dar un parpadeo. */
export function VeloDeEspera({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const cliente = useQueryClient();
  const esperando = useSyncExternalStore(
    useCallback(
      (avisar) =>
        cliente.getQueryCache().subscribe(notifyManager.batchCalls(avisar)),
      [cliente],
    ),
    () => hayDatosDeAntes(cliente),
    () => false,
  );
  return (
    <div className="relative" aria-busy={esperando}>
      <div className={clsx(esperando && "velo-de-espera")}>{children}</div>
      {esperando && (
        <div className="pointer-events-none absolute inset-0 z-10">
          <p
            role="status"
            className="velo-de-espera-aviso sticky top-[40vh] mx-auto w-fit rounded-lg border border-[var(--border)] bg-[var(--surface)] px-5 py-3 text-sm font-medium shadow-xl"
          >
            {t("comun.esperando", "Esperando datos…")}
          </p>
        </div>
      )}
    </div>
  );
}
