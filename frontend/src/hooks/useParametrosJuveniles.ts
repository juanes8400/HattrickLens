import { useMutation, useQueryClient } from "@tanstack/react-query";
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

const CLAVE = ["parametros-juveniles", TEAM_ID];
/** Cuánto hay que dejar quieto un mando para que se guarde. */
const ESPERA_MS = 500;
/** Lo que se movió y el servidor todavía no ha confirmado. Va en el módulo y
 *  no en el componente: cambiar de pestaña no debe perderlo. */
let pendiente: ParametrosJuveniles | null = null;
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

async function leer(): Promise<ParametrosJuveniles> {
  // Una lectura que se cruza con un cambio sin confirmar traería lo de antes.
  if (pendiente) return pendiente;
  const r = await api.academyParams();
  if (pendiente) return pendiente;
  if (r.params) return r.params;
  const deAntes = heredados(r.slotCounts, r.suggestedTrainableWeight);
  if (!deAntes) return ORIGINALES;
  try {
    await api.saveAcademyParams(deAntes);
    olvidarLosDelNavegador();
  } catch {
    // Siguen en el navegador: se vuelve a intentar en la próxima visita.
  }
  return deAntes;
}

export function useParametrosJuveniles() {
  const cliente = useQueryClient();
  const consulta = useConsulta({ queryKey: CLAVE, queryFn: leer });
  const guardado = useMutation({
    mutationFn: api.saveAcademyParams,
    onSuccess: (_r, enviado) => {
      if (pendiente === enviado) pendiente = null;
      olvidarLosDelNavegador();
    },
  });

  /** El mando se mueve al instante; a la cuenta va cuando se queda quieto. */
  const cambiar = (parte: Partial<ParametrosJuveniles>) => {
    const ahora =
      cliente.getQueryData<ParametrosJuveniles>(CLAVE) ?? ORIGINALES;
    const nuevo = { ...ahora, ...parte };
    pendiente = nuevo;
    void cliente.cancelQueries({ queryKey: CLAVE });
    cliente.setQueryData(CLAVE, nuevo);
    clearTimeout(reloj);
    reloj = setTimeout(() => guardado.mutate(nuevo), ESPERA_MS);
  };

  return { consulta, cambiar, noSeGuardo: guardado.isError };
}
