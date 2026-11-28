import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import clsx from "clsx";
import { number } from "../hooks/useFormat";
import { nombreLargo } from "../utils/abreviaturas";

/**
 * Table component meeting the UI_GUIDELINES.md requirements:
 * sorting, filtering, sticky headers, column selector, CSV export and
 * keyboard navigation.
 */
export interface Column<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  /** Value used for sorting, filtering and CSV export. */
  value: (row: T) => string | number;
  /** Con qué se ordena, cuando no es lo mismo que se enseña y se exporta.
   *  2026-09-14, pedido del usuario: «Mejor TSI (jugador)» enseña el nombre
   *  pero se ordena por el TSI, no por orden alfabético. */
  sortValue?: (row: T) => string | number;
  /** Optional rich rendering. Falls back to `value`. */
  render?: (row: T) => React.ReactNode;
  /** Hidden by default but offered in the column selector. */
  optional?: boolean;
  /** La columna guarda un IDENTIFICADOR, no una cantidad: se pinta tal cual.
   *
   *  Sin `render`, una celda numérica entera se formatea con separador de
   *  miles, que es lo que quiere cualquier cifra que se lea como cantidad.
   *  Un identificador de Hattrick, no: «474.426.586» no es un número que
   *  nadie sume, es un nombre escrito con dígitos (2026-09-04). */
  raw?: boolean;
  /** Lo que explica la cabecera al pasar el ratón, cuando el nombre no basta
   *  (2026-11-21: «Precio de equilibrio»). Sin esto sólo se explican las
   *  abreviaturas. */
  headerTitle?: string;
}

/** LA PRIMERA COLUMNA, FIJA EN EL TELÉFONO (2026-11-21, revisión a 375 px
 *  pedida por el usuario). Al desplazar de lado una tabla ancha desaparecía el
 *  nombre y no se sabía de quién era cada fila; ahora se queda pegado a la
 *  izquierda, como en una hoja de cálculo. En pantallas anchas no cambia nada.
 *
 *  El fondo tiene que ser OPACO --si no, las columnas pasan por debajo y se
 *  leen a través--, y en una fila resaltada lleva el mismo tinte translúcido
 *  encima del fondo, para que no se vea como un parche blanco. */
//
// Y fuera del teléfono, en un solo renglón (2026-11-28): en una tabla ancha el
// nombre era la columna que cedía y «Herilala Njakanirina» ocupaba tres
// renglones mientras sobraba sitio en las demás. En el teléfono sí se parte,
// porque fijo a la izquierda se comería media pantalla.
const FIJA_BASE =
  "sm:whitespace-nowrap max-sm:sticky max-sm:left-0 max-sm:shadow-[1px_0_0_var(--border)]";
const FIJA = `${FIJA_BASE} max-sm:z-[1] max-sm:bg-[var(--surface)]`;
const FIJA_RESALTADA = `${FIJA_BASE} max-sm:z-[1] max-sm:[background:linear-gradient(var(--accent-soft),var(--accent-soft)),var(--surface)]`;
const FIJA_CABECERA = `${FIJA_BASE} max-sm:z-[2] max-sm:bg-[var(--surface-2)]`;

/** Se exige un ancho POSITIVO antes de concluir que la pantalla es estrecha.
 *  Un cero no es un móvil: es "todavía no se sabe" -- pasa con la pestaña
 *  oculta, en una captura de miniatura o al pintar en el servidor -- y
 *  tomarlo por móvil escondía doce columnas en un escritorio. Ante la duda se
 *  enseñan todas, que es lo que pidió el usuario. */
function pantallaEstrecha(): boolean {
  const ancho = typeof window === "undefined" ? 0 : window.innerWidth;
  return ancho > 0 && ancho < 768;
}

/** Lo que se pinta en una celda que no trae `render` propio.
 *
 *  Sólo se tocan los enteros: un decimal formateado se redondearía, y `value`
 *  se sigue usando en crudo para ordenar, filtrar y exportar, que es donde
 *  hace falta el número de verdad.
 */
function celda<T>(c: Column<T>, row: T): React.ReactNode {
  const v = c.value(row);
  if (c.raw || typeof v !== "number" || !Number.isInteger(v)) return v;
  return number(v);
}

