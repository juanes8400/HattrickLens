/** Lo que decide el partido, sacado de los duelos por zona y de los últimos
 *  partidos del rival (2027-01-02). Puro, para poder probarlo sin dibujarlo.
 *
 *  Los lados van CRUZADOS: tu izquierda se enfrenta a su derecha. Los duelos
 *  ya vienen cruzados del servidor y nombrados por TU lado; lo que cuenta la
 *  rotación del rival («derecha» fue su defensa más floja) viene por el SUYO. */
import type { PitchZoneDuel, RivalScouting } from "../services/api";

export type Lado = "left" | "central" | "right";

/** Cómo llama el servidor a lo que el rival pone enfrente de cada lado tuyo. */
const ENFRENTE: Record<Lado, string> = {
  left: "derecha",
  central: "centro",
  right: "izquierda",
};

/** Un consejo sobre un lado. `veces` sólo viene si es un motivo de verdad: si
 *  ese sitio del rival es justo el que destaca con los datos elegidos. */
export type Consejo = {
  lado: Lado;
  duelo: PitchZoneDuel;
  veces: { n: number; de: number } | null;
};

export type Decisiones = {
  ataca: Consejo;
  cuida: Consejo;
  medio: PitchZoneDuel;
  /** Hattrick sólo da contraataques a quien va perdiendo el mediocampo. */
  contraataque: boolean;
};

const extremo = (
  duelos: PitchZoneDuel[],
  valor: (d: PitchZoneDuel) => number,
): PitchZoneDuel | undefined =>
  duelos.reduce<PitchZoneDuel | undefined>(
    (mejor, d) => (mejor && valor(mejor) >= valor(d) ? mejor : d),
    undefined,
  );

function consejo(
  duelo: PitchZoneDuel,
  destaca: PitchZoneDuel | undefined,
  ladosPorPartido: string[],
): Consejo {
  const lado = duelo.zone as Lado;
  const n = ladosPorPartido.filter((l) => l === ENFRENTE[lado]).length;
  return {
    lado,
    duelo,
    veces:
      destaca === duelo && n > 0 ? { n, de: ladosPorPartido.length } : null,
  };
}

/** `null` si falta algún duelo: sin los siete no hay con qué decidir. */
export function decisiones(
  d: Pick<RivalScouting, "pitchZoneDuels" | "sideRotation" | "defenseRotation">,
): Decisiones | null {
  const duelos = d.pitchZoneDuels ?? [];
  const miAtaque = duelos.filter((x) => x.half === "rival");
  const miDefensa = duelos.filter((x) => x.half === "own");
  const medio = duelos.find((x) => x.half === "midfield");
  const mejor = extremo(miAtaque, (x) => x.ownPct);
  const peor = extremo(miDefensa, (x) => -x.ownPct);
  if (!mejor || !peor || !medio) return null;
  return {
    ataca: consejo(
      mejor,
      extremo(miAtaque, (x) => -x.rivalValue),
      (d.defenseRotation?.defenseByMatch ?? []).map((m) => m.worst),
    ),
    cuida: consejo(
      peor,
      extremo(miDefensa, (x) => x.rivalValue),
      (d.sideRotation?.attackByMatch ?? []).map((m) => m.best),
    ),
    medio,
    contraataque: medio.ownValue < medio.rivalValue,
  };
}

/** Verde si vas claramente por delante, rojo si claramente por detrás. */
export function tono(ownPct: number): "bien" | "mal" | "parejo" {
  if (ownPct >= 0.53) return "bien";
  return ownPct <= 0.47 ? "mal" : "parejo";
}
