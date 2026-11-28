/** El mapa base, compartido por los mapas de Transferencias y de Jugadores
 *  (2026-11-28): se baja una sola vez, cuando alguien abre el primero, y se
 *  proyecta en las dos láminas, el mundo y Europa ampliada. */
import { useEffect, useMemo, useState } from "react";
import {
  bordeDeLaCaja,
  conicaDeEuropa,
  decodificar,
  limites,
  naturalEarth,
  trazado,
  type MundoCrudo,
  type Proyeccion,
  type ZonaDibujable,
} from "./zonasDelMapa";

let promesaDelMundo: Promise<ZonaDibujable[]> | null = null;
let puntos: Record<string, [number, number]> = {};

/** Los países que a esta escala no se dibujan, con su punto. */
export function puntosDelMundo(): Record<string, [number, number]> {
  return puntos;
}

function cargarMundo(): Promise<ZonaDibujable[]> {
  promesaDelMundo ??= import("./mundo.json").then((m) => {
    const crudo = (m.default ?? m) as unknown as MundoCrudo;
    puntos = crudo.p;
    return decodificar(crudo);
  });
  return promesaDelMundo;
}

export interface Dibujo {
  zonas: { zona: string; d: string }[];
  caja: { x: number; y: number; ancho: number; alto: number };
  p: Proyeccion;
}

function dibujar(
  mundo: ZonaDibujable[],
  p: Proyeccion,
  europa: boolean,
): Dibujo {
  const enEuropa = (z: ZonaDibujable) =>
    z.anillos.some((a) =>
      a.some(([lon, lat]) => lon > -40 && lon < 70 && lat > 25 && lat < 85),
    );
  const zonas = (europa ? mundo.filter(enEuropa) : mundo).map((z) => ({
    zona: z.zona,
    d: trazado(z.anillos, p),
  }));
  const caja = europa
    ? limites(bordeDeLaCaja(), p)
    : limites(
        mundo.flatMap((z) => z.anillos.flat()),
        p,
      );
  const margen = europa ? 0 : 4;
  return {
    zonas,
    caja: {
      x: caja.x - margen,
      y: caja.y - margen,
      ancho: caja.ancho + 2 * margen,
      alto: caja.alto + 2 * margen,
    },
    p,
  };
}

/** Las dos láminas ya proyectadas; `null` mientras se baja el mapa. */
export function useLaminas(): { mundo: Dibujo; europa: Dibujo } | null {
  const [mundo, setMundo] = useState<ZonaDibujable[] | null>(null);
  useEffect(() => {
    let vivo = true;
    void cargarMundo().then((z) => vivo && setMundo(z));
    return () => {
      vivo = false;
    };
  }, []);
  return useMemo(
    () =>
      mundo
        ? {
            mundo: dibujar(mundo, naturalEarth, false),
            europa: dibujar(mundo, conicaDeEuropa, true),
          }
        : null,
    [mundo],
  );
}