interface Props<T> {
  rows: T[];
  columns: Column<T>[];
  rowKey: (row: T) => string | number;
  initialSort?: string;
  /** Dirección inicial del ordenamiento, por defecto descendente (el uso
   * más común: "mayor primero"). Una tabla de posiciones quiere lo
   * contrario: 1º arriba, no 8º. */
  initialDescending?: boolean;
  filterPlaceholder?: string;
  /** Sin la caja de buscar. Para una tabla corta y ya ordenada --el comparador
   *  enseña seis filas-- donde filtrar no ahorra nada y el hueco pesa. */
  sinFiltro?: boolean;
  /** Una fila de REFERENCIA, clavada arriba y sombreada.
   *
   *  No se ordena, no se filtra y no entra en el recuento: no es un dato de
   *  la tabla, es contra qué se leen los demás. El comparador de
   *  transferencias pone ahí tu propio jugador, para no tener que buscarlo
   *  entre las ventas para compararlo (2026-10-09). */
  filaFijada?: T | null;
  /** Sin los botones «Columnas» y «CSV» (2026-11-08, pedido del usuario para
   *  el comparador y su tabla de stand-by).
   *
   *  Son útiles en una tabla de exploración --Jugadores, Partidos-- donde uno
   *  esconde columnas y se lleva los datos. En el comparador no: las columnas
   *  las eligió él una por una y en el orden que dictó, así que un selector
   *  que las apague invita a deshacer esa decisión, y la descarga exportaba
   *  los valores de ORDENACIÓN en vez de lo que se lee --el peso como 100 en
   *  vez de «clavado», la edad como 2289 en vez de «20;49»-- que es un
   *  fichero que miente.
   *
   *  Se apaga por tabla y no para todas: el resto de la aplicación las sigue
   *  teniendo, que es lo que él pidió. */
  sinHerramientas?: boolean;
  csvName?: string;
  /** Qué poner cuando no hay ni una fila. OBLIGATORIO a propósito.
   *
   *  Era opcional con «Sin datos todavía.» de reserva, y 14 de 23 tablas se
   *  quedaban en él (2026-08-31): un texto que no dice qué debería haber ahí
   *  ni qué hacer para que aparezca, justo en la pantalla que más ve una
   *  cuenta recién creada. Las 9 que sí lo pasaban demuestran la diferencia:
   *  «Sin jugadores para calcular fidelidad», «Sin equipos en esta categoría».
   *
   *  El patrón está copiado de `ariaLabel` en las gráficas: allí es
   *  obligatorio por tipo y las 30 llamadas tienen nombre útil. Donde el
   *  sistema obliga no hay excepciones; donde tiene valor por defecto, el 60%
   *  se queda en él. */
  emptyMessage: string;
  selectedRowKey?: string | number | null;
  onRowClick?: (row: T) => void;
  /** Ninguna celda se parte en dos renglones. Para las tablas tan anchas que
   *  ya se desplazan de lado: ahí partir no ahorra sitio y sólo deja filas
   *  de alturas distintas (Detalle de Transferencias, 43 columnas). */
  sinPartir?: boolean;
}

