/** El filtro por clases de jugador: el mismo en Jugadores y en Transferencias
 *  → Plantilla actual. Va aparte del componente para que la recarga en
 *  caliente siga funcionando y para poder probarlo sin DOM.
 *
 *  FICHAS Y NO DESPLEGABLES (8.10.0, 2026-11-28, pedido del usuario). Antes se
 *  elegía una clasificación y UN grupo; ahora se marcan los grupos que se
 *  quieran: dentro de una clasificación se suman («Titular o Suplencia») y
 *  entre clasificaciones se cruzan («Titular» y además «Gangas»), igual que
 *  el filtrado cruzado de las gráficas de Transferencias. */
import type { ClasesDeJugador } from "../../services/api";
import { clasificaciones, type Clasificacion } from "./clasificaciones";
import type { Grupo } from "./colores";

/** Qué se mira: por cada clasificación, los grupos marcados. Vacío = todo. */
export type ValorDelFiltro = Record<string, string[]>;

export const SIN_FILTRO: ValorDelFiltro = {};

/** Lo que haya guardado el navegador, en la forma de hoy. Hasta la 8.9 se
 *  guardaba `{ clasificacion, grupo }`: se convierte para que nadie pierda el
 *  filtro que tenía puesto al actualizar. */
export function normalizarFiltro(valor: unknown): ValorDelFiltro {
  if (!valor || typeof valor !== "object" || Array.isArray(valor))
    return SIN_FILTRO;
  const v = valor as Record<string, unknown>;
  if (typeof v.clasificacion === "string" && typeof v.grupo === "string") {
    return v.clasificacion && v.grupo ? { [v.clasificacion]: [v.grupo] } : {};
  }
  const limpio: ValorDelFiltro = {};
  for (const [clave, grupos] of Object.entries(v)) {
    if (!Array.isArray(grupos)) continue;
    const validos = grupos.filter((g): g is string => typeof g === "string");
    if (validos.length > 0) limpio[clave] = validos;
  }
  return limpio;
}

/** Las clasificaciones que se pueden elegir: las que tienen algún grupo con
 *  jugadores (2026-11-18: los grupos vacíos no salen en los selectores). */
export function clasificacionesElegibles(
  datos: ClasesDeJugador,
): Clasificacion[] {
  return clasificaciones(datos).filter((c) =>
    c.grupos.some((g) => g.jugadores.length > 0),
  );
}

/** Lo que de verdad filtra: cada clasificación marcada con los grupos suyos
 *  que todavía existen. Un grupo guardado que ya no existe --uno propio
 *  borrado, una etapa que hoy no tiene a nadie-- se ignora: vaciar la tabla
 *  por una elección vieja parecería un fallo. */
export function activosDelFiltro(
  datos: ClasesDeJugador,
  valor: ValorDelFiltro,
): { clasificacion: Clasificacion; grupos: Grupo[] }[] {
  const v = normalizarFiltro(valor);
  return clasificacionesElegibles(datos)
    .map((clasificacion) => ({
      clasificacion,
      grupos: clasificacion.grupos.filter(
        (g) =>
          g.jugadores.length > 0 &&
          (v[clasificacion.clave] ?? []).includes(g.clave),
      ),
    }))
    .filter((a) => a.grupos.length > 0);
}

/** Los jugadores que deja pasar el filtro, o `null` si no filtra nada. */
export function idsDelFiltro(
  datos: ClasesDeJugador,
  valor: ValorDelFiltro,
): Set<number> | null {
  const activos = activosDelFiltro(datos, valor);
  if (activos.length === 0) return null;
  // Cada clasificación aporta la SUMA de sus grupos; entre ellas, el cruce.
  const porClasificacion = activos.map(
    ({ grupos }) =>
      new Set(grupos.flatMap((g) => g.jugadores.map((j) => j.htPlayerId))),
  );
  const [primera, ...resto] = porClasificacion;
  return new Set(
    [...(primera ?? [])].filter((id) => resto.every((s) => s.has(id))),
  );
}

/** Marca el grupo si no lo estaba y lo desmarca si lo estaba. */
export function alternarGrupo(
  valor: ValorDelFiltro,
  clasificacion: string,
  grupo: string,
): ValorDelFiltro {
  const v = normalizarFiltro(valor);
  const antes = v[clasificacion] ?? [];
  const despues = antes.includes(grupo)
    ? antes.filter((g) => g !== grupo)
    : [...antes, grupo];
  const resto = { ...v };
  delete resto[clasificacion];
  return despues.length > 0 ? { ...resto, [clasificacion]: despues } : resto;
}

/** Quita todos los grupos de una clasificación (la ✕ de su etiqueta). */
export function quitarClasificacion(
  valor: ValorDelFiltro,
  clasificacion: string,
): ValorDelFiltro {
  const resto = { ...normalizarFiltro(valor) };
  delete resto[clasificacion];
  return resto;
}
