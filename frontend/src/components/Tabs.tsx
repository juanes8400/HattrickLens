import { useCallback, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import clsx from "clsx";

/**
 * Control segmentado tipo píldora (referencia visual del usuario 2026-08-03:
 * "🏠 Inicio" / "</> Code"), patrón general para partir pantallas largas en
 * secciones, en vez de obligar a hacer scroll por todo para llegar a la
 * última parte.
 *
 * Con teclado se comporta como manda el patrón de pestañas, y hasta el
 * 2026-08-31 no lo hacía:
 *
 *   - **Una sola parada de tabulador**, la pestaña activa. Antes todas eran
 *     parada: en Transparencia había que pulsar el tabulador DOCE veces para
 *     pasar de las pestañas al contenido, y eso en cada visita.
 *   - **Las flechas mueven entre pestañas**, con vuelta al principio al
 *     llegar al final. Antes no hacían nada, y era la primera tecla que
 *     alguien prueba en un control segmentado.
 *   - `Inicio` y `Fin` saltan a la primera y a la última.
 */
/** Los dos identificadores que enlazan una pestaña con su panel.
 *
 *  Se derivan del grupo y de la clave para que la pestaña y el panel los
 *  calculen por separado y coincidan, sin tener que pasarse ids a mano. */
const limpio = (v: string) => v.replace(/[^a-zA-Z0-9_-]/g, "-");
export const idDePestana = (grupo: string, clave: string) =>
  `pestana-${limpio(grupo)}-${limpio(clave)}`;
export const idDePanel = (grupo: string, clave: string) =>
  `panel-${limpio(grupo)}-${limpio(clave)}`;

/**
 * El contenido de la pestaña activa, declarado como su panel.
 *
 *  Faltaba en las doce barras de la aplicación: los botones decían
 *  `role="tab"` y `aria-selected`, pero no había un solo `aria-controls` ni
 *  un solo `role="tabpanel"` en todo el código (2026-08-31). Es decir, se
 *  anunciaba una relación --«esta pestaña controla aquel panel»-- que en el
 *  árbol de accesibilidad no existía: no se podía saltar de la pestaña a su
 *  contenido ni oír a qué pestaña pertenecía lo que se estaba leyendo.
 */
export function PanelDePestanas({
  grupo,
  activa,
  children,
  className,
}: {
  grupo: string;
  activa: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      id={idDePanel(grupo, activa)}
      role="tabpanel"
      aria-labelledby={idDePestana(grupo, activa)}
      // Enfocable para poder llegar al contenido con el tabulador desde la
      // pestaña, que es justo lo que el patrón promete.
      tabIndex={0}
      className={className}
    >
      {children}
    </div>
  );
}

export function Tabs<T extends string>({
  tabs,
  active,
  onChange,
  label,
  grupo,
  modo = "secciones",
}: {
  /** `disabled` apaga una opción sin quitarla: la ventana de comparación de
   *  «16 semanas» existe siempre, pero un equipo con tres semanas guardadas
   *  no puede usarla todavía. Quitarla de la barra cambiaría el número de
   *  opciones según el equipo; apagarla dice qué hay y por qué no se puede
   *  (2026-09-20). */
  tabs: {
    key: T;
    label: string;
    icon?: ReactNode;
    disabled?: boolean;
    title?: string;
  }[];
  active: T;
  onChange: (key: T) => void;
  /** Qué distingue a ESTE grupo cuando hay varios en la misma pantalla. */
  label?: string;
  /** Nombre del grupo, para enlazar cada pestaña con su panel. Sólo hace
   *  falta en modo «secciones». */
  grupo?: string;
  /** Qué hace de verdad este control. Los dos se ven igual a propósito --es
   *  la misma píldora-- pero no son lo mismo por debajo, y anunciarlos igual
   *  promete algo que no se cumple.
   *
   *  «secciones»: cada opción enseña un CONTENIDO distinto. Es el patrón de
   *  pestañas de verdad.
   *
   *  «filtro»: todas enseñan lo mismo con otro parámetro --«esta semana / 2
   *  semanas / 4 semanas»--. No hay una sección por opción, así que
   *  anunciarlo como pestañas dice que hay paneles que no existen; se
   *  anuncia como lo que es, un grupo de conmutadores con su estado
   *  (2026-08-31). */
  modo?: "secciones" | "filtro";
}) {
  const zona = useRef<HTMLDivElement>(null);
  const carril = useRef<HTMLDivElement>(null);
  const esFiltro = modo === "filtro";
  // QUÉ QUEDA FUERA, A CADA LADO (2026-11-21, revisión en teléfono pedida por
  // el usuario): Entrenamiento tiene ocho pestañas y Transparencia veinticinco,
  // y las que no cabían quedaban escondidas sin ninguna pista de que
  // existían. Un degradado en el borde dice «hay más por aquí».
  const [hayMas, setHayMas] = useState({ izquierda: false, derecha: false });
  const medir = useCallback(() => {
    const c = carril.current;
    if (!c) return;
    setHayMas({
      izquierda: c.scrollLeft > 1,
      derecha: c.scrollLeft + c.clientWidth < c.scrollWidth - 1,
    });
  }, []);

  // LA ELEGIDA, A LA VISTA: al abrir una pestaña que estaba fuera, el carril
  // se desliza hasta centrarla. Se mueve el carril y no se usa
  // `scrollIntoView`, que también movería la página de arriba abajo.
  useEffect(() => {
    const c = carril.current;
    if (esFiltro || !c) return;
    const elegida = c.querySelector<HTMLElement>('[aria-selected="true"]');
    if (elegida) {
      const destino =
        elegida.offsetLeft - (c.clientWidth - elegida.offsetWidth) / 2;
      c.scrollTo({ left: Math.max(0, destino) });
    }
    medir();
  }, [active, esFiltro, medir]);

  useEffect(() => {
    if (esFiltro) return;
    window.addEventListener("resize", medir);
    return () => window.removeEventListener("resize", medir);
  }, [esFiltro, medir]);

  const mover = (indice: number) => {
    const destino = tabs[indice];
    if (!destino || destino.disabled) return;
    onChange(destino.key);
    // El foco viaja con la selección: si se queda atrás, la siguiente flecha
    // se mueve desde donde estaba el foco y no desde lo que se ve marcado.
    // En una variable y no encadenado: prettier parte la línea justo antes
    // del `[indice]` y queda un acceso ambiguo que el linter rechaza.
    const botones =
      zona.current?.querySelectorAll<HTMLButtonElement>('[role="tab"]');
    botones?.[indice]?.focus();
  };

  const alPulsar = (e: React.KeyboardEvent, actual: number) => {
    // Las flechas son del patrón de pestañas. En un grupo de conmutadores
    // capturarlas quitaría el desplazamiento normal de la página.
    if (esFiltro) return;
    const ultimo = tabs.length - 1;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") {
      e.preventDefault();
      mover(actual === ultimo ? 0 : actual + 1);
    } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
      e.preventDefault();
      mover(actual === 0 ? ultimo : actual - 1);
    } else if (e.key === "Home") {
      e.preventDefault();
      mover(0);
    } else if (e.key === "End") {
      e.preventDefault();
      mover(ultimo);
    }
  };

  return (
    // El carril que se desplaza es ESTE, no la página. Con la barra de
    // píldoras suelta, en un móvil las siete secciones de Transparencia
    // sobresalían 327 px y arrastraban el documento entero: la cabecera y el
    // contenido se movían de lado al deslizar (2026-08-31).
    //
    // UN FILTRO SE PARTE EN RENGLONES, NO SE DESPLAZA (2026-11-14, visto por
    // el usuario en Transferencias desde el móvil). Tres botones cortados por
    // el borde, con el tercero escondido, parecían rotos; partidos en dos
    // renglones se leen todos. Las secciones siguen desplazándose: son siete y
    // partirlas empujaría el contenido hacia abajo.
    //
    // min-w-0 también en las secciones (8.31.1): dentro de una fila flex (con
    // su «?» al lado) el carril crecía hasta su contenido y la página de
    // Transferencias medía 917 px en un móvil.
    <div
      className={
        esFiltro ? "min-w-0 max-w-full" : "relative min-w-0 max-w-full"
      }
    >
      <div
        ref={carril}
        onScroll={esFiltro ? undefined : medir}
        className={
          // Barra fina: la de serie, gruesa y gris, pesaba más que las propias
          // pestañas; los degradados de los lados ya avisan de que hay más.
          esFiltro
            ? "min-w-0 max-w-full"
            : "-mx-1 overflow-x-auto px-1 [scrollbar-width:thin]"
        }
      >
        <div
          ref={zona}
          role={esFiltro ? "group" : "tablist"}
          aria-label={label}
          className={clsx(
            "gap-1 border border-[var(--border)] bg-[var(--surface-2)] p-1",
            esFiltro
              ? "inline-flex max-w-full flex-wrap rounded-2xl"
              : "inline-flex w-max rounded-full",
          )}
        >
          {tabs.map((t, i) => (
            <button
              key={t.key}
              role={esFiltro ? undefined : "tab"}
              id={esFiltro || !grupo ? undefined : idDePestana(grupo, t.key)}
              aria-controls={
                esFiltro || !grupo ? undefined : idDePanel(grupo, t.key)
              }
              // Un filtro dice si está PUESTO; una pestaña, si está elegida.
              aria-pressed={esFiltro ? active === t.key : undefined}
              aria-selected={esFiltro ? undefined : active === t.key}
              // Sólo la activa está en el orden de tabulación; entre ellas se
              // navega con las flechas. Es lo que espera quien usa teclado y lo
              // que evita convertir cada grupo de pestañas en un peaje.
              // En un filtro, en cambio, todas son parada: no es un `tablist` y
              // nadie espera tener que usar las flechas para descubrirlas.
              tabIndex={esFiltro || active === t.key ? 0 : -1}
              disabled={t.disabled}
              title={t.title}
              onClick={() => onChange(t.key)}
              onKeyDown={(e) => alPulsar(e, i)}
              className={clsx(
                "flex items-center gap-1.5 whitespace-nowrap rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors",
                t.disabled
                  ? "cursor-not-allowed text-[var(--muted)] opacity-40"
                  : active === t.key
                    ? "bg-[var(--surface)] text-[var(--text)] shadow-sm"
                    : "text-[var(--muted)] hover:text-[var(--text)]",
              )}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>
      </div>
      {!esFiltro && hayMas.izquierda && (
        <div
          aria-hidden
          className="pointer-events-none absolute inset-y-0 left-0 w-8 bg-gradient-to-r from-[var(--bg)] to-transparent"
        />
      )}
      {!esFiltro && hayMas.derecha && (
        <div
          aria-hidden
          className="pointer-events-none absolute inset-y-0 right-0 w-8 bg-gradient-to-l from-[var(--bg)] to-transparent"
        />
      )}
    </div>
  );
}
