import { useState } from "react";
import {
  hashKey,
  // eslint-disable-next-line no-restricted-imports -- el único sitio que la envuelve
  useQuery,
  type DefaultError,
  type QueryKey,
  type UseQueryOptions,
  type UseQueryResult,
} from "@tanstack/react-query";

/** LO VIEJO NO SE ENSEÑA (2026-12-19, pedido del usuario: «en todas las
 *  pantallas, no mostrar lo viejo, mostrar pantallas de "Esperando…"»).
 *
 *  React Query hace lo contrario por defecto: si al abrir una pantalla hay algo
 *  guardado de la visita anterior, lo pinta y lo cambia cuando llega lo nuevo.
 *  Después de sincronizar eso son unos segundos leyendo los números de ayer sin
 *  que nada lo avise.
 *
 *  Así que, mientras se pide lo nuevo, lo guardado se trata como si no
 *  estuviera: `isLoading`, y cada pantalla enseña su espera de siempre. Lo que
 *  aún está fresco no se pide otra vez y sale al instante.
 */
export function esperaPorLoNuevo(r: {
  data: unknown;
  isFetching: boolean;
  isFetchedAfterMount: boolean;
  isPlaceholderData: boolean;
}): boolean {
  return (
    r.data !== undefined &&
    r.isFetching &&
    !r.isFetchedAfterMount &&
    // Esto es otra cosa --un mando que se movió-- y lo tapa `VeloDeEspera`.
    !r.isPlaceholderData
  );
}

/** `useQuery`, sin enseñar lo viejo. Es la que usan todas las pantallas. */
export function useConsulta<
  TQueryFnData = unknown,
  TError = DefaultError,
  TData = TQueryFnData,
  TQueryKey extends QueryKey = QueryKey,
>(
  opciones: UseQueryOptions<TQueryFnData, TError, TData, TQueryKey>,
): UseQueryResult<TData, TError> {
  const r = useQuery(opciones);
  const clave = hashKey(opciones.queryKey);
  // Lo que ESTA pantalla ya enseñó como bueno no se retira porque se refresque
  // por detrás: el guardián de la aplicación mira el Dashboard, y ponerlo a
  // esperar a mitad de visita desmontaría la pantalla que estás usando.
  const [vista, setVista] = useState<string | null>(null);
  const espera = vista !== clave && esperaPorLoNuevo(r);
  if (
    !espera &&
    vista !== clave &&
    r.data !== undefined &&
    !r.isPlaceholderData
  )
    setVista(clave);
  if (!espera) return r;
  return {
    ...r,
    data: undefined,
    status: "pending",
    isPending: true,
    isLoading: true,
    isInitialLoading: true,
    isSuccess: false,
    isError: false,
    isRefetching: false,
    error: null,
  } as unknown as UseQueryResult<TData, TError>;
}
