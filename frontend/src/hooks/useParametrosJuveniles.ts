import { useQueryClient, type QueryClient } from "@tanstack/react-query";
import { api, type ParametrosJuveniles } from "../services/api";
import { useConsulta } from "./useConsulta";
import { recordado } from "./usePersistido";
import { TEAM_ID } from "./useTeam";

/** LOS PARÁMETROS DE JUVENILES, UNA SOLA VEZ Y EN LA CUENTA (2026-12-19,
 *  pedido del usuario).
 *
 *  Vivían en cada navegador, y además «Formación siguiente partido» no los
 *  miraba: usaba siempre los originales, así que las dos pestañas podían
 *  sugerir cosas distintas. Ahora hay una definición, la guarda el servidor y
 *  la leen las dos.
 */
export const ORIGINALES: ParametrosJuveniles = {
  soonMaxDays: 38,
  weightBase: 3,
  trainableMethod: "edit",
  // `null` es «el original»: las plazas que entrena cada cosa y el peso que
  // sugiere la escalera. Guardar el número dejaría clavado el de hoy.
  trainable: null,
  trainableWeight: null,
};

export const CLAVE = ["parametros-juveniles", TEAM_ID];
/** Cuánto hay que dejar quieto un mando para que se guarde. */
const ESPERA_MS = 500;
export interface EnPantalla {
  valores: ParametrosJuveniles;
  /** El último intento de llevarlos a la cuenta falló. */
  noSeGuardo: boolean;
}

/** Lo que se movió y el servidor todavía no ha confirmado. Va en el módulo y
 *  no en el componente: cambiar de pestaña no debe perderlo. */
let pendiente: EnPantalla | null = null;
let reloj: ReturnType<typeof setTimeout> | undefined;

/** Lo mismo, dicho como lo pregunta el servidor. «A mano» sin haber escrito
 *  nada son las plazas, y ése es otro método. */
export function paraPuntuar(p: ParametrosJuveniles) {
  const sinEscribir = p.trainableMethod === "edit" && p.trainable === null;
  return {
    ...p,
    trainableMethod: sinEscribir ? "slots" : p.trainableMethod,
    trainable: p.trainable ?? {},
  };
}

const EN_EL_NAVEGADOR = {
  soonMaxDays: "juveniles.soonMaxDays",
  weightBase: "juveniles.weightBase",
  trainableMethod: "juveniles.trainableMethod",
  trainable: "juveniles.trainable",
  trainableWeight: "juveniles.bonusWeight",
} as const;

/** Lo que este navegador tenía de antes, o `null` si eran los originales.
 *
 *  La pantalla guardaba las plazas y el peso con sólo abrirse, así que
 *  encontrar algo no quiere decir que se tocara. Subir unos originales
 *  ocuparía el sitio de los que sí se ajustaron en otro navegador. */
export function heredados(
  plazas: Record<string, number>,
  pesoSugerido: number,
): ParametrosJuveniles | null {
  const p: ParametrosJuveniles = { ...ORIGINALES };
  p.soonMaxDays = recordado(EN_EL_NAVEGADOR.soonMaxDays, p.soonMaxDays);
  p.weightBase = recordado(EN_EL_NAVEGADOR.weightBase, p.weightBase);
  p.trainableMethod = recordado(
    EN_EL_NAVEGADOR.trainableMethod,
    p.trainableMethod,
  );
  const escrito = recordado<Record<string, number>>(
    EN_EL_NAVEGADOR.trainable,
    {},
  );
  if (
    Object.keys(escrito).length > 0 &&
    Object.keys(plazas).some((k) => (escrito[k] ?? 0) !== plazas[k])
  )
    p.trainable = escrito;
  const peso = recordado<number | null>(EN_EL_NAVEGADOR.trainableWeight, null);
  if (
    peso !== null &&
    (p.weightBase !== ORIGINALES.weightBase ||
      Math.abs(peso - pesoSugerido) >= 5e-4)
  )
    p.trainableWeight = peso;
  return JSON.stringify(p) === JSON.stringify(ORIGINALES) ? null : p;
}

function olvidarLosDelNavegador() {
  try {
    Object.values(EN_EL_NAVEGADOR).forEach((k) => localStorage.removeItem(k));
  } catch {
    // Sin almacenamiento no hay nada que olvidar.
  }
}

/** Los guardados, en fila: cada uno lleva el objeto entero, y si dos viajaran
 *  a la vez el viejo podría llegar el último y quedarse en la cuenta. */
let cola: Promise<unknown> = Promise.resolve();
async function guardar(valores: ParametrosJuveniles) {
  const turno = cola.then(() => api.saveAcademyParams(valores));
  cola = turno.catch(() => undefined);
  await turno;
  olvidarLosDelNavegador();
}

export async function leer(): Promise<EnPantalla> {
  // Una lectura que se cruza con un cambio sin confirmar traería lo de antes.
  if (pendiente) return pendiente;
  const r = await api.academyParams();
  if (pendiente) return pendiente;
  if (r.params) return { valores: r.params, noSeGuardo: false };
  const deAntes = heredados(r.slotCounts, r.suggestedTrainableWeight);
  if (!deAntes) return { valores: ORIGINALES, noSeGuardo: false };
  try {
    await guardar(deAntes);
    return { valores: deAntes, noSeGuardo: false };
  } catch {
    // Siguen en el navegador y se reintenta en la próxima lectura, pero se
    // dice: los demás dispositivos no los tienen.
    return { valores: deAntes, noSeGuardo: true };
  }
}

/** El mando se mueve al instante; a la cuenta va cuando se queda quieto. */
export function mover(
  cliente: QueryClient,
  parte: Partial<ParametrosJuveniles>,
) {
  const ahora = cliente.getQueryData<EnPantalla>(CLAVE);
  const nuevo: EnPantalla = {
    valores: { ...(ahora?.valores ?? ORIGINALES), ...parte },
    noSeGuardo: ahora?.noSeGuardo ?? false,
  };
  pendiente = nuevo;
  void cliente.cancelQueries({ queryKey: CLAVE });
  cliente.setQueryData(CLAVE, nuevo);
  clearTimeout(reloj);
  reloj = setTimeout(() => {
    const termina = (noSeGuardo: boolean) => {
      // Si entre tanto se movió otra cosa, manda el guardado que viene.
      if (pendiente !== nuevo) return;
      const queda = { ...nuevo, noSeGuardo };
      pendiente = noSeGuardo ? queda : null;
      cliente.setQueryData(CLAVE, queda);
    };
    guardar(nuevo.valores).then(
      () => termina(false),
      () => termina(true),
    );
  }, ESPERA_MS);
}

export function useParametrosJuveniles() {
  const cliente = useQueryClient();
  const consulta = useConsulta({ queryKey: CLAVE, queryFn: leer });
  return {
    consulta,
    cambiar: (parte: Partial<ParametrosJuveniles>) => mover(cliente, parte),
  };
}
