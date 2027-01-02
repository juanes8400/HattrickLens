/** Las cuentas de «Preparar partido» (2027-01-02): tus alineaciones contra lo
 *  que saca el rival, zona por zona. Puro, para poder probarlo sin dibujarlo.
 *
 *  Los lados van CRUZADOS: tu izquierda se enfrenta a su derecha. */
import type {
  AlineacionComparada,
  ResumenDePreparar,
  RotacionDeAlineaciones,
  Zona,
  Zonas,
} from "../services/api";

/** Tus zonas en el orden en que se miran: primero el mediocampo. */
export const ZONAS: Zona[] = [
  "midfield",
  "leftAtt",
  "centralAtt",
  "rightAtt",
  "leftDef",
  "centralDef",
  "rightDef",
];

/** Lo que el rival pone enfrente de cada zona tuya. */
const ENFRENTE: Record<Zona, Zona> = {
  midfield: "midfield",
  leftAtt: "rightDef",
  centralAtt: "centralDef",
  rightAtt: "leftDef",
  leftDef: "rightAtt",
  centralDef: "centralAtt",
  rightDef: "leftAtt",
};

export const deEnfrente = (rival: Zonas, zona: Zona) => rival[ENFRENTE[zona]];

export const gana = (mias: Zonas, rival: Zonas, zona: Zona) =>
  mias[zona] > deEnfrente(rival, zona);

/** En cuántos de sus partidos le habrías ganado esa zona. */
export const vecesQueGanas = (
  mias: Zonas,
  partidos: { zones: Zonas }[],
  zona: Zona,
) => partidos.filter((p) => gana(mias, p.zones, zona)).length;

/** De las seis que no son el mediocampo, la que está más pareja. */
export const laMasJusta = (mias: Zonas, rival: Zonas): Zona =>
  ZONAS.slice(1).reduce((justa, z) =>
    Math.abs(mias[z] - deEnfrente(rival, z)) <
    Math.abs(mias[justa] - deEnfrente(rival, justa))
      ? z
      : justa,
  );

/** Hattrick sólo da contraataques a quien va perdiendo el mediocampo, y sólo
 *  sirven si la defensa aguanta lo que le llega. */
export function contraataque(mias: Zonas, rival: Zonas) {
  const pierdesElMedio = mias.midfield < rival.midfield;
  const defensas = (["leftDef", "centralDef", "rightDef"] as const).filter(
    (z) => gana(mias, rival, z),
  ).length;
  return {
    pierdesElMedio,
    defensas,
    veredicto: !pierdesElMedio ? "no" : defensas === 3 ? "si" : "arriesgado",
  } as const;
}

export type Carril = "left" | "central" | "right";
const CARRILES: Carril[] = ["left", "central", "right"];

/** Por dónde ataca más, o por dónde defiende menos, en cada partido. Con dos
 *  carriles iguales cuentan los dos: elegir uno sería inventar. */
export function variedad<P extends { zones: Zonas }>(
  partidos: P[],
  mitad: "ataque" | "defensa",
) {
  const sufijo = mitad === "ataque" ? "Att" : "Def";
  const filas = partidos.map((partido) => {
    const valores: Record<Carril, number> = {
      left: partido.zones[`left${sufijo}`],
      central: partido.zones[`central${sufijo}`],
      right: partido.zones[`right${sufijo}`],
    };
    const marca = (mitad === "ataque" ? Math.max : Math.min)(
      ...Object.values(valores),
    );
    return {
      partido,
      valores,
      destaca: CARRILES.filter((c) => valores[c] === marca),
    };
  });
  const veces = Object.fromEntries(
    CARRILES.map((c) => [c, filas.filter((f) => f.destaca.includes(c)).length]),
  ) as Record<Carril, number>;
  return {
    filas,
    veces,
    /** El mismo carril en todos los partidos, si lo hay. */
    siempre:
      partidos.length > 1
        ? (CARRILES.find((c) => veces[c] === partidos.length) ?? null)
        : null,
  };
}

const probabilidad = (a: AlineacionComparada, contra: ResumenDePreparar) =>
  a.chance[contra] ?? -1;

/** Las formaciones, de la que más gana a la que menos contra ese rival. */
export const porProbabilidad = (
  r: RotacionDeAlineaciones,
  contra: ResumenDePreparar,
) =>
  [...r.formations].sort(
    (a, b) => probabilidad(b, contra) - probabilidad(a, contra),
  );

/** Cuántas formaciones caben en la tabla en un teléfono, con la tuya y la del
 *  rival a los lados. */
export const FORMACIONES_A_LA_VEZ = 3;

/** Pone o quita una formación de la tabla; si no cabe, sale la más antigua. */
export const alternar = (puestas: string[], formacion: string) =>
  puestas.includes(formacion)
    ? puestas.filter((f) => f !== formacion)
    : [...puestas, formacion].slice(-FORMACIONES_A_LA_VEZ);
