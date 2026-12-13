/** El ancho real del contenedor, en píxeles (8.31.1). Las gráficas de
 *  Clasificación se dibujan a ese ancho en vez de encoger un lienzo fijo de
 *  1000: así la letra mide lo mismo en un móvil que en el escritorio. */
import { useEffect, useRef, useState } from "react";

export function useAncho(inicial = 1000) {
  const lienzo = useRef<HTMLDivElement>(null);
  const [ancho, setAncho] = useState(inicial);
  useEffect(() => {
    const el = lienzo.current;
    if (!el) return;
    const medir = () => {
      if (el.clientWidth > 0) setAncho(el.clientWidth);
    };
    medir();
    const vigia = new ResizeObserver(medir);
    vigia.observe(el);
    return () => vigia.disconnect();
  }, []);
  return { lienzo, ancho };
}
