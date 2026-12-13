/** El ancho real del contenedor, en píxeles (8.31.1). Las gráficas SVG se
 *  dibujan a ese ancho en vez de encoger un lienzo fijo: así la letra mide
 *  lo mismo en un móvil que en el escritorio.
 *
 *  `lienzo` es una ref de callback: sirve aunque el contenedor aparezca
 *  después del primer render (una gráfica que antes no tenía datos). */
import { useCallback, useEffect, useState } from "react";

export function useAncho(inicial = 1000) {
  const [el, setEl] = useState<Element | null>(null);
  const [ancho, setAncho] = useState(inicial);
  const lienzo = useCallback((nodo: Element | null) => setEl(nodo), []);
  useEffect(() => {
    if (!el) return;
    // getBoundingClientRect y no clientWidth: también vale para un <svg>.
    const medir = () => {
      const w = Math.round(el.getBoundingClientRect().width);
      if (w > 0) setAncho(w);
    };
    medir();
    // Sin ResizeObserver (jsdom en las pruebas), basta con la primera medida.
    if (typeof ResizeObserver === "undefined") return;
    const vigia = new ResizeObserver(medir);
    vigia.observe(el);
    return () => vigia.disconnect();
  }, [el]);
  return { lienzo, ancho };
}