export function DataTable<T>({
  rows,
  columns,
  rowKey,
  initialSort,
  initialDescending = true,
  filterPlaceholder: placeholderPedido,
  sinFiltro = false,
  filaFijada = null,
  sinHerramientas = false,
  csvName = "export",
  emptyMessage,
  selectedRowKey,
  onRowClick,
  sinPartir = false,
}: Props<T>) {
  const { t } = useTranslation();
  const filterPlaceholder = placeholderPedido ?? t("tabla.filtrar", "Filtrar…");
  const [sortKey, setSortKey] = useState(initialSort ?? columns[0]?.key);
  const [descending, setDescending] = useState(initialDescending);
  const [filter, setFilter] = useState("");
  // Todas las columnas visibles de entrada (2026-09-01, pedido del usuario:
  // «que todas las tablas tengan como default en columnas: Todas»). Antes,
  // las marcadas `optional` nacían ocultas, y en varias tablas eso dejaba
  // fuera justo lo que se había ido añadiendo: había que abrir «Columnas» y
  // saber que faltaba algo para llegar a ello.
  //
  // MENOS EN UNA PANTALLA ESTRECHA (2026-09-02). Ahí «todas» se paga en
  // desplazamiento lateral: en Jugadores son 29 columnas y 2.589px, siete
  // arrastres para llegar al final, y la tabla deja de servir para mirar algo
  // rápido. En móvil se arranca con las esenciales y el selector sigue
  // estando para pedir el resto -- que es justo lo contrario de esconder algo
  // sin decirlo.
  //
  // Se decide UNA VEZ, al montar: una tabla que se reordena sola al girar el
  // teléfono sorprende más de lo que ayuda.
  const [hidden, setHidden] = useState<Set<string>>(() =>
    pantallaEstrecha()
      ? new Set(columns.filter((c) => c.optional).map((c) => c.key))
      : new Set(),
  );
  // LAS COLUMNAS QUE LLEGAN DESPUÉS (2026-11-18). Las de las clasificaciones
  // propias del usuario aparecen cuando responde su petición, con la tabla
  // ya montada: sin esto se saltaban la regla de arriba y en un móvil salían
  // siempre. Se les aplica la misma regla, una vez, al aparecer.
  const conocidas = useRef(new Set(columns.map((c) => c.key)));
  const claves = columns.map((c) => c.key).join("|");
  useEffect(() => {
    const nuevas = columns.filter((c) => !conocidas.current.has(c.key));
    if (nuevas.length === 0) return;
    for (const c of nuevas) conocidas.current.add(c.key);
    const ocultar = nuevas.filter((c) => c.optional).map((c) => c.key);
    if (pantallaEstrecha() && ocultar.length > 0)
      setHidden((h) => new Set([...h, ...ocultar]));
    // `columns` es otra lista en cada render; lo que cuenta son sus claves.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claves]);
  const [showPicker, setShowPicker] = useState(false);

  // El selector de columnas sólo se cerraba volviendo a pulsar «Columnas»:
  // ni Escape ni pinchar fuera lo cerraban, que es lo que todo el mundo
  // intenta primero con un desplegable (2026-08-31).
  useEffect(() => {
    if (!showPicker) return;
    const alPulsar = (e: KeyboardEvent) => {
      if (e.key === "Escape") setShowPicker(false);
    };
    const alPinchar = (e: MouseEvent) => {
      // `data-picker` marca lo que pertenece al desplegable --el botón que lo
      // abre y el panel--, que están en ramas distintas del árbol.
      const dentro = (e.target as Element | null)?.closest?.("[data-picker]");
      if (!dentro) setShowPicker(false);
    };
    document.addEventListener("keydown", alPulsar);
    document.addEventListener("mousedown", alPinchar);
    return () => {
      document.removeEventListener("keydown", alPulsar);
      document.removeEventListener("mousedown", alPinchar);
    };
  }, [showPicker]);
  const [focused, setFocused] = useState(0);
  // EL CURSOR SOLO SE PINTA CUANDO HAY TECLADO (2026-10-09). `focused`
  // arranca en 0 y la fila 0 salia sombreada SIEMPRE, en todas las tablas de
  // la aplicacion, desde el primer render: un cursor que nadie habia puesto.
  // Pasaba desapercibido hasta que el comparador clavo arriba una fila de
  // referencia, tambien sombreada, y el usuario pregunto por que habia dos.
  // Con dos sombreados iguales no se sabe cual significa que.
  const [conFoco, setConFoco] = useState(false);

  const visible = columns.filter((c) => !hidden.has(c.key));

  const processed = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    const filtered = needle
      ? rows.filter((r) =>
          visible.some((c) =>
            String(c.value(r)).toLowerCase().includes(needle),
          ),
        )
      : rows;

    const col = columns.find((c) => c.key === sortKey);
    if (!col) return filtered;

    const orden = col.sortValue ?? col.value;
    return [...filtered].sort((a, b) => {
      const x = orden(a);
      const y = orden(b);
      const cmp =
        typeof x === "string" || typeof y === "string"
          ? String(x).localeCompare(String(y))
          : (x as number) - (y as number);
      return descending ? -cmp : cmp;
    });
  }, [rows, columns, visible, filter, sortKey, descending]);

  function toggleSort(key: string) {
    if (key === sortKey) setDescending((d) => !d);
    else {
      setSortKey(key);
      setDescending(true);
    }
  }

  function exportCsv() {
    const header = visible.map((c) => c.header).join(",");
    const body = processed
      .map((r) =>
        visible
          .map((c) => {
            const v = String(c.value(r));
            return v.includes(",") || v.includes('"')
              ? `"${v.replace(/"/g, '""')}"`
              : v;
          })
          .join(","),
      )
      .join("\n");
    const blob = new Blob([`${header}\n${body}`], {
      type: "text/csv;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${csvName}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLTableSectionElement>) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setFocused((i) => Math.min(i + 1, processed.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setFocused((i) => Math.max(i - 1, 0));
    } else if (e.key === "Home") {
      setFocused(0);
    } else if (e.key === "End") {
      setFocused(processed.length - 1);
    }
  }

  return (
    // `min-w-0` para que la tabla pueda encoger por debajo del ancho de su
    // contenido en vez de empujar a su contenedor. NO resuelve por sí solo el
    // desbordamiento de Partidos en móvil --medido: sigue en 110 px-- pero es
    // correcto y quita una de las causas posibles (2026-08-31).
    <div className="min-w-0 rounded-lg border border-[var(--border)] bg-[var(--surface)]">
      <div className="flex min-w-0 flex-wrap items-center gap-2 border-b border-[var(--border)] p-3">
        {!sinFiltro && (
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder={filterPlaceholder}
            aria-label={filterPlaceholder}
            className="w-full min-w-0 flex-1 rounded-md border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-sm sm:w-auto sm:min-w-48"
          />
        )}
        <span className="mr-auto text-xs text-[var(--muted)]">
          {t("comun.nDeTotal", "{{n}} de {{total}}", {
            n: processed.length,
            total: rows.length,
          })}
        </span>
        {!sinHerramientas && (
          <>
            <button
              data-picker=""
              onClick={() => setShowPicker((s) => !s)}
              className="rounded-md border border-[var(--border)] px-3 py-1.5 text-sm"
              aria-expanded={showPicker}
            >
              {t("tabla.columnas", "Columnas")}
            </button>
            <button
              onClick={exportCsv}
              className="rounded-md border border-[var(--border)] px-3 py-1.5 text-sm"
            >
              CSV
            </button>
          </>
        )}
      </div>

      {showPicker && (
        <div
          data-picker=""
          className="flex flex-wrap gap-3 border-b border-[var(--border)] bg-[var(--surface-2)] p-3"
        >
          {columns.map((c) => (
            <label key={c.key} className="flex items-center gap-1.5 text-sm">
              <input
                type="checkbox"
                checked={!hidden.has(c.key)}
                onChange={() =>
                  setHidden((h) => {
                    const next = new Set(h);
                    if (next.has(c.key)) {
                      next.delete(c.key);
                    } else {
                      next.add(c.key);
                    }
                    return next;
                  })
                }
              />
              {c.header}
              {nombreLargo(c.header) && (
                <span className="text-[var(--muted)]">
                  {" "}
                  · {nombreLargo(c.header)}
                </span>
              )}
            </label>
          ))}
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-[var(--surface-2)]">
            <tr>
              {visible.map((c, ci) => (
                <th
                  key={c.key}
                  scope="col"
                  onClick={() => toggleSort(c.key)}
                  // Enter Y Espacio: son las dos teclas con las que se
                  // activa cualquier control, y aquí sólo funcionaba Enter.
                  // Peor: sin `preventDefault` el Espacio hacía scroll de
                  // página, así que quien lo pulsaba para ordenar perdía el
                  // sitio en la tabla y no ordenaba nada (2026-08-31).
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      toggleSort(c.key);
                    }
                  }}
                  tabIndex={0}
                  aria-sort={
                    sortKey === c.key
                      ? descending
                        ? "descending"
                        : "ascending"
                      : "none"
                  }
                  className={clsx(
                    "cursor-pointer whitespace-nowrap px-3 py-2 text-xs font-medium text-[var(--muted)]",
                    c.align === "left" ? "text-left" : "text-right",
                    ci === 0 && FIJA_CABECERA,
                  )}
                >
                  {/* Una abreviatura sin nada que la explique obliga a
                      recordar doce claves. El título la enseña al ratón y
                      `aria-label` se la da al lector de pantalla, que si no
                      leería «FO» y ya. */}
                  <span
                    title={c.headerTitle ?? nombreLargo(c.header)}
                    aria-label={nombreLargo(c.header)}
                    className={
                      c.headerTitle
                        ? "cursor-help underline decoration-dotted underline-offset-2"
                        : undefined
                    }
                  >
                    {c.header}
                  </span>
                  {sortKey === c.key && (descending ? " ↓" : " ↑")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody
            tabIndex={0}
            onKeyDown={onKeyDown}
            onFocus={() => setConFoco(true)}
            onBlur={() => setConFoco(false)}
          >
            {processed.length === 0 && (
              <tr>
                <td
                  colSpan={visible.length}
                  className="p-8 text-center text-[var(--muted)]"
                >
                  {/* Vacío por el filtro y vacío porque no hay datos son dos
                      cosas distintas, y hasta el 2026-08-31 las dos decían
                      «Sin datos todavía»: un diagnóstico equivocado --las
                      filas existían-- y un remedio equivocado, porque
                      «todavía» invita a esperar cuando lo que hace falta es
                      borrar el filtro. Además no había salida a mano. */}
                  {filter.trim() && rows.length > 0 ? (
                    <>
                      {t("tabla.ningunResultado", "Ningún resultado para")}{" "}
                      <b className="text-[var(--text)]">«{filter.trim()}»</b>,{" "}
                      {t("tabla.deTotal", "de {{n}} en total.", {
                        n: rows.length,
                      })}
                      <button
                        type="button"
                        onClick={() => setFilter("")}
                        className="ml-2 rounded border border-[var(--border)] px-2 py-0.5 text-xs hover:border-[var(--accent)] hover:text-[var(--text)]"
                      >
                        {t("tabla.quitarFiltro", "Quitar el filtro")}
                      </button>
                    </>
                  ) : (
                    emptyMessage
                  )}
                </td>
              </tr>
            )}
            {filaFijada != null && (
              <tr className="border-t border-[var(--border)] bg-[var(--accent-soft)] ring-1 ring-inset ring-[var(--accent)]">
                {visible.map((c, ci) => (
                  <td
                    key={c.key}
                    className={clsx(
                      "px-3 py-1.5 tabular-nums",
                      sinPartir && "whitespace-nowrap",
                      // Las cifras no se parten: «5.099.000 US$» en dos
                      // renglones doblaba la altura de la fila.
                      c.align === "left"
                        ? "text-left"
                        : "whitespace-nowrap text-right",
                      ci === 0 && FIJA_RESALTADA,
                    )}
                  >
                    {c.render ? c.render(filaFijada) : celda(c, filaFijada)}
                  </td>
                ))}
              </tr>
            )}
            {processed.map((row, i) => (
              <tr
                key={rowKey(row)}
                // EL CURSOR VA A LA FILA PULSADA (2026-11-14, visto por el
                // usuario en el comparador). Pulsar una fila da el foco al
                // cuerpo de la tabla, y eso pintaba el cursor donde estuviera
                // --la fila 0--: se iluminaba siempre la primera.
                onMouseDown={() => setFocused(i)}
                onClick={() => onRowClick?.(row)}
                className={clsx(
                  "border-t border-[var(--border)]",
                  onRowClick &&
                    "cursor-pointer hover:bg-[color-mix(in_srgb,var(--surface-2)_70%,transparent)]",
                  conFoco && i === focused && "bg-[var(--accent-soft)]",
                  selectedRowKey === rowKey(row) &&
                    "bg-[var(--accent-soft)] ring-1 ring-inset ring-[var(--accent)]",
                )}
              >
                {visible.map((c, ci) => (
                  <td
                    key={c.key}
                    className={clsx(
                      "px-3 py-1.5 tabular-nums",
                      sinPartir && "whitespace-nowrap",
                      // Las cifras no se parten: «5.099.000 US$» en dos
                      // renglones doblaba la altura de la fila.
                      c.align === "left"
                        ? "text-left"
                        : "whitespace-nowrap text-right",
                      ci === 0 &&
                        ((conFoco && i === focused) ||
                        selectedRowKey === rowKey(row)
                          ? FIJA_RESALTADA
                          : FIJA),
                    )}
                  >
                    {c.render ? c.render(row) : celda(c, row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
