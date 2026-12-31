import { EnlaceATransparencia } from "../components/EnlaceATransparencia";
import { useMemo, useState } from "react";
import clsx from "clsx";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useConsulta } from "../hooks/useConsulta";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import type { CustomSeriesRenderItem, EChartsOption } from "echarts";
import { Chart } from "../charts/Chart";
import { colores } from "../charts/colors";
import { CountryCell } from "../components/CountryFlag";
import { Column, DataTable } from "../components/DataTable";
import { INTENTOS_DE_TRANSFERENCIA_VISIBLES } from "../config/flags";
import {
  Empty,
  ErrorState,
  Kpi,
  Loading,
  Note,
  Panel,
  SinDatos,
} from "../components/Panels";
import { Specialty } from "../components/Specialty";
import { PlayerLink } from "../components/PlayerLink";
import { Ayuda } from "../components/Ayuda";
import { Tabs, PanelDePestanas } from "../components/Tabs";
import {
  date,
  money,
  number,
  parseUtc,
  compact,
  decimal,
  htAgeTexto,
  metric,
} from "../hooks/useFormat";
import { useDialogoModal } from "../hooks/useModal";
import { BotonDeBorrado } from "../components/BotonDeBorrado";
import { useIsDarkTheme } from "../hooks/useTheme";
import {
  TEAM_ID,
  usePlayerBalance,
  usePlayerClasses,
  useEconomy,
  usePreciosComparables,
  useSquad,
} from "../hooks/useTeam";
import { api, errorMessage } from "../services/api";
import type { PlayerBalanceRow, PrecioDeUnJugador } from "../services/api";

import {
  leerRoi,
  precioParaRoi,
  simularVenta,
} from "../utils/simulacionDeVenta";
import { tx } from "../i18n/tx";
import { usePersistido } from "../hooks/usePersistido";
import { FiltroDeClases } from "../components/clases/FiltroDeClases";
import {
  idsDelFiltro,
  SIN_FILTRO,
  type ValorDelFiltro,
} from "../components/clases/filtro";
import { explicacionDelEquilibrio } from "../components/PrecioDeEquilibrio";
import { ValoracionDelEquipo } from "../components/ValoracionDelEquipo";
import { terminoOficial } from "../i18n/glosario";
import { MapaDePaises } from "../components/transferencias/MapaDePaises";
import {
  nombreDeLaZona,
  zonaDe,
} from "../components/transferencias/zonasDelMapa";
const UNKNOWN_TRAINING = tx("Sin evidencia suficiente");
const UNKNOWN_SEASON = tx("Temporada desconocida");
const UNKNOWN_AGE = tx("Edad desconocida");
const UNKNOWN_TOP_SKILL = "?";
/** La semana sin temporada: "05", no "83-05". Con dos dígitos para que el eje
 *  ordene y se lea igual de la 01 a la 16. */
const weekLabel = (n: number) => String(n).padStart(2, "0");
const UNKNOWN_WEEK = tx("sin fecha");
const UNKNOWN_BID_HOUR = tx("Hora desconocida");
const UNKNOWN_SPECIALTY = tx("Especialidad desconocida");

/** La especialidad de una fila, para los desgloses (2026-11-28). «Ninguna»
 *  se lee «Sin especialidad»; «?» es que no se sabe (ex-jugadores que
 *  Hattrick ya no devuelve) y va aparte, no como una especialidad más. */
function especialidadDe(r: PlayerBalanceRow): string {
  if (!r.specialty || r.specialty === "?") return UNKNOWN_SPECIALTY;
  if (r.specialty === "Ninguna") return tx("Sin especialidad");
  return r.specialty;
}

/** Las gráficas de los desgloses que, al tocarlas, filtran toda la página
 *  (2026-11-28, pedido del usuario). «De la compra a la venta» no está: es
 *  un recorrido, no un reparto. */
type DimensionDeFiltro =
  | "temporada"
  | "semanaVenta"
  | "semanaCompra"
  | "entrenamiento"
  | "edad"
  | "habilidad"
  | "hora"
  | "especialidad"
  | "destino"
  | "nacionalidad";

interface FiltroDeBarra {
  dim: DimensionDeFiltro;
  valor: string;
}

const NOMBRE_DE_LA_DIMENSION: Record<DimensionDeFiltro, string> = {
  temporada: tx("Temporada"),
  semanaVenta: tx("Semana de venta"),
  semanaCompra: tx("Semana de compra"),
  entrenamiento: tx("Entrenamiento"),
  edad: tx("Edad"),
  habilidad: tx("Habilidad más alta"),
  hora: tx("Hora de la puja"),
  especialidad: tx("Especialidad"),
  destino: tx("Destino"),
  nacionalidad: tx("Nacionalidad"),
};

/** El grupo de una fila en cada dimensión: la MISMA clave que pinta la
 *  barra, para que tocarla filtre exactamente lo que se ve. */
function claveDe(dim: DimensionDeFiltro, r: PlayerBalanceRow): string {
  switch (dim) {
    case "temporada":
      return temporadaDe(r);
    case "semanaVenta":
      return r.weekAtSale != null ? weekLabel(r.weekAtSale) : UNKNOWN_WEEK;
    case "semanaCompra":
      return r.weekAtPurchase != null
        ? weekLabel(r.weekAtPurchase)
        : UNKNOWN_WEEK;
    case "entrenamiento":
      return entrenamientoDe(r);
    case "edad":
      return typeof r.ageAtSale === "number"
        ? ageBucket(Math.floor(r.ageAtSale))
        : UNKNOWN_AGE;
    case "habilidad":
      return r.topSkillAtSale ?? UNKNOWN_TOP_SKILL;
    case "hora":
      return r.bidHourAtSale != null
        ? bidHourBucket(r.soldAt)
        : UNKNOWN_BID_HOUR;
    case "especialidad":
      return especialidadDe(r);
    case "destino":
      return zonaDe(r, "destino");
    case "nacionalidad":
      return zonaDe(r, "nacionalidad");
  }
}

function aplicarFiltros(
  filas: PlayerBalanceRow[],
  filtros: FiltroDeBarra[],
): PlayerBalanceRow[] {
  if (filtros.length === 0) return filas;
  return filas.filter((r) =>
    filtros.every((f) => claveDe(f.dim, r) === f.valor),
  );
}

/** Cómo se lee un filtro en su etiqueta: los países, por su nombre. */
function etiquetaDelFiltro(f: FiltroDeBarra): string {
  const valor =
    f.dim === "destino" || f.dim === "nacionalidad"
      ? nombreDeLaZona(f.valor, f.dim)
      : f.valor;
  return `${NOMBRE_DE_LA_DIMENSION[f.dim]}: ${valor}`;
}

/** Lo que una gráfica necesita para filtrar al tocarla. */
interface FiltroDelPanel {
  seleccion: string | null;
  onToca: (clave: string) => void;
}

const PISTA_DE_FILTRO = tx("Clic para filtrar");

/** El bloque de dos horas en que se cerró la puja, EN TU RELOJ.
 *
 * 2026-08-22, pedido por el usuario. El servidor agrupaba por la hora UTC, que
 * no es la de nadie: una puja cerrada a las 19:00 en Colombia caía en el bloque
 * de medianoche. `worlddetails.xml` no sirve para arreglarlo, de cada país da
 * `ZoneName`, y para Colombia vale "South America", una región, no una zona
 * horaria, , así que se resuelve como se resolvió la hora de los partidos de
 * Copa: la fecha viaja en UTC y el navegador la pone en la hora de quien mira.
 * Así cada usuario ve la suya sin configurar nada.
 */
function bidHourBucket(soldAt: string | null): string {
  if (!soldAt) return UNKNOWN_BID_HOUR;
  const cuando = parseUtc(soldAt);
  if (Number.isNaN(cuando.getTime())) return UNKNOWN_BID_HOUR;
  const inicio = Math.floor(cuando.getHours() / 2) * 2;
  const fin = (inicio + 2) % 24;
  const dosDigitos = (h: number) => String(h).padStart(2, "0");
  return `${dosDigitos(inicio)}:00 - ${dosDigitos(fin)}:00`;
}

// Mismos cubos que `_age_bucket` en el backend (player_balance.py), pedido
// explícitamente 2026-08-04 en el filtro general de temporadas: al filtrar
// por temporada, los desgloses "por Entrenamiento/Edad/Habilidad/Hora" se
// recalculan aquí, en el cliente, sobre el subconjunto filtrado (mismos
// cubos, mismo criterio, nunca un número inventado).
const AGE_BUCKETS: [number, string][] = [
  [18, "17–18"],
  [21, "19–21"],
  [24, "22–24"],
  [28, "25–28"],
  [31, "29–31"],
];
const AGE_BUCKET_OVERFLOW = "32+";
const AGE_LABELS_ORDER = [
  ...AGE_BUCKETS.map(([, label]) => label),
  AGE_BUCKET_OVERFLOW,
  UNKNOWN_AGE,
];
function ageBucket(ageYears: number): string {
  for (const [max, label] of AGE_BUCKETS) {
    if (ageYears <= max) return label;
  }
  return AGE_BUCKET_OVERFLOW;
}
function ageSortKey(label: string): number {
  const i = AGE_LABELS_ORDER.indexOf(label);
  return i === -1 ? AGE_LABELS_ORDER.length : i;
}

// Orden numérico de "Temporada N", "Temporada desconocida" siempre al final.
function seasonSortKey(label: string): [number, number] {
  if (label === UNKNOWN_SEASON) return [1, 0];
  return [0, Number(label.match(/\d+/)?.[0]) || 0];
}

/** La temporada y el entrenamiento llegan del servidor en español, porque el
 *  servidor los usa como claves. Se traducen aquí, una sola vez, antes de
 *  agrupar: así el filtro, el orden y las gráficas hablan el mismo idioma. */
function temporadaDe(r: PlayerBalanceRow): string {
  const n = r.seasonAtSale?.match(/^Temporada (\d+)$/)?.[1];
  if (n) return tx("Temporada {{v0}}", { v0: n });
  return r.seasonAtSale ? tx(r.seasonAtSale) : UNKNOWN_SEASON;
}
function entrenamientoDe(r: PlayerBalanceRow): string {
  return r.derivedTrainingSkill ? tx(r.derivedTrainingSkill) : UNKNOWN_TRAINING;
}

// Mismo formato de 12 horas que `_format_hour_range` en el backend
// (player_balance.py), necesario para poder ordenar cronológicamente los
// bloques de 2 horas que llegan como texto ("2:00 a 4:00 p.m."), ya que el
// desglose por hora se recalcula aquí, en el cliente, sobre las filas
// filtradas.
function splitHour12(hour: number): [number, string] {
  const period = hour < 12 ? "a.m." : "p.m.";
  return [hour % 12 || 12, period];
}
function formatHourRange(start: number, end: number): string {
  const [startH12, startPeriod] = splitHour12(start);
  const [endH12, endPeriod] = splitHour12(end % 24);
  if (startPeriod === endPeriod)
    return `${startH12}:00 a ${endH12}:00 ${endPeriod}`;
  return `${startH12}:00 ${startPeriod} a ${endH12}:00 ${endPeriod}`;
}
const BID_HOUR_LABELS_ORDER = Array.from({ length: 12 }, (_, i) =>
  formatHourRange(i * 2, i * 2 + 2),
);
function bidHourSortKey(label: string): number {
  const i = BID_HOUR_LABELS_ORDER.indexOf(label);
  return i === -1 ? BID_HOUR_LABELS_ORDER.length : i;
}

// Abrevia cifras grandes de moneda en los ejes de las gráficas ("2,4 M" en
// vez de "2400000"), pedido explícitamente 2026-08-11, se veían feas.
function compactNumber(value: number): string {
  // Era `Intl` con locale propio y un `replace` de la coma detras para
  // deshacer lo que el propio `Intl` hacia. Ahora sale del modulo compartido.
  return compact(value);
}

// Rojo/gris/verde de las cascadas y el mapa de calor de ROI, deben coincidir
// EXACTAMENTE con --danger/--muted/--positive de index.css en el tema activo
// (pedido explícitamente: los colores de las gráficas se veían distintos a
// los de las etiquetas de texto, antes los gráficos usaban siempre el hex
// del tema oscuro sin importar el tema real).
const CHART_COLORS = {
  dark: { positive: "#2fbf71", danger: "#e5484d", muted: "#8b8b93" },
  light: { positive: "#1a9e5c", danger: "#d1383d", muted: "#71717a" },
};

// Icono de corazón (Material Design), viewBox 0 0 24 24, ECharts acepta
// una ruta SVG como símbolo de un scatter vía `path://`.
const HEART_SYMBOL =
  "path://M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z";

// Diagrama de puntos, cada transferencia es una bolita, pedido
// explícitamente 2026-08-04. A diferencia del scatter (Δ TSI vs. ROI), la
// posición es un RANGO (1º, 2º, 3º...), no un valor numérico en un eje
// así un outlier de ROI extremo no aplasta la escala de todos los demás,
// solo queda en un extremo de la fila.
type DotSortKey =
  "date" | "roi" | "value" | "tsiPurchase" | "tsiSale" | "deltaTsi" | "age";

const DOT_SORT_OPTIONS: [DotSortKey, string][] = [
  ["date", "Fecha"],
  ["roi", "ROI"],
  ["value", "Valor de la transacción"],
  ["tsiPurchase", "TSI inicial"],
  ["tsiSale", "TSI final"],
  ["deltaTsi", "Δ TSI"],
  ["age", "Edad"],
];

type DotRow = PlayerBalanceRow & { roiPct: number; salePrice: number };

function dotSortValue(r: DotRow, key: DotSortKey): number {
  switch (key) {
    case "date":
      return r.soldAt ? new Date(r.soldAt).getTime() : -Infinity;
    case "roi":
      return r.roiPct;
    case "value":
      return r.salePrice;
    case "tsiPurchase":
      return typeof r.tsiAtPurchase === "number" ? r.tsiAtPurchase : -Infinity;
    case "tsiSale":
      return typeof r.tsiAtSale === "number" ? r.tsiAtSale : -Infinity;
    case "deltaTsi":
      return typeof r.deltaTsi === "number" ? r.deltaTsi : -Infinity;
    case "age":
      return typeof r.ageAtSale === "number" ? r.ageAtSale : -Infinity;
  }
}

// Color divergente por ROI (pedido explícitamente 2026-08-04, en vez de
// edad, "es la señal de negocio que más importa, no cubierta por nada más
// en esta gráfica"). Recortado a ±300%: sin esto, dos o tres ventas con
// ROI de decenas de miles por ciento (compras muy baratas con una
// revalorización real modesta) dejarían a todas las demás en el mismo tono
// apagado, el tooltip siempre muestra el ROI real, sin recortar.
const DOT_ROI_CAP = 300;
// Suavizado con raíz cuadrada (pedido explícitamente 2026-08-05, "-sqrt()"
// para los negativos): antes de mapear a color, se aplica sqrt con signo
// al ROI ya recortado, una escala lineal deja casi todo en el gris del
// medio salvo los pocos extremos; sqrt es cóncava (crece rápido cerca de
// 0 y se aplana después), así que ventas con ROI modesto ya se ven bien
// diferenciadas en color, no solo las de ROI enorme.
function signedSqrt(x: number): number {
  return Math.sign(x) * Math.sqrt(Math.abs(x));
}
const DOT_ROI_COLOR_BOUND = Math.sqrt(DOT_ROI_CAP);
function clampRoiForColor(roiPct: number): number {
  return signedSqrt(Math.max(-DOT_ROI_CAP, Math.min(DOT_ROI_CAP, roiPct)));
}

type SectionKey =
  | "resumen"
  | "totales"
  | "desgloses"
  | "roi"
  | "intentos"
  | "detalle"
  | "plantilla"
  | "simulador";

/** Una chispa: cómo se ha movido el precio, en sesenta píxeles.
 *
 *  Decorativa a propósito --`aria-hidden`--: el dato que importa va al lado en
 *  cifras, y una línea de seis puntos no se lee con lector de pantalla. */
function Chispa({ valores }: { valores: number[] }) {
  if (valores.length < 2) return null;
  const lo = Math.min(...valores);
  const hi = Math.max(...valores);
  const ancho = valores.length - 1 || 1;
  const puntos = valores
    .map((v, i) => {
      const x = (i / ancho) * 60;
      const y = 18 - ((v - lo) / (hi - lo || 1)) * 14;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const sube = (valores.at(-1) ?? 0) >= (valores[0] ?? 0);
  return (
    <svg viewBox="0 0 60 20" width="60" height="20" aria-hidden="true">
      <polyline
        points={puntos}
        fill="none"
        strokeWidth="1.5"
        strokeLinejoin="round"
        stroke={sube ? "var(--positive)" : "var(--danger)"}
      />
    </svg>
  );
}

/** Una señal corta al lado del número: «pocas», «+3 en puja», «9 sem».
 *
 *  SIN PASTILLA, Y ES LO QUE LA HACE SERVIR (2026-10-27). Con fondo y relleno
 *  cada señal pedía su propio ancho, la celda no cabía y las cuatro se
 *  apilaban en vertical: veinticinco filas de ochenta píxeles de alto por una
 *  columna que es un apunte al margen. En texto y en una sola línea dice lo
 *  mismo y no empuja a nadie. */
function Senal({
  children,
  tono,
}: {
  children: string;
  tono: "aviso" | "gris";
}) {
  return (
    <span
      className={clsx(
        "text-[11px]",
        tono === "aviso" ? "text-[var(--warning)]" : "text-[var(--muted)]",
      )}
    >
      {children}
    </span>
  );
}

/** LO QUE VALDRÍA VENDER HOY, toda la plantilla de un vistazo.
 *
 *  2026-10-27, pedido del usuario: «dentro de Transferencias/Mi Plantilla,
 *  debemos ver una tabla con el Precio y algunos daticos».
 *
 *  TRES COSAS DISTINTAS Y AGRUPADAS COMO TALES, porque confundirlas es el
 *  error que esta tabla tiene que hacer imposible:
 *
 *  · **el precio** es lo que ha costado gente parecida, no lo que vale él;
 *  · **el coste** es lo tuyo: compra o ascenso, sueldos e intentos de venta;
 *  · **el saldo** es la resta, con la comisión de la casa ya quitada.
 *
 *  El precio llega del comparable y el resto de `player_balance`, que ya los
 *  calculaba para el simulador: la cuenta no se duplica. Y pulsar «simular»
 *  abre la pestaña «Simulador de venta» con este jugador y este precio, que es
 *  lo que une las dos pestañas (2026-12-07: el simulador vivía debajo de esta
 *  tabla y el usuario lo quiso con su propia pestaña).
 */
function TablaDeLaPlantilla({
  jugadores,
  precios,
  moneda,
  cargando,
  onSimular,
}: {
  jugadores: PlayerBalanceRow[];
  precios: PrecioDeUnJugador[];
  moneda: string;
  cargando: boolean;
  onSimular: (htPlayerId: number, precio: number | null) => void;
}) {
  // EL FILTRO DE CLASES (2026-11-18, el mismo de Jugadores). Filtra antes de
  // sumar: con «Caros» elegido, los cuatro totales de arriba son los de los
  // Caros. No es una recomendación de venta; la decisión sigue siendo tuya,
  // con el simulador delante.
  const clases = usePlayerClasses();
  const [filtroDeClases, setFiltroDeClases] = usePersistido<ValorDelFiltro>(
    "transferencias.filtro-de-clases",
    SIN_FILTRO,
  );
  const ids = clases.data ? idsDelFiltro(clases.data, filtroDeClases) : null;
  const porJugador = new Map(precios.map((p) => [p.htPlayerId, p]));
  const porBalance = new Map(jugadores.map((j) => [j.htPlayerId, j]));
  // TODA LA PLANTILLA (2026-11-21, pedido del usuario al unificar con Valor de
  // Plantilla): los del balance y los que sólo tienen precio --canteranos,
  // gente sin costo conocido--, para que la tabla sume lo mismo que el total
  // de arriba. A éstos les faltan costo, saldo y equilibrio, y se ve «—».
  const todos = [...new Set([...porBalance.keys(), ...porJugador.keys()])];
  const filas = todos
    .filter((id) => !ids || ids.has(id))
    .map((id) => {
      const j = porBalance.get(id) ?? null;
      const precio = porJugador.get(id) ?? null;
      const agentPct = j?.agentPctIfSoldNow ?? null;
      const simulacion =
        j && precio?.media != null && agentPct != null
          ? simularVenta({
              precio: precio.media,
              agentPct,
              gastos: j.totalCost,
              resaleBonusShare: j.resaleBonusShare,
            })
          : null;
      return {
        id,
        nombre: j?.name ?? precio?.nombre ?? "",
        balance: j,
        precio,
        agentPct,
        simulacion,
      };
    })
    // Primero lo que más deja, y al final lo que no se puede calcular: una
    // fila sin saldo no es «la peor», es que falta un dato.
    .sort(
      (a, b) =>
        (b.simulacion?.saldo ?? -Infinity) - (a.simulacion?.saldo ?? -Infinity),
    );

  type Fila = (typeof filas)[number];

  const conSaldo = filas.filter((f) => f.simulacion != null);
  const costeTotal = conSaldo.reduce(
    (t, f) => t + (f.balance?.totalCost ?? 0),
    0,
  );
  const netoTotal = conSaldo.reduce((t, f) => t + (f.simulacion?.neto ?? 0), 0);
  const saldoTotal = netoTotal - costeTotal;

  const columnas: Column<Fila>[] = [
    {
      key: "jugador",
      header: tx("Jugador"),
      align: "left",
      value: (f) => f.nombre,
      render: (f) => (
        <span className="whitespace-nowrap">
          <PlayerLink htPlayerId={f.id} name={f.nombre} />
          <span className="ml-1 text-xs text-[var(--muted)]">
            {f.precio ? tx("{{v0}} años", { v0: f.precio.edad }) : ""}
          </span>
        </span>
      ),
    },
    {
      key: "precio",
      header: tx("Precio comparable"),
      align: "right",
      // EL CENTINELA SE QUEDA EN `sortValue`: `value` es lo que se exporta
      // y se filtra, así que un -1 ahí viajaba al CSV como si fuera un
      // precio. Vacío es lo que de verdad hay cuando no hay dato.
      value: (f) => f.precio?.media ?? "",
      sortValue: (f) => f.precio?.media ?? -1,
      render: (f) =>
        f.precio?.media == null ? (
          <span className="whitespace-nowrap text-xs text-[var(--muted)]">
            {tx("sin ventas parecidas")}
          </span>
        ) : (
          <span className="whitespace-nowrap">
            <span className="tabular-nums">
              {money(f.precio.media, moneda)}
            </span>
            <span className="block text-[10px] text-[var(--muted)]">
              {tx("mediana")} {money(f.precio.mediana ?? 0, moneda)}
            </span>
          </span>
        ),
    },
    {
      key: "sobre",
      header: tx("Ventas cerradas"),
      align: "left",
      value: (f) => f.precio?.n ?? 0,
      // UNA SOLA LÍNEA, con separadores y sin pastillas: ver `Senal`.
      render: (f) => {
        if (!f.precio || f.precio.n === 0) return null;
        const p = f.precio;
        const señales: React.ReactNode[] = [];
        if (p.clavadas > 0)
          señales.push(
            <Senal key="clav" tono="gris">
              {tx("{{v0}} idénticas", { v0: number(p.clavadas) })}
            </Senal>,
          );
        if (p.faltan > 0)
          señales.push(
            <Senal key="pocas" tono="aviso">
              {tx("pocas")}
            </Senal>,
          );
        if (p.provisionales > 0)
          señales.push(
            <Senal key="puja" tono="aviso">
              {tx("+{{v0}} en puja", { v0: number(p.provisionales) })}
            </Senal>,
          );
        if (p.semanasDelMasViejo >= 7)
          señales.push(
            <Senal key="sem" tono="aviso">
              {tx("{{v0}} sem", { v0: number(p.semanasDelMasViejo) })}
            </Senal>,
          );
        return (
          <span className="whitespace-nowrap">
            <span className="tabular-nums text-xs">{number(p.n)}</span>
            {señales.map((s, i) => (
              <span key={i}>
                <span className="px-1 text-[11px] text-[var(--border)]">·</span>
                {s}
              </span>
            ))}
          </span>
        );
      },
    },
    {
      key: "entre",
      header: tx("Entre qué precios"),
      align: "right",
      value: (f) => f.precio?.minimo ?? "",
      sortValue: (f) => f.precio?.minimo ?? -1,
      render: (f) =>
        f.precio?.minimo == null || f.precio.maximo == null ? null : (
          <span className="whitespace-nowrap text-xs tabular-nums text-[var(--muted)]">
            {money(f.precio.minimo, moneda)} – {money(f.precio.maximo, moneda)}
          </span>
        ),
    },
    {
      key: "serie",
      header: tx("Cómo se movió"),
      align: "left",
      value: (f) => f.precio?.serie.length ?? 0,
      render: (f) => (f.precio ? <Chispa valores={f.precio.serie} /> : null),
    },
    {
      key: "coste",
      header: tx("Costo hasta ahora"),
      align: "right",
      value: (f) => f.balance?.totalCost ?? "",
      render: (f) => (
        <span className="tabular-nums">
          {f.balance ? money(f.balance.totalCost, moneda) : "—"}
        </span>
      ),
    },
    {
      key: "neto",
      header: tx("Entraría en caja"),
      align: "right",
      value: (f) => f.simulacion?.neto ?? "",
      sortValue: (f) => f.simulacion?.neto ?? -1,
      render: (f) =>
        f.simulacion == null ? (
          <span className="text-[var(--muted)]">—</span>
        ) : (
          <span className="whitespace-nowrap">
            <span className="tabular-nums">
              {money(f.simulacion.neto, moneda)}
            </span>
            <span className="block text-[10px] text-[var(--warn)]">
              {tx("comisión")} {decimal((f.agentPct ?? 0) * 100, 2)}%
            </span>
          </span>
        ),
    },
    {
      key: "saldo",
      header: tx("Saldo"),
      align: "right",
      value: (f) => f.simulacion?.saldo ?? "",
      sortValue: (f) => f.simulacion?.saldo ?? -Infinity,
      render: (f) =>
        f.simulacion == null ? (
          <span className="whitespace-nowrap text-xs text-[var(--muted)]">
            {f.precio?.media == null
              ? tx("sin precio")
              : tx("sin fecha de llegada")}
          </span>
        ) : (
          <span className="whitespace-nowrap">
            <span
              className={clsx(
                "tabular-nums",
                f.simulacion.saldo >= 0
                  ? "text-[var(--positive)]"
                  : "text-[var(--danger)]",
              )}
            >
              {money(f.simulacion.saldo, moneda)}
            </span>
            <span className="block text-[10px] text-[var(--muted)]">
              {f.simulacion.roiPct == null
                ? ""
                : `${decimal(f.simulacion.roiPct, 2)}%`}
            </span>
          </span>
        ),
    },
    // LA ÚLTIMA COLUMNA LLEVA UN DATO, no sólo el botón. Con la cabecera vacía
    // y un `value` de relleno, el CSV se llevaba una columna sin nombre llena
    // de ceros. El precio de equilibrio (antes «de no perder», renombrado
    // el 2026-11-21) es justo lo que falta al lado del
    // precio comparable: lo que habría que pedir para no perder dinero.
    {
      key: "equilibrio",
      header: tx("Precio de equilibrio"),
      headerTitle: explicacionDelEquilibrio(),
      align: "right",
      value: (f) => f.simulacion?.precioDeEquilibrio ?? "",
      sortValue: (f) => f.simulacion?.precioDeEquilibrio ?? -1,
      render: (f) => (
        <span className="flex items-center justify-end gap-2 whitespace-nowrap">
          {f.simulacion?.precioDeEquilibrio != null && (
            <span
              className={clsx(
                "tabular-nums text-xs",
                f.precio?.media != null &&
                  f.precio.media >= f.simulacion.precioDeEquilibrio
                  ? "text-[var(--positive)]"
                  : "text-[var(--muted)]",
              )}
            >
              {money(f.simulacion.precioDeEquilibrio, moneda)}
            </span>
          )}
          {f.balance && (
            <button
              type="button"
              onClick={() => onSimular(f.id, f.precio?.media ?? null)}
              className="rounded-md border border-[var(--border)] px-2 py-1 text-xs text-[var(--muted)] hover:text-[var(--text)]"
            >
              {tx("simular")}
            </button>
          )}
        </span>
      ),
    },
  ];

  return (
    <Panel
      title={tx("Lo que valdría vender hoy")}
      meta={
        <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span>
            {tx(
              "el precio es lo que ha costado gente parecida, no una tasación",
            )}
          </span>
        </span>
      }
      ayuda={tx(
        "Por cada jugador de tu plantilla: lo que ha costado gente parecida a él, lo que llevas gastado en él, y lo que dejaría venderlo a ese precio con la comisión ya quitada. El precio sale del fondo del mercado y no cuesta ninguna consulta a Hattrick.",
      )}
    >
      {cargando ? (
        <Empty>{tx("Cargando…")}</Empty>
      ) : (
        <>
          {clases.data && (
            <div className="px-4 pt-3">
              <FiltroDeClases
                id="transferencias-filtro"
                datos={clases.data}
                valor={filtroDeClases}
                onChange={setFiltroDeClases}
                mostrados={filas.length}
                total={todos.length}
              />
            </div>
          )}
          <div className="grid gap-3 px-4 py-3 sm:grid-cols-2 xl:grid-cols-4 [&>*]:min-w-0">
            <Kpi
              label={tx("Costo hasta ahora")}
              value={money(costeTotal, moneda)}
              hint={tx("de {{v0}} jugadores con precio y fecha", {
                v0: number(conSaldo.length),
              })}
            />
            <Kpi
              label={tx("Entraría en caja")}
              value={money(netoTotal, moneda)}
            />
            <Kpi
              label={tx("Saldo")}
              value={money(saldoTotal, moneda)}
              tone={saldoTotal >= 0 ? "positive" : "danger"}
            />
            <Kpi
              label={tx("Fuera de la cuenta")}
              value={number(filas.length - conSaldo.length)}
              hint={tx("sin ventas parecidas o sin fecha de llegada")}
            />
          </div>
          <div className="px-4 pb-3">
            <DataTable
              rows={filas}
              columns={columnas}
              rowKey={(f) => f.id}
              initialSort="saldo"
              emptyMessage={tx(
                "Sin jugadores comprados o ascendidos en la plantilla de hoy.",
              )}
            />
          </div>
        </>
      )}
    </Panel>
  );
}

/** Qué dejaría vender HOY a alguien que sigue en el club.
 *
 *  2026-10-03, pedido por un usuario. El resto de esta pantalla mira hacia
 *  atrás --lo comprado y lo vendido-- y esta pestaña mira hacia delante con
 *  un precio que pone uno mismo. La cuenta es la de siempre, la de
 *  `simularVenta`, con los MISMOS gastos que el libro de transferencias le
 *  atribuye a ese jugador: lo que costó, los sueldos que se le han pagado y
 *  los intentos de venta.
 *
 *  EL PRECIO YA NO SALE DE LA NADA (2026-10-27). Decía aquí que «esta pantalla
 *  no sabe lo que vale nadie en el mercado, y fingir que sí lo sabe sería
 *  inventarse la mitad de la respuesta», y era verdad mientras no hubiera de
 *  dónde sacarlo. Ahora la tabla de arriba trae lo que ha costado gente
 *  parecida y el botón «simular» rellena este precio con eso. Sigue sin ser
 *  una tasación del jugador --es lo que pagaron por OTROS-- y se puede
 *  cambiar a mano, que es lo que lo mantiene honesto.
 */
function SimulacionDePlantilla({
  jugadores,
  currency,
  seleccionado,
  onElegir,
  precio,
  onPrecio,
}: {
  jugadores: PlayerBalanceRow[];
  currency: string;
  seleccionado: number | null;
  onElegir: (htPlayerId: number | null) => void;
  precio: string;
  onPrecio: (valor: string) => void;
}) {
  const fila = jugadores.find((p) => p.htPlayerId === seleccionado) ?? null;
  const gastos = fila?.totalCost ?? 0;
  const agentPct = fila?.agentPctIfSoldNow ?? null;
  const pedido = Number(precio.replace(/[^\d]/g, ""));
  // Sin precio escrito no se enseña ninguna venta. Con cero por defecto salía
  // «saldo −3.833.432, ROI −100 %» nada más abrir la ficha de alguien, que es
  // verdad --regalarlo cuesta todo lo que llevas puesto-- pero parece un
  // veredicto sobre el jugador y no lo es: es que nadie ha puesto precio.
  const hayPrecio = precio.trim() !== "" && Number.isFinite(pedido);
  const simulacion =
    fila && agentPct != null
      ? simularVenta({
          precio: Number.isFinite(pedido) ? pedido : 0,
          agentPct,
          gastos,
          resaleBonusShare: fila.resaleBonusShare,
        })
      : null;
  // El precio para un ROI elegido (2026-12-31, pedido del usuario). Empieza
  // en 30 cada vez que se abre la pantalla.
  const [roiTexto, setRoiTexto] = useState("30");
  const [avisoDeRoi, setAvisoDeRoi] = useState(false);
  const roiPedido = leerRoi(roiTexto);
  const hayRoi = agentPct != null && agentPct < 1 && gastos > 0;
  const precioDelRoi =
    fila && agentPct != null && roiPedido != null
      ? precioParaRoi({
          roiPct: roiPedido,
          agentPct,
          gastos,
          resaleBonusShare: fila.resaleBonusShare,
        })
      : null;
  // Lo de llegada, con la misma regla que el servidor: el canterano cuesta su
  // ascenso y el comprado su compra. Al canterano el servidor le pone el
  // ascenso también como precio de compra, y sumar los dos lo contaba doble:
  // «4.000 de llegada» para un ascenso de 2.000 (2026-12-07, Ireneo).
  const invertido = fila?.isAcademyGraduate
    ? fila.promotionCost
    : (fila?.purchasePrice ?? 0);

  return (
    <div className="space-y-4">
      <Panel
        title={tx("Simulador de venta")}
        meta={tx("una venta que todavía no existe, al precio que tú pongas")}
        ayuda={tx(
          "Coge a alguien que sigue en tu plantilla, ponle un precio y mira qué dejaría: la comisión, lo que entra en caja y el ROI sobre lo que ya llevas gastado en él. Es la misma cuenta que hace el libro de transferencias con una venta de verdad; lo único inventado es el precio, que lo pones tú.",
        )}
      >
        <div className="flex flex-wrap items-end gap-4 px-4 py-3">
          <label className="flex flex-col gap-1 text-sm">
            <span className="text-xs text-[var(--muted)]">{tx("Jugador")}</span>
            <select
              value={seleccionado ?? ""}
              onChange={(e) =>
                onElegir(e.target.value ? Number(e.target.value) : null)
              }
              className="rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-sm"
            >
              <option value="">{tx("Elige un jugador")}</option>
              {jugadores
                .slice()
                .sort((a, b) => a.name.localeCompare(b.name))
                .map((p) => (
                  <option key={p.htPlayerId} value={p.htPlayerId}>
                    {p.name}
                  </option>
                ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span className="text-xs text-[var(--muted)]">
              {tx("Precio de venta")} ({currency})
            </span>
            <input
              inputMode="numeric"
              value={precio}
              onChange={(e) => onPrecio(e.target.value)}
              placeholder={tx("escribe un precio")}
              className="w-44 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-sm"
            />
          </label>
          {simulacion?.precioDeEquilibrio != null && (
            <button
              type="button"
              onClick={() =>
                onPrecio(String(simulacion.precioDeEquilibrio ?? ""))
              }
              className="rounded-md border border-[var(--border)] px-2 py-1.5 text-xs text-[var(--muted)] hover:text-[var(--text)]"
            >
              <span title={explicacionDelEquilibrio()}>
                {tx("poner el precio de equilibrio")}
              </span>
              : {money(simulacion.precioDeEquilibrio, currency)}
            </button>
          )}
          {hayRoi && (
            <div className="flex flex-wrap items-end gap-2">
              <label className="flex flex-col gap-1 text-sm">
                <span className="text-xs text-[var(--muted)]">
                  {tx("ROI")} (%)
                </span>
                <input
                  inputMode="decimal"
                  maxLength={6}
                  value={roiTexto}
                  onChange={(e) => {
                    setRoiTexto(e.target.value);
                    setAvisoDeRoi(false);
                  }}
                  aria-invalid={avisoDeRoi}
                  aria-describedby="aviso-de-roi"
                  className="w-20 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-sm"
                />
              </label>
              <button
                type="button"
                onClick={() => {
                  if (precioDelRoi == null) setAvisoDeRoi(true);
                  else onPrecio(String(precioDelRoi));
                }}
                className="rounded-md border border-[var(--border)] px-2 py-1.5 text-xs text-[var(--muted)] hover:text-[var(--text)]"
              >
                {roiPedido == null || precioDelRoi == null
                  ? tx("poner el precio para ese ROI")
                  : `${tx("poner el precio para alcanzar {{v0}}% de ROI", { v0: metric(roiPedido) })}: ${money(precioDelRoi, currency)}`}
              </button>
              <span
                id="aviso-de-roi"
                aria-live="polite"
                className="text-xs text-[var(--danger)]"
              >
                {avisoDeRoi ? tx("Escribe un porcentaje de 0 o más.") : ""}
              </span>
            </div>
          )}
        </div>
        {fila == null && (
          <Empty>
            {jugadores.length === 0
              ? tx(
                  "Sin jugadores comprados o ascendidos en la plantilla de hoy.",
                )
              : tx("Elige un jugador para simular su venta.")}
          </Empty>
        )}
      </Panel>

      {fila && agentPct == null && (
        <Note>
          {tx(
            "De este jugador no se sabe cuándo llegó, y la comisión del agente se cuenta por días en el club: sin esa fecha no hay simulación posible.",
          )}
        </Note>
      )}

      {fila && simulacion && agentPct != null && (
        <>
          {/* Su nombre, y enlazado: «todo lo enlazable se enlaza». El
              desplegable sirve para elegir, no para ir a su ficha, y desde
              aquí se quiere lo segundo tanto como lo primero (2026-10-04,
              pedido del usuario). */}
          <h2 className="text-sm font-semibold">
            <PlayerLink htPlayerId={fila.htPlayerId} name={fila.name} />
            <span className="font-normal text-[var(--muted)]">
              {fila.isAcademyGraduate
                ? ` · ${tx("Canterano")}`
                : fila.purchasedAt
                  ? ` · ${tx("comprado")} ${date(fila.purchasedAt)}`
                  : ""}
            </span>
          </h2>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5 [&>*]:min-w-0">
            <Kpi
              label={tx("Lo que llevas gastado")}
              value={money(gastos, currency)}
              hint={`${money(invertido, currency)} ${tx("de llegada")} · ${money(fila.salaryTotal, currency)} ${tx("de sueldos")} · ${money(fila.listingCost, currency)} ${tx("de intentos")}${fila.selfTransferCost > 0 ? ` · ${money(fila.selfTransferCost, currency)} ${tx("de autotraspasos")}` : ""}`}
            />
            {!hayPrecio && (
              <div className="rounded-lg border border-dashed border-[var(--border)] p-4 text-xs text-[var(--muted)] sm:col-span-2 lg:col-span-4">
                {tx(
                  "Escribe arriba un precio de venta y aquí saldrá la comisión, lo que entra en caja, el saldo y el ROI.",
                )}
              </div>
            )}
            {hayPrecio && (
              <>
                <Kpi
                  label={tx("Comisión")}
                  value={`${decimal(agentPct * 100, 2)}%`}
                  hint={
                    fila.isAcademyGraduate
                      ? tx("canterano en su primera venta: 5% plano")
                      : tx(
                          "tabla del agente por sus días en el club, más el 5%",
                        )
                  }
                />
                <Kpi
                  label={tx("Entraría en caja")}
                  value={money(simulacion.neto, currency)}
                />
                <Kpi
                  label={tx("Saldo")}
                  value={money(simulacion.saldo, currency)}
                  tone={simulacion.saldo >= 0 ? "positive" : "danger"}
                />
                <Kpi
                  label={tx("ROI")}
                  value={
                    simulacion.roiPct == null
                      ? "?"
                      : `${decimal(simulacion.roiPct, 2)}%`
                  }
                  tone={
                    simulacion.roiPct != null && simulacion.roiPct >= 0
                      ? "positive"
                      : "danger"
                  }
                  ayuda={tx(
                    "Lo que entra en caja es el precio menos la comisión del agente. El costo es la compra, más los sueldos, más los intentos de venta. El ROI es lo que entra en caja, menos el costo, más la reventa, dividido entre el costo y multiplicado por 100.",
                  )}
                />
              </>
            )}
          </div>

          {fila.salarySource !== "observado" && (
            <Note>
              {fila.salarySource === "estimado"
                ? tx(
                    "Los sueldos de este jugador están calculados, no medidos: su etapa empezó antes de que Hattrick Lens lo viera cobrar. El gasto es aproximado y el ROI también.",
                  )
                : tx(
                    "De este jugador no se guardó ningún sueldo, así que el gasto sale más bajo de lo que fue y el ROI, mejor de lo que es.",
                  )}
            </Note>
          )}
        </>
      )}
    </div>
  );
}

// Interruptor coqueto reutilizado por los 2 toggles compartidos (pedido
// explícitamente 2026-08-04/05), antes duplicado inline en cada sección.
function ToggleSwitch({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={onChange}
      className="flex items-center gap-2 text-xs text-[var(--muted)]"
    >
      {label}
      <span
        className={
          "relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors " +
          (checked
            ? "bg-[var(--accent)]"
            : "bg-[var(--surface-2)] border border-[var(--border)]")
        }
      >
        <span
          className={
            "inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow transition-transform " +
            (checked ? "translate-x-[18px]" : "translate-x-1")
          }
        />
      </span>
    </button>
  );
}

/**
 * Cascada (waterfall): cada categoría flota desde el total acumulado hasta
 * ahora, verde si suma y rojo si resta, terminando en un "Subtotal" gris que
 * cierra en el total real, mismo total en las cuatro cascadas de esta
 * pantalla, solo repartido de una forma distinta cada vez. Un gauge/tanque
 * no sirve aquí: representa un solo ratio contra un límite, no una
 * comparación de varias categorías con signo.
 */
type WaterfallDatum = [
  category: number,
  start: number,
  end: number,
  value: number,
];

function waterfallBarRenderer(
  color: string,
  apagada: (category: number) => boolean = () => false,
): CustomSeriesRenderItem {
  return (_params, api) => {
    const category = Number(api.value(0));
    const start = Number(api.value(1));
    const end = Number(api.value(2));
    const startPoint = api.coord([category, start]);
    const endPoint = api.coord([category, end]);
    const categorySize = api.size?.([1, 0]);
    const categoryWidth = Array.isArray(categorySize)
      ? (categorySize[0] ?? 40)
      : 40;
    const startX = startPoint[0] ?? 0;
    const startY = startPoint[1] ?? 0;
    const endY = endPoint[1] ?? 0;
    const width = Math.max(4, categoryWidth * 0.58);
    const height = Math.max(1, Math.abs(startY - endY));

    return {
      type: "rect",
      shape: {
        x: startX - width / 2,
        y: Math.min(startY, endY),
        width,
        height,
      },
      // La barra que no es la del filtro, en gris claro: se sigue viendo
      // todo el reparto, pero queda claro cuál está mandando.
      style: { fill: color, opacity: apagada(category) ? 0.25 : 1 },
      emphasis: { style: { opacity: 0.82 } },
      transition: ["shape"],
    };
  };
}

function buildWaterfallOption(
  entries: [string, number][],
  currency: string,
  isDark: boolean,
  forceAllLabels = false,
  filtro?: FiltroDelPanel,
): EChartsOption {
  const colors = CHART_COLORS[isDark ? "dark" : "light"];
  const labels: string[] = [];
  const gains: WaterfallDatum[] = [];
  const losses: WaterfallDatum[] = [];
  const subtotals: WaterfallDatum[] = [];

  let running = 0;
  for (const [label, value] of entries) {
    const category = labels.length;
    const next = running + value;
    labels.push(label);
    if (value >= 0) {
      gains.push([category, running, next, value]);
    } else {
      losses.push([category, running, next, value]);
    }
    running = next;
  }
  labels.push("Subtotal");
  subtotals.push([labels.length - 1, 0, running, running]);
  const seleccion = filtro?.seleccion ?? null;
  const apagada = (category: number) =>
    seleccion != null && labels[category] !== seleccion;

  return {
    // Pedido explícitamente 2026-08-04: ningún eje de las cascadas va en
    // diagonal, aunque las etiquetas sean largas ("Temporada 83", "2:00 a
    // 4:00 p.m."). `forceAllLabels` fuerza `interval: 0` SOLO donde hace
    // falta (pocas categorías fijas, como "De la compra a la venta", ahí
    // ECharts se comía "Sueldos" al decidir que no cabía); con muchas
    // categorías (temporadas, horas) `interval: 0` las amontona ilegibles,
    // así que esas dejan el auto-hide de ECharts tal cual.
    xAxis: {
      type: "category",
      data: labels,
      axisLabel: {
        rotate: 0,
        interval: forceAllLabels ? 0 : "auto",
        // Que «16» y «Subtotal» no se monten una encima de la otra.
        hideOverlap: !forceAllLabels,
        fontSize: 11,
      },
    },
    yAxis: [
      {
        type: "value",
        name: currency,
        axisLabel: { formatter: (value: number) => number(value) },
      },
      // El eje de la columna invisible del clic: 0 a 1, sin dibujar.
      { type: "value", min: 0, max: 1, show: false },
    ],
    legend: {
      data: [tx("Ganancia"), tx("Pérdida"), tx("Subtotal")],
      bottom: 0,
    },
    tooltip: {
      trigger: "axis",
      formatter: (params) => {
        const p = Array.isArray(params) ? params[0] : params;
        const values = p?.value as WaterfallDatum | undefined;
        const category = values?.[0] ?? 0;
        const value = values?.[3] ?? 0;
        const pista =
          filtro && labels[category] !== "Subtotal"
            ? `<br/><span style="opacity:.6">${PISTA_DE_FILTRO}</span>`
            : "";
        return `${labels[category] ?? ""}<br/>${money(value, currency)}${pista}`;
      },
    },
    series: [
      {
        name: tx("Ganancia"),
        type: "custom",
        // Un series `custom` dibuja sus barras a mano en `renderItem`, así
        // que ECharts no tiene de dónde sacar el color del ícono de la
        // leyenda, sin `itemStyle.color` aquí, cae al azul/verde/naranja
        // de su paleta por defecto, distinto del rojo/verde/gris real de
        // las barras (justo el bug reportado: "los colores están
        // diferentes a los de los labels").
        itemStyle: { color: colors.positive },
        // El eje tiene que ver las DOS puntas de cada barra (de dónde sale y
        // a dónde llega): sin esto sólo miraba la salida y la última barra
        // --o un subtotal negativo-- se salía por debajo de la gráfica.
        encode: { x: 0, y: [1, 2] },
        renderItem: waterfallBarRenderer(colors.positive, apagada),
        data: gains,
      },
      {
        name: tx("Pérdida"),
        type: "custom",
        itemStyle: { color: colors.danger },
        encode: { x: 0, y: [1, 2] },
        renderItem: waterfallBarRenderer(colors.danger, apagada),
        data: losses,
      },
      {
        name: tx("Subtotal"),
        type: "custom",
        itemStyle: { color: colors.muted },
        encode: { x: 0, y: [1, 2] },
        renderItem: waterfallBarRenderer(colors.muted, apagada),
        data: subtotals,
      },
      // LA COLUMNA DEL CLIC (2026-11-28). Las barras de la cascada se dibujan
      // a mano y no avisan cuando se tocan; esta columna transparente, de
      // arriba abajo en cada categoría, sí. De paso, una barra finita --una
      // semana con poco saldo-- se toca igual de fácil que una grande.
      ...(filtro
        ? [
            {
              type: "bar" as const,
              yAxisIndex: 1,
              barWidth: "100%",
              barGap: "-100%",
              data: labels.map((etiqueta) => (etiqueta === "Subtotal" ? 0 : 1)),
              itemStyle: { color: "rgba(0,0,0,0)" },
              emphasis: { disabled: true },
              tooltip: { show: false },
              z: 10,
            },
          ]
        : []),
    ],
  };
}

function WaterfallPanel({
  title,
  meta,
  ayuda,
  ariaLabel,
  entries,
  currency,
  isDark,
  forceAllLabels = false,
  filtro,
}: {
  title: string;
  meta: string;
  ayuda?: string;
  ariaLabel: string;
  entries: [string, number][];
  currency: string;
  isDark: boolean;
  forceAllLabels?: boolean;
  /** Si se pasa, tocar una barra filtra la página por ella. */
  filtro?: FiltroDelPanel;
}) {
  if (entries.length === 0) return null;
  return (
    <Panel title={title} ayuda={ayuda} meta={meta}>
      <Chart
        ariaLabel={ariaLabel}
        option={buildWaterfallOption(
          entries,
          currency,
          isDark,
          forceAllLabels,
          filtro,
        )}
        height={280}
        onEvents={
          filtro
            ? {
                click: (...args: unknown[]) => {
                  // El clic llega de la columna invisible (ver
                  // `buildWaterfallOption`), que trae el nombre de su
                  // categoría.
                  const nombre = (args[0] as { name?: string })?.name;
                  if (nombre && entries.some(([e]) => e === nombre))
                    filtro.onToca(nombre);
                },
              }
            : undefined
        }
      />
    </Panel>
  );
}

/**
 * Barras horizontales, mismo lenguaje visual que la cascada (verde/rojo por
 * signo, mismo tooltip, mismo eje de moneda) pero sin el efecto de flotar
 * desde un acumulado: para "Entrenamiento" y "Habilidad más alta" el orden
 * de las categorías no tiene un antes/después real, así que apilarlas en
 * cascada sugería una secuencia que no existe. Pedido explícitamente.
 */
function buildHorizontalBarOption(
  entries: [string, number][],
  currency: string,
  isDark: boolean,
  filtro?: FiltroDelPanel,
): EChartsOption {
  const colors = CHART_COLORS[isDark ? "dark" : "light"];
  const sorted = [...entries].sort((a, b) => a[1] - b[1]);
  const labels = sorted.map(([label]) => label);
  const values = sorted.map(([, value]) => value);
  return {
    xAxis: {
      type: "value",
      name: currency,
      axisLabel: { formatter: (value: number) => compactNumber(value) },
    },
    yAxis: { type: "category", data: labels, axisLabel: { fontSize: 11 } },
    // Arriba, sitio para los iconos (descargar, zoom) sin que pisen la barra
    // más larga; a la derecha, para el nombre de la moneda; y las etiquetas
    // de la izquierda, enteras.
    grid: { left: 8, right: 44, top: 36, bottom: 8, containLabel: true },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (params) => {
        const p = Array.isArray(params) ? params[0] : params;
        const idx = p?.dataIndex ?? 0;
        const pista = filtro
          ? `<br/><span style="opacity:.6">${PISTA_DE_FILTRO}</span>`
          : "";
        return `${labels[idx] ?? ""}<br/>${money(values[idx] ?? 0, currency)}${pista}`;
      },
    },
    series: [
      {
        type: "bar",
        data: values.map((value, i) => ({
          value,
          itemStyle: {
            opacity:
              filtro?.seleccion != null && labels[i] !== filtro.seleccion
                ? 0.25
                : 1,
          },
        })),
        itemStyle: {
          color: (params) =>
            (params.value as number) >= 0 ? colors.positive : colors.danger,
        },
      },
    ],
  };
}

function HorizontalBarPanel({
  title,
  meta,
  ayuda,
  ariaLabel,
  entries,
  currency,
  isDark,
  filtro,
}: {
  title: string;
  meta: string;
  ayuda?: string;
  ariaLabel: string;
  entries: [string, number][];
  currency: string;
  isDark: boolean;
  /** Si se pasa, tocar una barra filtra la página por ella. */
  filtro?: FiltroDelPanel;
}) {
  if (entries.length === 0) return null;
  return (
    <Panel title={title} ayuda={ayuda} meta={meta}>
      <Chart
        ariaLabel={ariaLabel}
        option={buildHorizontalBarOption(entries, currency, isDark, filtro)}
        height={Math.max(180, entries.length * 34 + 60)}
        onEvents={
          filtro
            ? {
                click: (...args: unknown[]) => {
                  const nombre = (args[0] as { name?: string })?.name;
                  if (nombre) filtro.onToca(nombre);
                },
              }
            : undefined
        }
      />
    </Panel>
  );
}

/**
 * Saldo neto por jugador. HL-161.
 *
 * Precio de compra + salario acumulado semana a semana + coste de cada
 * intento de venta, contra el precio real de venta menos la comisión del
 * agente, más la parte que le toca de cualquier reventa futura de origen
 * desconocido. Nunca se usa una valoración de mercado hipotética para un
 * jugador que sigue sin venderse: para eso está la pestaña de Transferencias.
 */

/** Los siete entrenamientos que Hattrick deja elegir hoy, con su nombre. Los
 *  obsoletos (0 y 1) no se ofrecen: nadie los entrena ya. */
const ENTRENAMIENTOS: [number, string][] = [
  [2, terminoOficial("entrenamientos", "2", "Balón parado")],
  [3, terminoOficial("entrenamientos", "3", "Defensa")],
  [4, terminoOficial("entrenamientos", "4", "Anotación")],
  [5, terminoOficial("entrenamientos", "5", "Lateral")],
  [6, terminoOficial("entrenamientos", "6", "Anotación y balón parado")],
  [7, terminoOficial("entrenamientos", "7", "Pases")],
  [8, terminoOficial("entrenamientos", "8", "Jugadas")],
  [9, terminoOficial("entrenamientos", "9", "Portería")],
  [
    10,
    terminoOficial(
      "entrenamientos",
      "10",
      "Pases (defensas y centrocampistas)",
    ),
  ],
  [
    11,
    terminoOficial(
      "entrenamientos",
      "11",
      "Defensa (porteros, defensas y centrocampistas)",
    ),
  ],
  [
    12,
    terminoOficial("entrenamientos", "12", "Lateral (extremos y delanteros)"),
  ],
];

const HABILIDADES: [string, string][] = [
  ["keeper", terminoOficial("habilidades", "keeper", "Portería")],
  ["defending", terminoOficial("habilidades", "defending", "Defensa")],
  ["playmaking", terminoOficial("habilidades", "playmaking", "Jugadas")],
  ["winger", terminoOficial("habilidades", "winger", "Lateral")],
  ["passing", terminoOficial("habilidades", "passing", "Pases")],
  ["scoring", terminoOficial("habilidades", "scoring", "Anotación")],
  ["set_pieces", terminoOficial("habilidades", "set_pieces", "Balón parado")],
];

/** Atribuir a mano lo que Hattrick ya no da de un ex-jugador, o sacar esa
 *  etapa de las cuentas. Solo rellena huecos: si el dato real aparece algún
 *  día, gana el real. */
function EditarEtapa({
  fila,
  onCerrar,
  onGuardado,
}: {
  fila: PlayerBalanceRow;
  onCerrar: () => void;
  onGuardado: () => void;
}) {
  const [entrenamiento, setEntrenamiento] = useState<string>("");
  const [habilidad, setHabilidad] = useState<string>("");
  const [anios, setAnios] = useState<string>("");
  const [dias, setDias] = useState<string>("");
  const [excluida, setExcluida] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const guardar = useMutation({
    mutationFn: () =>
      api.editStint(TEAM_ID, fila.stintId as number, {
        ...(entrenamiento ? { training_type: Number(entrenamiento) } : {}),
        ...(habilidad ? { top_skill: habilidad } : {}),
        ...(anios ? { age_years: Number(anios) } : {}),
        ...(dias ? { age_days: Number(dias) } : {}),
        excluded: excluida,
      }),
    onSuccess: () => {
      onGuardado();
      onCerrar();
    },
    onError: (reason) => setError(errorMessage(reason)),
  });

  // Escape, foco que entra, Tab que da la vuelta y foco que se devuelve al
  // cerrar. Sin esto el diálogo sólo se podía cerrar con el ratón.
  const caja = useDialogoModal<HTMLDivElement>(onCerrar);

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4"
      onClick={onCerrar}
    >
      <div
        ref={caja}
        className="w-full max-w-md rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={tx("Editar {{v0}}", { v0: fila.name })}
        tabIndex={-1}
      >
        <h2 className="text-base font-semibold">{fila.name}</h2>
        <p className="mt-1 text-xs text-[var(--muted)]">
          {tx("Salió el")} {date(fila.soldAt)}
          {tx(
            ". Lo que escribas aquí solo rellena lo que está en «?»; si Hattrick devuelve el dato de verdad, manda el suyo.",
          )}
        </p>

        <div className="mt-4 space-y-3 text-sm">
          <label className="block">
            <span className="text-xs text-[var(--muted)]">
              {tx("Entrenamiento al salir")}
            </span>
            <select
              value={entrenamiento}
              onChange={(e) => setEntrenamiento(e.target.value)}
              className="mt-1 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
            >
              <option value="">{tx("Sin atribuir")}</option>
              {ENTRENAMIENTOS.map(([id, nombre]) => (
                <option key={id} value={id}>
                  {nombre}
                </option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="text-xs text-[var(--muted)]">
              {tx("Habilidad más alta")}
            </span>
            <select
              value={habilidad}
              onChange={(e) => setHabilidad(e.target.value)}
              className="mt-1 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
            >
              <option value="">{tx("Sin atribuir")}</option>
              {HABILIDADES.map(([clave, nombre]) => (
                <option key={clave} value={clave}>
                  {nombre}
                </option>
              ))}
            </select>
          </label>

          <div className="flex gap-3">
            <label className="flex-1">
              <span className="text-xs text-[var(--muted)]">
                {tx("Edad (años)")}
              </span>
              <input
                type="number"
                min={15}
                max={50}
                value={anios}
                onChange={(e) => setAnios(e.target.value)}
                className="mt-1 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
              />
            </label>
            <label className="flex-1">
              <span className="text-xs text-[var(--muted)]">{tx("Días")}</span>
              <input
                type="number"
                min={0}
                max={111}
                value={dias}
                onChange={(e) => setDias(e.target.value)}
                className="mt-1 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
              />
            </label>
          </div>

          <label className="flex items-start gap-2 rounded-md border border-[var(--border)] p-3">
            <input
              type="checkbox"
              checked={excluida}
              onChange={(e) => setExcluida(e.target.checked)}
              className="mt-0.5"
            />
            <span className="text-xs">
              <b>{tx("Sacar de los cálculos.")}</b>{" "}
              {tx(
                "Esta etapa deja de contar en los totales, los desgloses y el ROI. Sigue estando en Hattrick; solo desaparece de estas cuentas.",
              )}
            </span>
          </label>

          {error && <p className="text-xs text-[var(--warning)]">{error}</p>}
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            onClick={onCerrar}
            className="rounded-md border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--muted)]"
          >
            {tx("Cancelar")}
          </button>
          <button
            onClick={() => guardar.mutate()}
            disabled={guardar.isPending}
            className="rounded-md bg-[var(--accent)] px-3 py-1.5 text-xs font-medium text-white disabled:opacity-60"
          >
            {guardar.isPending ? tx("Guardando…") : tx("Guardar")}
          </button>
        </div>
      </div>
    </div>
  );
}

export function PlayerBalancePage() {
  const { data, isLoading, isError, error } = usePlayerBalance();
  const navigate = useNavigate();
  const isDark = useIsDarkTheme();
  // La ficha de un jugador de hoy enlaza aquí con `?simular=<id>`: se abre
  // directamente en «Simulador de venta» y con él elegido, que es lo que pidió
  // el usuario (dos puertas, una sola pantalla).
  const [searchParams] = useSearchParams();
  const simularParam = searchParams.get("simular");
  // `?seccion=plantilla` es la puerta desde Economía / Valor de Plantilla
  // (2026-11-14): aterrizar en «Resumen» obligaba a buscar la pestaña.
  const [section, setSection] = useState<SectionKey>(
    simularParam || searchParams.get("seccion") === "simulador"
      ? "simulador"
      : searchParams.get("seccion") === "plantilla"
        ? "plantilla"
        : "resumen",
  );
  // Las dos pestañas de la plantilla de HOY: ni temporadas ni filtros del
  // libro, que son de ventas ya hechas.
  const deLaPlantillaDeHoy = section === "plantilla" || section === "simulador";
  const [jugadorSimulado, setJugadorSimulado] = useState<number | null>(
    simularParam ? Number(simularParam) : null,
  );
  const [precioSimulado, setPrecioSimulado] = useState("");
  // Para saber quién sigue DE VERDAD en la plantilla. El libro de
  // transferencias tiene etapas abiertas de gente que ya no está --se fue sin
  // que ninguna venta lo contara-- y ésos no son «plantilla actual».
  // Sólo cuando hace falta: la plantilla de hoy es de «Plantilla actual», y
  // esta pantalla ya es la más cara de la aplicación.
  const squad = useSquad(undefined, undefined, {
    enabled: deLaPlantillaDeHoy,
  });
  // Lo que ha costado gente parecida a cada uno. En plural y por la misma
  // razón que la plantilla: sólo lo mira esta pestaña. No gasta cuota de
  // Hattrick --sale del fondo del mercado-- pero sí una consulta a la base.
  const precios = usePreciosComparables({ enabled: section === "plantilla" });
  // La caja, para el «veces la caja» del valor de la plantilla. Sin series de
  // tiempo, que es lo caro, y sólo con la pestaña abierta.
  const economia = useEconomy(8, false, section === "plantilla");

  // Los de «Plantilla actual»: etapa abierta Y presentes hoy en el roster.
  // Las dos condiciones hacen falta. Sólo con la etapa abierta se colaban
  // siete fantasmas --gente que se fue sin que ninguna venta lo contara-- y
  // sólo con el roster no habría de dónde sacar lo que costaron. Sin filtro
  // de temporada a propósito: aquí no se mira ninguna temporada pasada, se
  // mira a quien está hoy.
  const jugadoresDeHoy = useMemo(() => {
    const enPlantilla = new Set(
      (squad.data?.players ?? []).map((p) => p.htPlayerId),
    );
    return (data?.players ?? []).filter(
      (p) => !p.isSold && enPlantilla.has(p.htPlayerId),
    );
  }, [data, squad.data]);
  const [seasonFilter, setSeasonFilter] = useState<string>("all");
  const [dotSort, setDotSort] = useState<DotSortKey>("date");
  // Solo para el contador de la pestaña; react-query comparte la respuesta
  // con la sección, así que no cuesta una segunda petición.
  //
  // Y no se pide si la pestaña está apagada (2026-10-03): «Intentos de
  // transferencias» lleva escondido desde septiembre y la petición seguía
  // saliendo en cada visita a Transferencias, 164 ms y 35 kB para un
  // contador que nadie ve.
  const intentos = useConsulta({
    queryKey: ["transfer-attempts", TEAM_ID],
    queryFn: () => api.transferAttempts(TEAM_ID),
    enabled: INTENTOS_DE_TRANSFERENCIA_VISIBLES,
  });
  // Filtros compartidos (pedido explícitamente 2026-08-05: en un solo lugar,
  // afectando Resumen, Desgloses y Detalle a la vez, en vez de
  // repetidos/independientes por sección). Cuatro controles y cada forma
  // significa UNA cosa: los dos desplegables eligen el valor de una
  // dimensión, la escalera elige qué datos se tienen en cuenta, y el
  // conmutador excluye una categoría de salida.
  const [trainingFilter, setTrainingFilter] = useState<string>("all");
  const [originFilter, setOriginFilter] = useState<
    "all" | "bought" | "academy" | "unknown"
  >("all");
  // De qué material están hechas las cifras. Pedido explícitamente 2026-09-02
  // ("un toggle segment con: Ignorar datos desconocidos o de estimación").
  //
  // 2026-09-04: aquí había ADEMÁS un conmutador «Ignorar datos desconocidos
  // (habilidad entrenada, edad, etc.)». Medido contra los datos reales,
  // seleccionaba EXACTAMENTE las mismas 13 filas que «Sólo lo medido», no
  // parecidas: idénticas, cero diferencia, , porque las únicas ventas con
  // todas las dimensiones son las que se sincronizaron con la aplicación ya
  // en marcha, que son justo las que tienen el sueldo visto. Eran el mismo
  // filtro escrito dos veces y en dos formas distintas, así que se fusionó
  // en el peldaño más estricto de la escalera.
  //
  // Es una ESCALERA: cada peldaño quita una clase de dato más floja que la
  // anterior. Primero se fue por «sin estimaciones», que quitaba las
  // calculadas pero dejaba dentro las ventas cuyo sueldo no se sabe y entra
  // como 0, y eso daba +11,5 M donde el saldo real ronda los -8,8 M, la
  // cifra más engañosa de todas. Quien desconfía de un número calculado
  // desconfía más de un cero mudo, así que se quitan en ese orden.
  //
  // El último peldaño exige TAMBIÉN que la fila no tenga huecos en las
  // dimensiones de los desgloses. Hoy eso no quita ni una fila de más, las
  // 13 coinciden, , pero define el peldaño por lo que promete («nada
  // desconocido») en vez de por una coincidencia de los datos de hoy.
  //
  // «Todo» de salida a propósito: esconder 432 de 567 ventas por defecto
  // contaría una historia más limpia de lo que fue.
  const [materialDelSaldo, setMaterialDelSaldo] = useState<
    "todo" | "sinDesconocidos" | "soloMedido"
  >("todo");
  const [ignoreFired, setIgnoreFired] = useState(false);
  // Los filtros que se ponen tocando una barra o un país. No se guardan: al
  // volver a la página se empieza sin ninguno, para que nadie se encuentre la
  // pantalla filtrada sin saber por qué.
  const [filtrosDeBarra, setFiltrosDeBarra] = useState<FiltroDeBarra[]>([]);
  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data) return <SinDatos />;

  // Sin libro de transferencias esta pantalla no tiene de donde sacar nada, y
  // hasta que alguien pulsa el boton no hay libro. Antes se veia una tabla
  // vacia sin explicacion, que se lee como "la aplicacion no sirve".
  const faltaElLibro =
    data.players.length === 0 &&
    (data.transferNumberSales > 0 || data.transferNumberBuys > 0);

  const soldRows = data.players.filter((r) => r.isSold);
  // Filtro general de temporadas (pedido explícitamente 2026-08-04):
  // "Todas" no toca nada; una temporada real recorta Detalle, el scatter y
  // los desgloses no-temporada a las ventas cerradas esa temporada, mismo
  // criterio que ya usa cada fila (`seasonAtSale`), nunca un cálculo nuevo.
  // "Todas" siempre primero (opción fija, fuera de esta lista) y luego de
  // la temporada más reciente a la más antigua, pedido explícitamente
  // 2026-08-08; "Temporada desconocida" se queda al final igual que antes.
  const seasonOptions = Array.from(
    new Set(soldRows.map((r) => temporadaDe(r))),
  ).sort((a, b) => {
    const [ka, na] = seasonSortKey(a);
    const [kb, nb] = seasonSortKey(b);
    return ka - kb || nb - na;
  });
  const soldRowsInSeason =
    seasonFilter === "all"
      ? soldRows
      : soldRows.filter((r) => temporadaDe(r) === seasonFilter);

  // Filtros compartidos (pedido explícitamente 2026-08-05, confirmado: un
  // solo lugar, no repetidos por sección), Resumen, Desgloses y Detalle
  // parten TODOS del mismo subconjunto filtrado, para que una fila
  // descartada aquí desaparezca de las tres a la vez.
  const trainingOptions = Array.from(
    new Set(soldRowsInSeason.map((r) => entrenamientoDe(r))),
  ).sort();
  // Primero TODO lo que no es el control de Datos. Lo que queda aquí es la
  // base sobre la que se cuenta el aviso: sin esta separación, el «de 567»
  // del texto sería el total ya recortado por el propio control y diría
  // siempre «567 de 567».
  let baseRows = soldRowsInSeason;
  if (trainingFilter !== "all") {
    baseRows = baseRows.filter((r) => entrenamientoDe(r) === trainingFilter);
  }
  if (originFilter === "bought")
    baseRows = baseRows.filter((r) => !r.isAcademyGraduate && !r.originUnknown);
  if (originFilter === "academy")
    baseRows = baseRows.filter((r) => r.isAcademyGraduate);
  if (originFilter === "unknown")
    baseRows = baseRows.filter((r) => r.originUnknown);
  if (ignoreFired) baseRows = baseRows.filter((r) => !r.isDepartureWithoutSale);

  // Nada desconocido en ninguna parte: sueldo visto cobrar con el calendario
  // completo, y sin huecos en las dimensiones que usan los desgloses
  // (entrenamiento, edad, habilidad principal, hora de puja).
  const esMedido = (r: PlayerBalanceRow) =>
    r.salarySource === "observado" &&
    r.salaryKnown &&
    r.derivedTrainingSkill != null &&
    typeof r.ageAtSale === "number" &&
    r.topSkillAtSale != null &&
    r.bidHourAtSale != null;

  let filasSinBarras = baseRows;
  if (materialDelSaldo === "sinDesconocidos")
    // Fuera las ventas cuyo sueldo no se sabe NI se puede calcular: son las
    // que entran con un 0 que no es un 0, y suben el saldo sin avisar.
    filasSinBarras = baseRows.filter((r) => r.salarySource !== "desconocido");
  if (materialDelSaldo === "soloMedido")
    filasSinBarras = baseRows.filter(esMedido);
  // Y encima, lo que se haya tocado en las gráficas. Toda la página parte de
  // aquí (Resumen, Totales, Detalle), salvo cada desglose, que no se filtra
  // por SU propia dimensión: si no, al tocar una barra quedaría sola y no se
  // podría cambiar de idea.
  const filteredRows = aplicarFiltros(filasSinBarras, filtrosDeBarra);
  const filasPara = (dim: DimensionDeFiltro) =>
    aplicarFiltros(
      filasSinBarras,
      filtrosDeBarra.filter((f) => f.dim !== dim),
    );
  const filtroDe = (dim: DimensionDeFiltro): FiltroDelPanel => ({
    seleccion: filtrosDeBarra.find((f) => f.dim === dim)?.valor ?? null,
    onToca: (valor) =>
      setFiltrosDeBarra((antes) => {
        const suyo = antes.find((f) => f.dim === dim);
        const otros = antes.filter((f) => f.dim !== dim);
        // Tocar la misma barra la quita; otra de la misma gráfica la cambia.
        return suyo?.valor === valor ? otros : [...otros, { dim, valor }];
      }),
  });

  // El recuento del aviso, siempre sobre la base y no sobre lo ya recortado.
  const estimadas = baseRows.filter(
    (r) => r.salarySource === "estimado",
  ).length;
  const sinSueldo = baseRows.filter(
    (r) => r.salarySource === "desconocido",
  ).length;

  // Detalle: pedido explícitamente 2026-08-05, solo vendidos o despedidos
  // ("Compras (solo vendidos)"), nunca jugadores que siguen en la
  // plantilla, con o sin filtro de temporada.
  const detalleRows = filteredRows;

  // Los 5 desgloses se calculan siempre aquí, en el cliente, sobre las
  // filas ya filtradas, nunca desde data.bySeason/data.byTrainingType/etc
  // (agregados del backend, cada uno calculado por separado sobre TODAS
  // las ventas).
  // Cada desglose suma SUS filas: las de la página menos su propio filtro.
  const sumaPor = (dim: DimensionDeFiltro): Record<string, number> => {
    const grupos: Record<string, number> = {};
    for (const r of filasPara(dim)) {
      if (r.saldo == null) continue;
      const clave = claveDe(dim, r);
      grupos[clave] = (grupos[clave] ?? 0) + r.saldo;
    }
    return grupos;
  };
  const bySeason = sumaPor("temporada");
  const byTraining = sumaPor("entrenamiento");
  const byAge = sumaPor("edad");
  const byTopSkill = sumaPor("habilidad");
  // El bloque horario se calcula aquí y no en el servidor: es el único sitio
  // que sabe en qué huso está quien mira la pantalla.
  const byBidHour = sumaPor("hora");
  const bySpecialty = sumaPor("especialidad");
  // Semana de temporada (1-16), sin la temporada delante: una venta de 83-05
  // y otra de 81-05 caen en la misma columna. La pregunta es en qué semana
  // del calendario conviene comprar o vender, no en qué temporada.
  const bySaleWeek = sumaPor("semanaVenta");
  const byPurchaseWeek = sumaPor("semanaCompra");
  const weekEntries = (bucket: Record<string, number>): [string, number][] =>
    Object.entries(bucket).sort(
      ([a], [b]) =>
        (a === UNKNOWN_WEEK ? 99 : Number(a)) -
        (b === UNKNOWN_WEEK ? 99 : Number(b)),
    );
  const saleWeekEntries = weekEntries(bySaleWeek);
  const purchaseWeekEntries = weekEntries(byPurchaseWeek);

  const seasonEntries = Object.entries(bySeason).sort(
    (a, b) =>
      seasonSortKey(a[0])[0] - seasonSortKey(b[0])[0] ||
      seasonSortKey(a[0])[1] - seasonSortKey(b[0])[1],
  );
  const trainingEntries = Object.entries(byTraining).sort(
    (a, b) => b[1] - a[1],
  );
  const ageEntries = Object.entries(byAge).sort(
    (a, b) => ageSortKey(a[0]) - ageSortKey(b[0]),
  );
  const topSkillEntries = Object.entries(byTopSkill).sort(
    (a, b) => b[1] - a[1],
  );
  // Sin dato, fuera de la gráfica y dicho en la cabecera: con 179 de 593 sería
  // la barra más grande y no diría nada de ninguna especialidad.
  const specialtyEntries = Object.entries(bySpecialty)
    .filter(([clave]) => clave !== UNKNOWN_SPECIALTY)
    .sort((a, b) => b[1] - a[1]);
  const ventasSinEspecialidadConocida = filasPara("especialidad").filter(
    (r) => r.saldo != null && especialidadDe(r) === UNKNOWN_SPECIALTY,
  ).length;
  // ── Desgloses por ROI ──────────────────────────────────────────────────
  //
  // La metodología, pedida así: se suman PRIMERO todos los componentes de
  // cada grupo, lo invertido por un lado, el saldo por otro, y el porcentaje
  // se calcula al final, sobre esos totales. Promediar los ROI individuales
  // daría el mismo peso a un jugador de 10.000 que a uno de cinco millones.
  type Acumulado = { saldo: number; coste: number; ventas: number };
  const acumular = (
    destino: Record<string, Acumulado>,
    clave: string,
    r: PlayerBalanceRow,
  ) => {
    const actual = destino[clave] ?? { saldo: 0, coste: 0, ventas: 0 };
    actual.saldo += r.saldo ?? 0;
    actual.coste += r.totalCost;
    actual.ventas += 1;
    destino[clave] = actual;
  };

  const roiPor = (dim: DimensionDeFiltro): Record<string, Acumulado> => {
    const grupos: Record<string, Acumulado> = {};
    for (const r of filasPara(dim)) {
      if (r.saldo == null || r.totalCost <= 0) continue;
      acumular(grupos, claveDe(dim, r), r);
    }
    return grupos;
  };
  const roiPorTemporada = roiPor("temporada");
  const roiPorSemanaCompra = roiPor("semanaCompra");
  const roiPorEntrenamiento = roiPor("entrenamiento");
  const roiPorEdad = roiPor("edad");
  const roiPorHabilidad = roiPor("habilidad");
  const roiPorHora = roiPor("hora");
  const roiPorEspecialidad = roiPor("especialidad");

  const bidHourEntries = Object.entries(byBidHour).sort(
    (a, b) => bidHourSortKey(a[0]) - bidHourSortKey(b[0]),
  );

  // Cascada del ciclo financiero de las operaciones cerradas. Solo entran
  // filas cuyo saldo es calculable y cuya venta/comisión están disponibles:
  // un precio de compra desconocido nunca se trata como cero. La venta se
  // muestra bruta y la comisión como un paso negativo separado, tal como se
  // cobra realmente. La reventa estimada queda fuera de esta cascada porque
  // no pertenece a ninguno de los cinco movimientos solicitados.
  const financialFlowRows = filteredRows.filter(
    (r) =>
      r.saldo !== null && r.salePrice !== null && r.commissionAmount !== "?",
  );
  const financialFlowEntries: [string, number][] =
    financialFlowRows.length > 0
      ? [
          [
            tx("Compra"),
            -financialFlowRows.reduce(
              (total, r) => total + (r.purchasePrice ?? 0),
              0,
            ),
          ],
          [
            tx("Sueldos"),
            -financialFlowRows.reduce((total, r) => total + r.salaryTotal, 0),
          ],
          [
            tx("Intentos de venta"),
            -financialFlowRows.reduce((total, r) => total + r.listingCost, 0),
          ],
          [
            tx("Venta"),
            financialFlowRows.reduce(
              (total, r) => total + (r.salePrice ?? 0),
              0,
            ),
          ],
          [
            tx("Comisiones"),
            -financialFlowRows.reduce(
              (total, r) =>
                total +
                (r.commissionAmount === "?" ? 0 : r.commissionAmount) +
                // La de los autotraspasos también es comisión, y ya resta del
                // saldo: sin ella el flujo no cuadraría con él.
                r.selfTransferCost,
              0,
            ),
          ],
        ]
      : [];
  // Diagrama de puntos: una bolita por transferencia (pedido explícitamente
  // 2026-08-04), parte de las mismas filas ya filtradas arriba, solo
  // añade el requisito propio del gráfico (ROI/precio numéricos).
  const dotBase = filteredRows.filter(
    (r): r is DotRow =>
      typeof r.roiPct === "number" && typeof r.salePrice === "number",
  );
  const dotRows = [...dotBase].sort(
    (a, b) => dotSortValue(b, dotSort) - dotSortValue(a, dotSort),
  );
  const DOT_COLS = 26;
  const dotRowCount = Math.max(1, Math.ceil(dotRows.length / DOT_COLS));
  const dotChartHeight = Math.max(220, dotRowCount * 20 + 90);
  const dotPoints = dotRows.map((r, i) => ({
    name: r.name,
    htPlayerId: r.htPlayerId,
    symbol: r.isAcademyGraduate ? HEART_SYMBOL : "circle",
    symbolSize: r.isAcademyGraduate ? 15 : 13,
    value: [
      i % DOT_COLS,
      -Math.floor(i / DOT_COLS),
      clampRoiForColor(r.roiPct),
      r.roiPct,
      r.salePrice,
      r.soldAt,
      entrenamientoDe(r),
      r.htPlayerId,
    ] as [
      number,
      number,
      number,
      number,
      number,
      string | null,
      string,
      number,
    ],
  }));
  const openDotPlayer = (...args: unknown[]) => {
    const params = args[0] as
      { value?: unknown; data?: { htPlayerId?: unknown } } | undefined;
    const htPlayerId = Number(
      params?.data?.htPlayerId ??
        (Array.isArray(params?.value) ? params.value[7] : undefined),
    );
    if (Number.isInteger(htPlayerId) && htPlayerId > 0) {
      navigate(`/players/${htPlayerId}`);
    }
  };

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">{tx("Transferencias")}</h1>
          {/* La línea que presenta una pantalla tiene que decir para qué
              sirve. Aquí era la fórmula del ROI entera, denominador incluido:
              quien abría Transferencias aprendía a dividir antes de saber qué
              podía hacer. La fórmula vive ahora en Transparencia, que es su
              sitio, y se enlaza (2026-08-31). */}
          <p className="text-sm text-[var(--muted)]">
            {tx(
              "Qué te dejó cada jugador que pasó por el club, desde que llegó hasta que se fue.",
            )}{" "}
            <EnlaceATransparencia seccion="transferencias" calculo="roi">
              {tx("cómo se calcula el ROI")}
            </EnlaceATransparencia>
          </p>
        </div>
        {/* 2026-08-15: traer el historial de transferencias se hace desde
            Sincronización, junto al resto de cargas CHPP. */}
        <Link
          to="/sync"
          className="rounded-md border border-[var(--border)] px-3 py-1.5 text-sm text-[var(--muted)] hover:border-[var(--accent)] hover:text-[var(--text)]"
        >
          {tx("Actualizar transferencias en Sincronización")}
        </Link>
      </header>

      {faltaElLibro && (
        <div
          role="alert"
          className="rounded-lg border border-[var(--danger)] bg-[color-mix(in_srgb,var(--danger)_12%,transparent)] px-4 py-3 text-sm"
        >
          <p className="font-medium text-[var(--danger)]">
            {tx("Falta descargar tu historial de transferencias.")}
          </p>
          <p className="mt-1 text-[var(--text)]">
            {tx("Hattrick tiene")} {number(data.transferNumberSales)}{" "}
            {tx("ventas y")} {number(data.transferNumberBuys)}{" "}
            {tx(
              "compras tuyas, y esta pantalla no las verá hasta que las traigas.",
            )}{" "}
            <Link to="/sync" className="font-medium underline">
              {tx("Ve a Sincronización y pulsa «Transferencias»")}
            </Link>
            {tx(". Es una sola vez y tarda un rato.")}
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Las pestañas y su «?» juntos: al partirse la fila, el «?» se
            quedaba solo en un renglón, lejos de lo que explica. */}
        <div className="flex min-w-0 items-center gap-2">
          <Tabs
            grupo="balance"
            tabs={[
              { key: "resumen", label: tx("Resumen") },
              {
                key: "plantilla",
                label: tx("Plantilla actual ({{v0}})", {
                  // Toda la plantilla, como la tabla: los del balance y los que
                  // sólo tienen precio.
                  v0: new Set([
                    ...jugadoresDeHoy.map((p) => p.htPlayerId),
                    ...(precios.data?.jugadores ?? []).map((j) => j.htPlayerId),
                  ]).size,
                }),
              },
              { key: "simulador", label: tx("Simulador de venta") },
              { key: "totales", label: tx("Totales") },
              { key: "desgloses", label: tx("Desgloses absolutos") },
              { key: "roi", label: tx("Desgloses ROI") },
              ...(INTENTOS_DE_TRANSFERENCIA_VISIBLES
                ? ([
                    {
                      key: "intentos",
                      label: tx("Intentos de transferencias ({{v0}})", {
                        v0: intentos.data?.rows.length ?? 0,
                      }),
                    },
                  ] as { key: SectionKey; label: string }[])
                : []),
              {
                key: "detalle",
                label: tx("Detalle ({{v0}})", { v0: detalleRows.length }),
              },
            ]}
            active={section}
            onChange={setSection}
          />
          <Ayuda
            texto={tx(
              "Resumen: cada venta como un punto. Plantilla actual: lo que valdría vender hoy a cada uno. Simulador de venta: lo que dejaría vender a uno al precio que pongas. Totales: lo comprado y lo vendido. Desgloses absolutos: el saldo repartido por temporada, semana, edad y más. Desgloses ROI: lo mismo en porcentaje de lo invertido. Detalle: una fila por jugador.",
            )}
          />
        </div>
        {/* Los filtros compartidos no son de «Plantilla actual»: ahí no se
            mira ninguna temporada pasada ni ninguna venta cerrada, se mira a
            quien está hoy en el club. Enseñarlos encima de esa pestaña
            sugería que recortaban algo, y no recortan nada. */}
        {!deLaPlantillaDeHoy && seasonOptions.length > 0 && (
          <div className="flex items-center gap-2">
            <label
              htmlFor="season-filter"
              className="text-xs text-[var(--muted)]"
            >
              {tx("Temporada")}
            </label>
            <Ayuda
              texto={tx(
                "Deja sólo las ventas cerradas en esa temporada. Afecta a todas las pestañas.",
              )}
            />
            <select
              id="season-filter"
              value={seasonFilter}
              onChange={(e) => setSeasonFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <option value="all">{tx("Todas")}</option>
              {seasonOptions.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Filtros compartidos (pedido explícitamente 2026-08-05, confirmado:
          un solo lugar, no repetidos en Resumen/Desgloses/Detalle); afectan a
          las tres secciones a la vez. Menos a «Plantilla actual», que no mira
          ninguna venta cerrada. */}
      {!deLaPlantillaDeHoy && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 py-2">
          <label className="flex items-center gap-1.5 text-xs text-[var(--muted)]">
            {tx("Habilidad entrenada")}
            <Ayuda
              texto={tx(
                "Deja sólo a los jugadores cuya habilidad más subida mientras estuvieron contigo fue ésta.",
              )}
            />
            <select
              value={trainingFilter}
              onChange={(e) => setTrainingFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text)]"
            >
              <option value="all">{tx("Todos")}</option>
              {trainingOptions.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-1.5 text-xs text-[var(--muted)]">
            {tx("Origen")}
            <Ayuda
              texto={tx(
                "Comprado: llegó por traspaso. Canterano: salió de tu academia. Sin origen conocido: Hattrick no dice cómo llegó.",
              )}
            />
            <select
              value={originFilter}
              onChange={(e) =>
                setOriginFilter(
                  e.target.value as "all" | "bought" | "academy" | "unknown",
                )
              }
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text)]"
            >
              <option value="all">{tx("Todos")}</option>
              <option value="bought">{tx("Comprado")}</option>
              <option value="academy">{tx("Canterano")}</option>
              <option value="unknown">{tx("Sin origen conocido")}</option>
            </select>
          </label>
          <span className="flex min-w-0 max-w-full flex-wrap items-center gap-1.5 text-xs text-[var(--muted)]">
            {tx("Datos")}
            <Ayuda
              texto={tx(
                "Todos: todas las ventas, con el sueldo calculado donde no se vio. Sin datos desconocidos: quita las ventas de las que no hay ninguna cifra de sueldo. Sólo lo medido: sólo las ventas cuyo sueldo vio Hattrick Lens semana a semana.",
              )}
            />
            <Tabs
              modo="filtro"
              label={tx("Qué datos se tienen en cuenta")}
              active={materialDelSaldo}
              onChange={setMaterialDelSaldo}
              tabs={[
                // «Todos» y no «Todo» para concordar con los otros dos
                // controles de la fila, que ya dicen «Todos». Y «Sin datos
                // desconocidos» con la palabra «datos» dentro: «Sin
                // desconocidos» se leía como «sin jugadores desconocidos».
                //
                // El peldaño estrecho NO lleva «completo» ni «todo» a
                // propósito: esas palabras sugieren MÁS y aquí se enseña
                // MENOS (13 ventas de 567). Y las tres tienen construcción
                // distinta, todos, sin algo, sólo un subconjunto, porque tres
                // etiquetas paralelas («Sin X», «Sin Y») se leen como filtros
                // independientes y no como los peldaños de una escalera.
                { key: "todo", label: tx("Todos") },
                { key: "sinDesconocidos", label: tx("Sin datos desconocidos") },
                { key: "soloMedido", label: tx("Sólo lo medido") },
              ]}
            />
          </span>
          <ToggleSwitch
            checked={ignoreFired}
            onChange={() => setIgnoreFired((v) => !v)}
            label={tx("Ignorar jugadores despedidos")}
          />
          <Ayuda
            texto={tx(
              "Quita a los jugadores que salieron sin venta: no dejaron ingreso y bajan el ROI de su grupo.",
            )}
          />
        </div>
      )}

      {/* Primero POR QUÉ existe el control, luego qué hace la posición
          elegida. Sin la primera frase, las otras tres contestan a una
          pregunta que nadie se ha hecho todavía.

          Todo esto se enseña sólo si hay algo que advertir: con todos los
          sueldos vistos, el caso de quien empieza hoy, las tres posiciones
          dan lo mismo y no hay nada que explicar. */}
      {!deLaPlantillaDeHoy && (estimadas > 0 || sinSueldo > 0) && (
        <div className="space-y-1">
          <p className="prosa text-sm text-[var(--muted)]">
            {tx(
              "Lo que cobraba un jugador sólo se sabe si estaba en tu equipo mientras Hattrick Lens miraba. Del resto de tu historial hay que calcularlo, y de una parte no se puede ni eso, así que",
            )}{" "}
            <b className="text-[var(--text)]">{tx("Datos")}</b>{" "}
            {tx("elige de qué te fías.")}
          </p>
          <p className="prosa text-sm text-[var(--muted)]">
            {materialDelSaldo === "todo" && (
              <>
                <b className="text-[var(--text)]">
                  {tx("Las")} {baseRows.length} {tx("ventas.")}
                </b>
                {estimadas > 0 && (
                  <>
                    {" "}
                    {tx("En")} {estimadas}{" "}
                    {tx(
                      "el sueldo está calculado a partir del TSI y la edad, y va marcado con «≈».",
                    )}
                  </>
                )}
                {sinSueldo > 0 && (
                  <>
                    {" "}
                    {tx("En")} {sinSueldo}{" "}
                    {tx(
                      "no se sabe qué cobraban y entra como cero, así que el saldo sale mejor de lo que fue.",
                    )}
                  </>
                )}
              </>
            )}
            {materialDelSaldo === "sinDesconocidos" && (
              <>
                <b className="text-[var(--text)]">
                  {tx("Sólo las")} {filteredRows.length}{" "}
                  {tx("ventas que tienen cifra de sueldo.")}
                </b>
                {sinSueldo > 0 && (
                  <>
                    {" "}
                    {tx("Quedan fuera")} {sinSueldo}{" "}
                    {tx("en las que no se sabe qué cobraban.")}
                  </>
                )}
                {estimadas > 0 && (
                  <>
                    {" "}
                    {/* Repetir la misma cifra dos veces en la misma frase
                      («las 43 ventas… de las que ves, 43») se lee como un
                      error de cuentas, aunque sea cierto. */}
                    {estimadas === filteredRows.length
                      ? tx("Todas llevan")
                      : tx("De las que ves, {{v0}} llevan", {
                          v0: estimadas,
                        })}{" "}
                    {tx("el sueldo calculado («≈»), no medido.")}
                  </>
                )}
              </>
            )}
            {materialDelSaldo === "soloMedido" &&
              (filteredRows.length === 0 ? (
                // Pasa de verdad: con Origen = Canterano no queda ni una, porque
                // ningún canterano vendido llegó a cobrar con la aplicación ya
                // en marcha. «Sólo las 0 ventas… todo lo que ves aquí» era una
                // frase hablando de una tabla vacía.
                <>
                  <b className="text-[var(--text)]">
                    {tx("De estas")} {baseRows.length}{" "}
                    {tx(
                      "ventas, Hattrick Lens no llegó a ver cobrar a ninguna.",
                    )}
                  </b>{" "}
                  {tx(
                    "Todas pasaron por el club sin que la aplicación tuviera tus datos, así que con este filtro no queda nada que enseñar.",
                  )}
                </>
              ) : (
                <>
                  <b className="text-[var(--text)]">
                    {tx("Sólo las")} {filteredRows.length}{" "}
                    {tx("ventas cuyo sueldo vio Hattrick Lens.")}
                  </b>{" "}
                  {tx(
                    "De ellas se leyó semana a semana lo que cobraban en tu equipo, así que aquí no hay ningún número calculado. Es lo que se ha podido medir desde que tus datos están en la aplicación.",
                  )}
                </>
              ))}
          </p>
        </div>
      )}

      {/* LOS FILTROS DE LAS GRÁFICAS, aquí arriba y no dentro de los
          desgloses (2026-11-28, pedido del usuario): se ven y se quitan desde
          cualquier pestaña, y al bajar se quedan pegados arriba. */}
      {!deLaPlantillaDeHoy && filtrosDeBarra.length > 0 && (
        <div className="sticky top-14 z-20 flex flex-wrap items-center gap-2 rounded-lg border border-[var(--accent)] bg-[var(--surface)] px-3 py-2 text-xs shadow-md">
          <span className="text-[var(--muted)]">{tx("Filtrado por")}</span>
          {filtrosDeBarra.map((f) => (
            <button
              key={f.dim}
              type="button"
              onClick={() =>
                setFiltrosDeBarra((antes) =>
                  antes.filter((otro) => otro.dim !== f.dim),
                )
              }
              title={tx("Quitar este filtro")}
              className="flex items-center gap-1.5 rounded-full bg-[var(--accent-soft)] px-2.5 py-1 font-medium text-[var(--accent)] hover:opacity-80"
            >
              {etiquetaDelFiltro(f)}
              <span aria-hidden>✕</span>
            </button>
          ))}
          <span className="tabular-nums text-[var(--muted)]">
            {tx("{{v0}} de {{v1}} ventas", {
              v0: filteredRows.length,
              v1: filasSinBarras.length,
            })}
          </span>
          <button
            type="button"
            onClick={() => setFiltrosDeBarra([])}
            className="ml-auto rounded-md border border-[var(--border)] px-2.5 py-1 text-[var(--muted)] hover:text-[var(--text)]"
          >
            {tx("Quitar todos")}
          </button>
        </div>
      )}

      <PanelDePestanas grupo="balance" activa={section} className="space-y-4">
        {/* VALOR DE PLANTILLA, ARRIBA (2026-11-21, pedido del usuario:
            unificar con Economía). El mismo precio comparable que la tabla:
            arriba la suma, abajo jugador a jugador. */}
        <ValoracionDelEquipo
          activa={section === "plantilla"}
          caja={economia.data?.cash}
        />

        {section === "plantilla" && (
          <TablaDeLaPlantilla
            jugadores={jugadoresDeHoy}
            precios={precios.data?.jugadores ?? []}
            moneda={data.currency}
            cargando={precios.isLoading}
            onSimular={(htPlayerId, precio) => {
              setJugadorSimulado(htPlayerId);
              setPrecioSimulado(precio == null ? "" : String(precio));
              setSection("simulador");
            }}
          />
        )}

        {section === "simulador" && (
          <SimulacionDePlantilla
            jugadores={jugadoresDeHoy}
            currency={data.currency}
            seleccionado={jugadorSimulado}
            onElegir={setJugadorSimulado}
            precio={precioSimulado}
            onPrecio={setPrecioSimulado}
          />
        )}

        {section === "resumen" && (
          <div className="space-y-4">
            {dotBase.length > 0 && (
              <Panel
                title={tx("Cada transferencia")}
                ayuda={tx(
                  "Un punto por cada jugador vendido. El color es el ROI: rojo pérdida, verde ganancia. El círculo es un jugador comprado y el corazón un canterano. Pulsa un punto para abrir su ficha.",
                )}
                meta={tx(
                  "color = ROI (rojo = pérdida, verde = ganancia) · ● comprado · ♥ canterano",
                )}
              >
                <div className="flex flex-wrap items-center gap-3 border-b border-[var(--border)] px-4 py-2">
                  <label className="flex items-center gap-1.5 text-xs text-[var(--muted)]">
                    {tx("Ordenar por")}
                    <Ayuda
                      texto={tx(
                        "Cambia el orden de los puntos. El color sigue siendo el ROI.",
                      )}
                    />
                    <select
                      value={dotSort}
                      onChange={(e) => setDotSort(e.target.value as DotSortKey)}
                      className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text)]"
                    >
                      {DOT_SORT_OPTIONS.map(([key, label]) => (
                        <option key={key} value={key}>
                          {tx(label)}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                {dotRows.length === 0 ? (
                  <p className="px-4 py-6 text-center text-sm text-[var(--muted)]">
                    {tx("Ningún jugador vendido coincide con estos filtros.")}
                  </p>
                ) : (
                  <div className="relative">
                    <Chart
                      ariaLabel={tx(
                        "Diagrama de puntos: una bolita enlazada a la ficha de cada exjugador vendido, ordenadas según el criterio elegido, coloreadas por ROI de rojo (pérdida) a verde (ganancia), forma por origen (comprado o canterano)",
                      )}
                      onEvents={{ click: openDotPlayer }}
                      option={{
                        grid: {
                          left: 8,
                          right: 8,
                          top: 8,
                          bottom: 48,
                          containLabel: false,
                        },
                        xAxis: {
                          type: "value",
                          min: -1,
                          max: DOT_COLS,
                          show: false,
                        },
                        yAxis: {
                          type: "value",
                          min: -dotRowCount,
                          max: 1,
                          show: false,
                        },
                        visualMap: {
                          type: "continuous",
                          dimension: 2,
                          min: -DOT_ROI_COLOR_BOUND,
                          max: DOT_ROI_COLOR_BOUND,
                          inRange: {
                            color: isDark
                              ? [
                                  CHART_COLORS.dark.danger,
                                  CHART_COLORS.dark.muted,
                                  CHART_COLORS.dark.positive,
                                ]
                              : [
                                  CHART_COLORS.light.danger,
                                  CHART_COLORS.light.muted,
                                  CHART_COLORS.light.positive,
                                ],
                          },
                          text: [tx("Ganancia"), tx("Pérdida")],
                          textStyle: { color: isDark ? "#ededef" : "#18181b" },
                          orient: "horizontal",
                          left: "center",
                          bottom: 4,
                          itemWidth: 12,
                          itemHeight: 100,
                          calculable: false,
                        },
                        tooltip: {
                          trigger: "item",
                          formatter: (params) => {
                            const p = Array.isArray(params)
                              ? params[0]
                              : params;
                            const v = p?.value as
                              | [
                                  number,
                                  number,
                                  number,
                                  number,
                                  number,
                                  string | null,
                                  string,
                                  number,
                                ]
                              | undefined;
                            if (!v) return "";
                            const [, , , roi, salePrice, soldAt, training] = v;
                            return (
                              `${p?.name ?? ""}<br/>` +
                              tx(
                                "Venta: {{v0}}<br/>ROI: {{v1}}%<br/>Fecha: {{v2}}<br/>Habilidad entrenada: {{v3}}<br/><b>Haz clic para abrir la ficha</b>",
                                {
                                  v0: money(salePrice, data.currency),
                                  v1: roi.toFixed(2),
                                  v2: date(soldAt),
                                  v3: training,
                                },
                              )
                            );
                          },
                        },
                        series: [
                          {
                            type: "scatter",
                            data: dotPoints,
                            cursor: "pointer",
                            itemStyle: { opacity: 0.88 },
                          },
                        ],
                      }}
                      height={dotChartHeight}
                    />
                    <div
                      className="pointer-events-none absolute inset-x-2 bottom-12 top-2"
                      style={{
                        display: "grid",
                        gridTemplateColumns: `repeat(${DOT_COLS + 1}, minmax(0, 1fr))`,
                        gridTemplateRows: `repeat(${dotRowCount + 1}, minmax(0, 1fr))`,
                      }}
                    >
                      {dotRows.map((row, index) => (
                        <Link
                          key={`${row.htPlayerId}-${row.soldAt ?? index}`}
                          to={`/players/${row.htPlayerId}`}
                          aria-label={tx("Abrir ficha de {{v0}}", {
                            v0: row.name,
                          })}
                          title={tx("{{v0}} · Venta: {{v1}} · ROI: {{v2}}%", {
                            v0: row.name,
                            v1: money(row.salePrice, data.currency),
                            v2: row.roiPct.toFixed(2),
                          })}
                          className="pointer-events-auto h-[18px] w-[18px] -translate-x-1/2 -translate-y-1/2 rounded-full focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--accent)]"
                          style={{
                            gridColumn: (index % DOT_COLS) + 2,
                            gridRow: Math.floor(index / DOT_COLS) + 2,
                            justifySelf: "start",
                            alignSelf: "start",
                          }}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </Panel>
            )}
          </div>
        )}

        {section === "totales" && (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5 [&>*]:min-w-0">
            <Kpi
              label={tx("Total de compras")}
              ayuda={tx(
                "Lo que pagaste por todos los jugadores que compraste.",
              )}
              value={money(data.transferTotalBuys, data.currency)}
            />
            <Kpi
              label={tx("Total de ventas")}
              ayuda={tx(
                "Lo que ingresaste por todos los jugadores que vendiste, antes de la comisión del agente.",
              )}
              value={money(data.transferTotalSales, data.currency)}
            />
            <Kpi
              label={tx("Número de compras")}
              ayuda={tx("Cuántos jugadores compraste.")}
              value={number(data.transferNumberBuys)}
            />
            <Kpi
              label={tx("Número de ventas")}
              ayuda={tx("Cuántos jugadores vendiste.")}
              value={number(data.transferNumberSales)}
            />
            <Kpi
              label={tx("Diferencia")}
              ayuda={tx(
                "Total de ventas menos total de compras. No descuenta sueldos ni comisiones: para eso están los desgloses.",
              )}
              value={money(
                data.transferTotalSales - data.transferTotalBuys,
                data.currency,
              )}
              tone={
                data.transferTotalSales - data.transferTotalBuys >= 0
                  ? "positive"
                  : "danger"
              }
            />
          </div>
        )}

        {section === "desgloses" && (
          <div className="space-y-3">
            <MasAbajo cuantas={9} />
            <div className="grid gap-4 lg:grid-cols-2 [&>*]:min-w-0">
              <MapaDePaises
                filas={filasPara("destino")}
                campo="destino"
                filtro={filtroDe("destino")}
                modo="absoluto"
                moneda={data.currency}
                isDark={isDark}
              />
              <MapaDePaises
                filas={filasPara("nacionalidad")}
                campo="nacionalidad"
                filtro={filtroDe("nacionalidad")}
                modo="absoluto"
                moneda={data.currency}
                isDark={isDark}
              />
            </div>
            <WaterfallPanel
              title={tx("De la compra a la venta")}
              ayuda={tx(
                "Cómo se pasa del precio de compra al saldo final de todas las ventas cerradas: los sueldos y los intentos de venta restan, la venta suma y la comisión del agente resta.",
              )}
              meta={tx(
                "{{v0}} operaciones cerradas con datos completos · subtotal sin reventa estimada",
                { v0: financialFlowRows.length },
              )}
              ariaLabel={tx(
                "Cascada del ciclo financiero: gasto de compra, sueldos e intentos de venta como valores negativos; venta como valor positivo; y comisiones como valor negativo",
              )}
              entries={financialFlowEntries}
              currency={data.currency}
              isDark={isDark}
              forceAllLabels
            />
            <div className="grid gap-4 lg:grid-cols-2 [&>*]:min-w-0">
              <WaterfallPanel
                title={tx("Saldo por temporada")}
                filtro={filtroDe("temporada")}
                ayuda={tx(
                  "Suma el saldo de las ventas cerradas en cada temporada.",
                )}
                meta={tx("temporada en la que se cerró cada venta")}
                ariaLabel={tx(
                  "Cascada del saldo neto, repartido por la temporada de Hattrick en la que se vendió cada jugador",
                )}
                entries={seasonEntries}
                currency={data.currency}
                isDark={isDark}
              />
              <WaterfallPanel
                title={tx("Saldo por semana de venta")}
                filtro={filtroDe("semanaVenta")}
                ayuda={tx(
                  "Suma el saldo según la semana de la temporada en que se vendió cada jugador, juntando todas las temporadas: dice en qué semanas vendes mejor.",
                )}
                meta={tx(
                  "la semana de la temporada, sumando todas las temporadas",
                )}
                ariaLabel={tx(
                  "Cascada del saldo neto agrupado por la semana de temporada en la que se vendió cada jugador",
                )}
                entries={saleWeekEntries}
                currency={data.currency}
                isDark={isDark}
                forceAllLabels
              />
              <WaterfallPanel
                title={tx("Saldo por semana de compra")}
                filtro={filtroDe("semanaCompra")}
                ayuda={tx(
                  "Suma el saldo según la semana de la temporada en que se compró cada jugador, juntando todas las temporadas: dice en qué semanas compras mejor.",
                )}
                meta={tx(
                  "la semana de la temporada, sumando todas las temporadas",
                )}
                ariaLabel={tx(
                  "Cascada del saldo neto agrupado por la semana de temporada en la que se compró cada jugador",
                )}
                entries={purchaseWeekEntries}
                currency={data.currency}
                isDark={isDark}
                forceAllLabels
              />
              <HorizontalBarPanel
                title={tx("Saldo por entrenamiento en el momento de la venta")}
                filtro={filtroDe("entrenamiento")}
                ayuda={tx(
                  "Suma el saldo según la habilidad que más le subió al jugador mientras estuvo en tu equipo.",
                )}
                meta={tx("habilidad individual inferida · ventas cerradas")}
                ariaLabel={tx(
                  "Barras horizontales del saldo neto, repartido por la habilidad que más aumentó en cada jugador antes de su venta",
                )}
                entries={trainingEntries}
                currency={data.currency}
                isDark={isDark}
              />
              <WaterfallPanel
                title={tx("Saldo por edad en el momento de la venta")}
                filtro={filtroDe("edad")}
                ayuda={tx(
                  "Suma el saldo según la edad que tenía el jugador cuando lo vendiste.",
                )}
                meta={tx("ventas cerradas")}
                ariaLabel={tx(
                  "Cascada del saldo neto, repartido por la edad del jugador cuando se vendió",
                )}
                entries={ageEntries}
                currency={data.currency}
                isDark={isDark}
              />
              <HorizontalBarPanel
                title={tx("Saldo por habilidad más alta")}
                filtro={filtroDe("habilidad")}
                ayuda={tx(
                  "Suma el saldo según la mejor habilidad del jugador cuando lo vendiste.",
                )}
                meta={tx("ventas cerradas")}
                ariaLabel={tx(
                  "Barras horizontales del saldo neto, repartido por la habilidad más alta del jugador cuando se vendió",
                )}
                entries={topSkillEntries}
                currency={data.currency}
                isDark={isDark}
              />
              <HorizontalBarPanel
                title={tx("Saldo por especialidad")}
                filtro={filtroDe("especialidad")}
                ayuda={tx(
                  "Suma el saldo según la especialidad del jugador: dice con qué especialidades compras y vendes mejor.",
                )}
                meta={
                  ventasSinEspecialidadConocida > 0
                    ? tx("ventas cerradas · {{v0}} sin dato fuera", {
                        v0: ventasSinEspecialidadConocida,
                      })
                    : tx("ventas cerradas")
                }
                ariaLabel={tx(
                  "Barras horizontales del saldo neto, repartido por la especialidad del jugador",
                )}
                entries={specialtyEntries}
                currency={data.currency}
                isDark={isDark}
              />
              <WaterfallPanel
                title={tx("Saldo por hora de cierre de la puja")}
                filtro={filtroDe("hora")}
                ayuda={tx(
                  "Suma el saldo según la hora, en tu reloj, a la que cerró la puja de venta, en bloques de dos horas.",
                )}
                meta={tx("bloques de 2 horas, en tu hora")}
                ariaLabel={tx(
                  "Cascada del saldo neto, repartido por el bloque de 2 horas, en la hora local de quien mira, en el que se cerró cada puja de venta",
                )}
                entries={bidHourEntries}
                currency={data.currency}
                isDark={isDark}
              />
            </div>
          </div>
        )}

        {section === "roi" && (
          <div className="space-y-4">
            <MasAbajo cuantas={7} />
            <div className="grid gap-4 lg:grid-cols-2 [&>*]:min-w-0">
              <MapaDePaises
                filas={filasPara("destino")}
                campo="destino"
                filtro={filtroDe("destino")}
                modo="roi"
                moneda={data.currency}
                isDark={isDark}
              />
              <MapaDePaises
                filas={filasPara("nacionalidad")}
                campo="nacionalidad"
                filtro={filtroDe("nacionalidad")}
                modo="roi"
                moneda={data.currency}
                isDark={isDark}
              />
            </div>
            <div className="grid gap-4 lg:grid-cols-2 [&>*]:min-w-0">
              <RoiPanel
                title={tx("ROI por temporada")}
                filtro={filtroDe("temporada")}
                ayuda={tx(
                  "El saldo de cada temporada dividido entre lo que invertiste en esos jugadores: compra, sueldos e intentos de venta.",
                )}
                meta={tx("por temporada de venta")}
                entries={Object.entries(roiPorTemporada).sort(
                  (a, b) =>
                    seasonSortKey(a[0])[0] - seasonSortKey(b[0])[0] ||
                    seasonSortKey(a[0])[1] - seasonSortKey(b[0])[1],
                )}
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por semana de compra")}
                filtro={filtroDe("semanaCompra")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, según la semana en que compraste a cada jugador.",
                )}
                meta={tx("semana del calendario, no de la temporada")}
                entries={Object.entries(roiPorSemanaCompra).sort((a, b) =>
                  a[0].localeCompare(b[0], "es", { numeric: true }),
                )}
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por hora de cierre de la puja")}
                filtro={filtroDe("hora")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, según la hora a la que cerró la puja de venta.",
                )}
                meta={tx("bloques de 2 horas, en tu hora")}
                entries={Object.entries(roiPorHora).sort((a, b) =>
                  a[0].localeCompare(b[0], "es", { numeric: true }),
                )}
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por edad al vender")}
                filtro={filtroDe("edad")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, por tramos de edad al vender.",
                )}
                meta={tx("por tramos de edad")}
                entries={Object.entries(roiPorEdad).sort((a, b) =>
                  a[0].localeCompare(b[0], "es", { numeric: true }),
                )}
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por entrenamiento al vender")}
                filtro={filtroDe("entrenamiento")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, según la habilidad que más le subió mientras estuvo contigo.",
                )}
                meta={tx(
                  "habilidad individual inferida · ordenado de mejor a peor",
                )}
                entries={Object.entries(roiPorEntrenamiento).sort(
                  (a, b) => b[1].saldo / b[1].coste - a[1].saldo / a[1].coste,
                )}
                horizontal
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por habilidad más alta")}
                filtro={filtroDe("habilidad")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, según su mejor habilidad al venderlo.",
                )}
                meta={tx("ordenado de mejor a peor")}
                entries={Object.entries(roiPorHabilidad).sort(
                  (a, b) => b[1].saldo / b[1].coste - a[1].saldo / a[1].coste,
                )}
                horizontal
                isDark={isDark}
              />
              <RoiPanel
                title={tx("ROI por especialidad")}
                filtro={filtroDe("especialidad")}
                ayuda={tx(
                  "El saldo dividido entre lo invertido, según la especialidad del jugador.",
                )}
                meta={tx("ordenado de mejor a peor")}
                entries={Object.entries(roiPorEspecialidad).sort(
                  (a, b) => b[1].saldo / b[1].coste - a[1].saldo / a[1].coste,
                )}
                horizontal
                isDark={isDark}
              />
            </div>
          </div>
        )}

        {INTENTOS_DE_TRANSFERENCIA_VISIBLES && section === "intentos" && (
          <TransferAttemptsSection />
        )}

        {section === "detalle" && (
          <Panel
            title={tx("Detalle por jugador")}
            ayuda={tx(
              "Una fila por cada jugador vendido o despedido: lo que costó, lo que cobró, por cuánto se vendió, las comisiones y el ROI. «?» es un dato que no se conoce, nunca un cero.",
            )}
            meta={
              seasonFilter === "all"
                ? tx("{{v0}} vendidos o despedidos", { v0: detalleRows.length })
                : tx("{{v0}} vendidos o despedidos en {{v1}}", {
                    v0: detalleRows.length,
                    v1: seasonFilter,
                  })
            }
          >
            <BalanceTable data={detalleRows} currency={data.currency} />
            <p className="border-t border-[var(--border)] px-4 py-3 text-xs text-[var(--muted)]">
              {tx(
                '"Reventa" es la parte estimada de un ingreso que Hattrick reporta agregado y sin decir de qué jugador viene, repartida proporcional al precio de venta entre todo lo que has vendido, es una aproximación, no un dato exacto.',
              )}
            </p>
          </Panel>
        )}
      </PanelDePestanas>
    </div>
  );
}

// "Edad de compra (aa;ddd)", pedido explícitamente en ese formato exacto
// 2026-08-05: años enteros ";" días (0-111) rellenados a 3 dígitos.
function formatAgeYD(age: number | "?"): string {
  if (age === "?") return "?";
  const years = Math.floor(age);
  const days = Math.round((age - years) * 112);
  return `${years};${String(days).padStart(3, "0")}`;
}

function intCol(
  key: string,
  header: string,
  accessor: (r: PlayerBalanceRow) => number | "?",
): Column<PlayerBalanceRow> {
  return {
    key,
    header,
    align: "right",
    value: (r) => {
      const v = accessor(r);
      return v === "?" ? -Infinity : v;
    },
    render: (r) => {
      const value = accessor(r);
      return (
        <span className="tabular-nums">
          {value === "?" ? "?" : number(value)}
        </span>
      );
    },
  };
}

// Habilidad "al entrar" + "al salir" fusionadas en una sola columna
// (pedido explícitamente 2026-08-05: "en vez de Pases al entrar y Pases al
// salir, lo ponemos todo en 'Pases'", Lander Fripont: "Pases 7 (+1)", el
// (+1) en verde), y lo mismo para TSI. Se ordena por el valor de entrada;
// el delta solo se muestra cuando AMBOS lados son conocidos (nunca se
// inventa un cambio que no se puede calcular).
function skillCol(
  key: string,
  header: string,
  entryAccessor: (r: PlayerBalanceRow) => number | "?",
  exitAccessor: (r: PlayerBalanceRow) => number | "?",
): Column<PlayerBalanceRow> {
  return {
    key,
    header,
    align: "right",
    value: (r) => {
      const entry = entryAccessor(r);
      return entry === "?" ? -Infinity : entry;
    },
    render: (r) => {
      const entry = entryAccessor(r);
      const exit = exitAccessor(r);
      if (entry === "?") return <span className="tabular-nums">?</span>;
      // Pedido explícitamente 2026-08-05: sin delta que mostrar (exit
      // desconocido, o conocido pero igual al de entrada) es solo el
      // número, nunca un "(0)" que dé a entender un cambio que no hubo.
      if (exit === "?" || exit === entry)
        return <span className="tabular-nums">{number(entry)}</span>;
      const delta = exit - entry;
      const deltaLabel = `${delta > 0 ? "+" : ""}${number(delta)}`;
      const deltaClass =
        delta > 0 ? "text-[var(--positive)]" : "text-[var(--danger)]";
      return (
        <span className="tabular-nums">
          {number(entry)} <span className={deltaClass}>({deltaLabel})</span>
        </span>
      );
    },
  };
}

/** Barras de ROI por grupo, con la línea de cero a la vista.
 *
 * Un grupo con dos ventas da un porcentaje que parece dato y es anécdota, así
 * que se dibuja apagado y el número de ventas va siempre al lado. Nada se
 * esconde: el usuario juzga.
 */
const VENTAS_PARA_FIARSE = 5;

/** Los cajones de "no lo sé" no son un grupo, y aquí encima mienten.
 *
 * En "por hora de cierre" el cajón sin dato son los despedidos: nunca hubo
 * puja, así que su ROI es -100% por definición. En "por semana de compra" son
 * los que costaron 2.000 y se vendieron por millones: 20.375%. Puestos como
 * una barra más, aplastan la escala de todas las demás y comparan lo que no
 * se puede comparar. En los desgloses absolutos sí valen, ahí es dinero real
 * y suma, , pero en un porcentaje no.
 */
const ETIQUETAS_SIN_DATO = new Set([
  UNKNOWN_SPECIALTY,
  UNKNOWN_SEASON,
  UNKNOWN_TRAINING,
  UNKNOWN_AGE,
  UNKNOWN_TOP_SKILL,
  UNKNOWN_WEEK,
  UNKNOWN_BID_HOUR,
]);

/** Un número redondo por encima de `v`: 100, 250, 500, 1.000... */
function redondeaBonito(v: number): number {
  const exponente = Math.pow(10, Math.floor(Math.log10(v)));
  const normal = v / exponente;
  const paso = [1, 1.5, 2, 2.5, 3, 4, 5].find((p) => normal <= p) ?? 10;
  return paso * exponente;
}

/** Hasta dónde llega el eje, o `null` si no hace falta cortarlo.
 *
 * Comprar a 14.000 y vender a 380.000 da un 2.645% que es verdad, pero
 * dibujado a escala deja el resto de las barras pegadas al suelo: quince
 * grupos invisibles para que uno luzca. Se corta el eje tres veces por encima
 * de la mediana y las barras que se pasan llevan su cifra de verdad escrita
 * encima, que es lo que se quería leer.
 */
function techoDeEscala(magnitudes: number[]): number | null {
  if (magnitudes.length < 3) return null;
  const orden = [...magnitudes].sort((a, b) => a - b);
  const mediana = orden[Math.floor(orden.length / 2)] ?? 0;
  const mayor = orden[orden.length - 1] ?? 0;
  const techo = Math.max(100, mediana * 3);
  if (mayor <= techo) return null;
  return redondeaBonito(techo);
}

/** Encima de los mapas, que ocupan más de una pantalla: que se vea desde el
 *  principio que la pestaña sigue (2026-11-27, pedido del usuario). Al
 *  tocarlo, salta los mapas y baja hasta la primera gráfica de debajo. */
function MasAbajo({ cuantas }: { cuantas: number }) {
  return (
    <div data-cabecera className="flex flex-wrap items-center gap-2">
      {/* Que se sepa que las gráficas filtran (2026-11-28, pedido del
          usuario): dicho una vez arriba, y repetido en cada tooltip. */}
      <p className="text-xs text-[var(--muted)]">
        <span aria-hidden>👆 </span>
        {tx(
          "Toca una barra o un país para filtrar toda la página. Vuelve a tocarlo para quitarlo.",
        )}
      </p>
      <button
        type="button"
        onClick={(e) => {
          // Por encima queda la barra fija de arriba: sin el margen, el título
          // de la gráfica se esconde detrás.
          const destino =
            e.currentTarget.closest("[data-cabecera]")?.nextElementSibling
              ?.nextElementSibling;
          if (!destino) return;
          window.scrollTo({
            top: destino.getBoundingClientRect().top + window.scrollY - 80,
            behavior: "smooth",
          });
        }}
        className="ml-auto flex items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface)] px-4 py-1.5 text-xs text-[var(--muted)] shadow-sm hover:text-[var(--text)]"
      >
        <span aria-hidden className="animate-bounce">
          ↓
        </span>
        {tx("Debajo, {{v0}} gráficas más", { v0: cuantas })}
      </button>
    </div>
  );
}

function RoiPanel({
  title,
  meta,
  ayuda,
  entries,
  horizontal = false,
  isDark,
  filtro,
}: {
  title: string;
  meta: string;
  ayuda?: string;
  entries: [string, { saldo: number; coste: number; ventas: number }][];
  /** Para etiquetas largas: nombres de entrenamiento y de habilidad. */
  horizontal?: boolean;
  isDark: boolean;
  /** Si se pasa, tocar una barra filtra la página por ella. */
  filtro?: FiltroDelPanel;
}) {
  const conDato = entries.filter(([clave]) => !ETIQUETAS_SIN_DATO.has(clave));
  const ventasSinDato = entries
    .filter(([clave]) => ETIQUETAS_SIN_DATO.has(clave))
    .reduce((suma, [, a]) => suma + a.ventas, 0);

  if (conDato.length === 0) {
    return (
      <Panel title={title} ayuda={ayuda} meta={tx("sin ventas que repartir")}>
        <Empty>{tx("Todavía no hay ventas con estos datos.")}</Empty>
      </Panel>
    );
  }

  // Un grafico de barras con una sola barra no compara nada, y peor: invita a
  // comparar. Mientras solo un grupo tenga el dato, se dice y ya.
  if (conDato.length === 1) {
    const [clave, unico] = conDato[0]!;
    const roi = (unico.saldo / unico.coste) * 100;
    return (
      <Panel
        title={title}
        ayuda={ayuda}
        meta={
          ventasSinDato > 0
            ? tx("{{v0}} · {{v1}} sin dato fuera", {
                v0: meta,
                v1: ventasSinDato,
              })
            : meta
        }
      >
        <p className="px-4 py-6 text-sm text-[var(--muted)]">
          {tx("Por ahora solo un grupo tiene el dato:")}{" "}
          <span className="font-medium text-[var(--text)]">{clave}</span>
          {tx(", con un ROI de")}{" "}
          <span
            className="font-medium tabular-nums"
            style={{ color: roi >= 0 ? "var(--positive)" : "var(--danger)" }}
          >
            {roi >= 0 ? "" : "−"}
            {decimal(Math.abs(roi))}%
          </span>{" "}
          {tx("en")} {unico.ventas} {tx("venta")}
          {unico.ventas === 1 ? "" : tx("s")}.
        </p>
      </Panel>
    );
  }

  const puntos = conDato.map(([clave, a]) => ({
    clave,
    roi: (a.saldo / a.coste) * 100,
    ventas: a.ventas,
  }));
  const techo = techoDeEscala(puntos.map((p) => Math.abs(p.roi)));
  const seSale = (roi: number) => techo != null && Math.abs(roi) > techo;
  const dibujado = (roi: number) =>
    techo == null ? roi : Math.max(-techo, Math.min(techo, roi));
  const cortadas = puntos.filter((p) => seSale(p.roi)).length;
  const hayNegativos = puntos.some((p) => p.roi < 0);
  // Verde arriba, rojo abajo. Y en hexadecimal: dentro de una gráfica, un
  // `var(--positive)` se queda en el color por defecto del canvas.
  const tonos = colores(isDark);
  const ejeTexto = tonos.muted;
  const rejilla = isDark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.08)";

  const limitesDelEje =
    techo == null ? {} : { max: techo, min: hayNegativos ? -techo : 0 };

  const option: EChartsOption = {
    grid: horizontal
      ? { left: 8, right: 24, top: 36, bottom: 8, containLabel: true }
      : // Las etiquetas giradas («Temporada 49») se cortaban por abajo.
        { left: 8, right: 24, top: 36, bottom: 8, containLabel: true },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (params: unknown) => {
        const lista = params as { dataIndex: number }[];
        const p = puntos[lista[0]?.dataIndex ?? 0];
        if (!p) return "";
        const texto = tx("{{v0}}<br/>ROI {{v1}}%<br/>{{v2}} venta(s)", {
          v0: p.clave,
          v1: p.roi.toFixed(2),
          v2: p.ventas,
        });
        return filtro
          ? `${texto}<br/><span style="opacity:.6">${PISTA_DE_FILTRO}</span>`
          : texto;
      },
    },
    xAxis: horizontal
      ? {
          type: "value",
          ...limitesDelEje,
          axisLabel: { color: ejeTexto, formatter: "{value}%" },
          splitLine: { lineStyle: { color: rejilla } },
        }
      : {
          type: "category",
          data: puntos.map((p) => p.clave),
          axisLabel: { color: ejeTexto, rotate: puntos.length > 8 ? 45 : 0 },
        },
    yAxis: horizontal
      ? {
          type: "category",
          data: puntos.map((p) => p.clave),
          axisLabel: { color: ejeTexto },
        }
      : {
          type: "value",
          ...limitesDelEje,
          axisLabel: { color: ejeTexto, formatter: "{value}%" },
          splitLine: { lineStyle: { color: rejilla } },
        },
    series: [
      {
        type: "bar",
        data: puntos.map((p) => ({
          value: horizontal ? [dibujado(p.roi), p.clave] : dibujado(p.roi),
          // La barra llega al borde, pero el número que se lee es el real.
          label: seSale(p.roi)
            ? {
                show: true,
                position: horizontal
                  ? "insideRight"
                  : p.roi > 0
                    ? "insideTop"
                    : "insideBottom",
                color: "#fff",
                fontSize: 11,
                formatter: `${p.roi >= 0 ? "" : "−"}${number(Math.abs(p.roi))}%`,
              }
            : undefined,
          itemStyle: {
            // Apagado cuando el grupo tiene pocas ventas: el número está,
            // pero no invita a sacar conclusiones.
            opacity:
              filtro?.seleccion != null && p.clave !== filtro.seleccion
                ? 0.2
                : p.ventas < VENTAS_PARA_FIARSE
                  ? 0.35
                  : 1,
            color: p.roi >= 0 ? tonos.positive : tonos.danger,
          },
        })),
        // La línea de cero, visible: un ROI negativo tiene que verse cayendo.
        markLine: {
          silent: true,
          symbol: "none",
          lineStyle: { color: ejeTexto, type: "solid", width: 1 },
          data: [horizontal ? { xAxis: 0 } : { yAxis: 0 }],
          label: { show: false },
        },
      },
    ],
  };

  return (
    <Panel
      title={title}
      meta={
        ventasSinDato > 0
          ? tx("{{v0}} · {{v1}} sin dato fuera", {
              v0: meta,
              v1: ventasSinDato,
            })
          : meta
      }
    >
      <div className="p-4">
        <Chart
          ariaLabel={title}
          height={horizontal ? 320 : 260}
          option={option}
          onEvents={
            filtro
              ? {
                  click: (...args: unknown[]) => {
                    const i = (args[0] as { dataIndex?: number })?.dataIndex;
                    const clave = i != null ? puntos[i]?.clave : undefined;
                    if (clave) filtro.onToca(clave);
                  },
                }
              : undefined
          }
        />
        <p className="mt-2 text-xs text-[var(--muted)]">
          {tx("Los grupos con menos de")} {VENTAS_PARA_FIARSE}{" "}
          {tx(
            "ventas salen apagados: su porcentaje se mueve entero con una sola operación.",
          )}
          {cortadas > 0 &&
            tx(
              " Las barras que se salen del eje van cortadas, con su cifra real dentro.",
            )}
        </p>
      </div>
    </Panel>
  );
}

/** Cada intento de venta, uno por fila.
 *
 * 2026-08-22, pedido por el usuario. La aplicación ya contaba cuántas veces se
 * había listado a alguien, pero no podía enseñar CADA intento con su final. Y
 * las visitas, "este jugador fue visto 8 veces mientras estaba en la lista de
 * transferibles", son el único dato de toda la app que Hattrick no entrega por
 * CHPP: solo lo dice en el texto de la noticia, así que lo teclea el usuario.
 *
 * No hay relleno hacia atrás, por decisión suya: empieza desde el primer
 * intento que se detecte.
 */
/** Las siete, con el mismo codigo corto que usa la tabla de Jugadores. */
const SKILL_HEADERS: [string, [string, string]][] = [
  ["keeper", ["PO", terminoOficial("habilidades", "keeper", "Portería")]],
  ["defending", ["DE", terminoOficial("habilidades", "defending", "Defensa")]],
  [
    "playmaking",
    ["JU", terminoOficial("habilidades", "playmaking", "Jugadas")],
  ],
  ["winger", ["LA", terminoOficial("habilidades", "winger", "Lateral")]],
  ["passing", ["PA", terminoOficial("habilidades", "passing", "Pases")]],
  ["scoring", ["AN", terminoOficial("habilidades", "scoring", "Anotación")]],
  [
    "setPieces",
    ["BP", terminoOficial("habilidades", "set_pieces", "Balón parado")],
  ],
];

function TransferAttemptsSection() {
  const qc = useQueryClient();
  const { data, isLoading, isError, error } = useConsulta({
    queryKey: ["transfer-attempts", TEAM_ID],
    queryFn: () => api.transferAttempts(TEAM_ID),
  });
  const borrar = useMutation({
    mutationFn: (id: number) => api.deleteTransferAttempt(TEAM_ID, id),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["transfer-attempts", TEAM_ID] }),
  });

  if (isLoading) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!data || data.rows.length === 0) {
    return (
      <Panel
        title={tx("Intentos de transferencias")}
        meta={tx("empieza a contar desde hoy")}
      >
        <Empty>
          {tx(
            "Todavía no se ha detectado ningún intento de venta. El primero que pongas en el mercado aparecerá aquí, con su plazo y su final.",
          )}
        </Empty>
      </Panel>
    );
  }

  return (
    <Panel
      title={tx("Intentos de transferencias")}
      meta={tx("{{v0}} intento(s) desde que se empezó a contar", {
        v0: data.rows.length,
      })}
    >
      <div className="overflow-x-auto">
        <table className="w-full whitespace-nowrap text-sm">
          <thead className="border-b border-[var(--border)] text-left text-xs text-[var(--muted)]">
            <tr>
              <th scope="col" className="px-3 py-2">
                {tx("Identificador")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Jugador")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Intento")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Cierre de la puja")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Resultado")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Precio pedido")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Última puja")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Precio de venta")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("% agente")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Visitas")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("País")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Especialidad")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Carácter")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                TSI
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Edad")}
              </th>
              {SKILL_HEADERS.map(([clave, corto]) => (
                <th
                  scope="col"
                  key={clave}
                  className="px-2 py-2 text-right"
                  title={corto[1]}
                >
                  {corto[0]}
                </th>
              ))}
              <th scope="col" className="px-3 py-2">
                {tx("Canterano")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Fecha de compra")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Edad de compra")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Precio compra")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Días desde la compra")}
              </th>
              <th scope="col" className="px-3 py-2 text-right">
                {tx("Salario acumulado")}
              </th>
              <th scope="col" className="px-3 py-2">
                {tx("Entrenamiento")}
              </th>
              <th scope="col" className="px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.key} className="border-b border-[var(--border)]">
                <td className="px-3 py-2 font-mono text-xs text-[var(--muted)]">
                  {r.key}
                </td>
                <td className="px-3 py-2">
                  {r.htPlayerId ? (
                    <Link
                      to={`/players/${r.htPlayerId}`}
                      className="text-[var(--accent)] hover:underline"
                    >
                      {r.name}
                    </Link>
                  ) : (
                    r.name
                  )}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.attemptNumber}
                </td>
                <td className="px-3 py-2 tabular-nums">
                  {r.closedAt ? date(r.closedAt) : "-"}
                </td>
                <td className="px-3 py-2">
                  {r.open ? (
                    <span className="text-[var(--muted)]">
                      {tx("en el mercado")}
                    </span>
                  ) : r.sold ? (
                    <span className="font-medium text-[var(--positive)]">
                      {tx("Vendido")}
                    </span>
                  ) : (
                    <span className="text-[var(--muted)]">
                      {tx("Se quedó")}
                    </span>
                  )}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.askingPrice != null
                    ? money(r.askingPrice, data.currency)
                    : "?"}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.highestBid ? money(r.highestBid, data.currency) : "-"}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.salePrice != null
                    ? money(r.salePrice, data.currency)
                    : "-"}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.agentPct === "?"
                    ? "-"
                    : // Dos decimales: Hattrick cobra 11,97 % y con uno solo
                      // se leia 12,0 %, que no se puede comparar con nada.
                      `${(r.agentPct * 100).toFixed(2)}%`}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.timesSeen ?? "?"}
                </td>
                <td className="px-3 py-2">
                  <CountryCell
                    code={r.nativeCountryCode}
                    country={r.nativeCountry === "?" ? null : r.nativeCountry}
                    fallback="?"
                    compact
                  />
                </td>
                <td className="px-3 py-2">
                  <Specialty specialty={r.specialty} />
                </td>
                <td className="px-3 py-2">{r.character}</td>
                <td
                  className={clsx(
                    "px-3 py-2 text-right tabular-nums",
                    r.stale && "text-[var(--muted)]",
                  )}
                  title={
                    r.stale
                      ? tx(
                          "La foto más cercana al cierre es de varios días antes: no la leas como exacta.",
                        )
                      : undefined
                  }
                >
                  {r.tsi === "?" ? "?" : number(r.tsi)}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {htAgeTexto(r.age)}
                </td>
                {SKILL_HEADERS.map(([clave]) => (
                  <td
                    key={clave}
                    className={clsx(
                      "px-2 py-2 text-right tabular-nums",
                      r.stale && "text-[var(--muted)]",
                    )}
                  >
                    {r.skills[clave] ?? "?"}
                  </td>
                ))}
                <td className="px-3 py-2">
                  {r.fromAcademy ? tx("Sí") : tx("No")}
                </td>
                <td className="px-3 py-2 tabular-nums">
                  {r.purchasedAt ? date(r.purchasedAt) : "?"}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.ageAtPurchase}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.purchasePrice === "?"
                    ? "?"
                    : money(r.purchasePrice, data.currency)}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.daysSincePurchase}
                </td>
                <td className="px-3 py-2 text-right tabular-nums">
                  {r.salaryToDate === "?"
                    ? "?"
                    : money(r.salaryToDate, data.currency)}
                </td>
                <td className="px-3 py-2">{r.trainingThatWeek}</td>
                <td className="px-3 py-2">
                  <BotonDeBorrado
                    onConfirmar={() => borrar.mutate(r.id)}
                    disabled={borrar.isPending}
                    title={tx(
                      "Borrar este intento: como si nunca hubiera llegado a la lista",
                    )}
                    className="min-h-6 rounded border border-[var(--border)] px-2 py-0.5 text-[10px] text-[var(--muted)] hover:border-[var(--negative)] hover:text-[var(--negative)] disabled:opacity-50"
                  >
                    {tx("Borrar")}
                  </BotonDeBorrado>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function BalanceTable({
  data,
  currency,
}: {
  data: PlayerBalanceRow[];
  currency: string;
}) {
  const [editing, setEditing] = useState<number | null>(null);
  // Etapa que se está atribuyendo a mano, si alguna. Solo se abre para etapas
  // cerradas: de la plantilla de hoy los datos vienen de Hattrick.
  const [editando, setEditando] = useState<PlayerBalanceRow | null>(null);
  const qc = useQueryClient();
  const setManual = useMutation({
    mutationFn: ({
      htPlayerId,
      price,
    }: {
      htPlayerId: number;
      price: number;
    }) => api.setManualPurchasePrice(TEAM_ID, htPlayerId, price),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["player-balance", TEAM_ID] });
      setEditing(null);
    },
  });

  // 43 columnas exactas, en este orden, pedidas explícitamente 2026-08-05
  // tras confirmar la fórmula de ROI. Cambio de opinión, mismo día: "Fecha
  // de venta" pasa a ser la primera columna y el orden por defecto (en vez
  // de "Fecha de compra").
  const columns: Column<PlayerBalanceRow>[] = [
    {
      key: "soldAt",
      header: tx("Fecha de venta"),
      align: "right",
      value: (r) => (r.soldAt ? new Date(r.soldAt).getTime() : -Infinity),
      render: (r) => <span className="tabular-nums">{date(r.soldAt)}</span>,
    },
    {
      key: "htPlayerId",
      header: "ID",
      raw: true,
      align: "right",
      value: (r) => r.htPlayerId,
      render: (r) => (
        <span className="tabular-nums">
          {r.htPlayerId}
          {r.htPlayerIdIsTransfer ? "*" : ""}
        </span>
      ),
    },
    {
      key: "name",
      header: tx("Jugador"),
      align: "left",
      value: (r) => r.name,
      // Sin ficha en Hattrick no hay adonde enlazar: el numero es el de la
      // transferencia, no el del jugador.
      render: (r) =>
        r.htPlayerIdIsTransfer ? (
          <span>{r.name}</span>
        ) : (
          <PlayerLink htPlayerId={r.htPlayerId} name={r.name} />
        ),
    },
    {
      key: "listingCount",
      header: tx("Intentos venta"),
      align: "right",
      value: (r) => r.listingCount,
    },
    {
      key: "nativeCountry",
      header: tx("País origen"),
      align: "left",
      value: (r) => r.nativeCountry,
      render: (r) => (
        <CountryCell
          code={r.nativeCountryCode}
          country={r.nativeCountry}
          compact
        />
      ),
    },
    {
      key: "character",
      header: tx("Carácter"),
      align: "left",
      value: (r) => r.character,
    },
    skillCol(
      "experience",
      "Experiencia",
      (r) => r.experienceAtPurchase,
      (r) => r.experienceAtSale,
    ),
    intCol("leadershipAtPurchase", "Liderazgo", (r) => r.leadershipAtPurchase),
    skillCol(
      "form",
      "Forma",
      (r) => r.formAtPurchase,
      (r) => r.formAtSale,
    ),
    skillCol(
      "stamina",
      "Resistencia",
      (r) => r.staminaAtPurchase,
      (r) => r.staminaAtSale,
    ),
    skillCol(
      "keeper",
      terminoOficial("habilidades", "keeper", "Portería"),
      (r) => r.keeperAtPurchase,
      (r) => r.keeperAtSale,
    ),
    skillCol(
      "defending",
      terminoOficial("habilidades", "defending", "Defensa"),
      (r) => r.defendingAtPurchase,
      (r) => r.defendingAtSale,
    ),
    skillCol(
      "playmaking",
      terminoOficial("habilidades", "playmaking", "Jugadas"),
      (r) => r.playmakingAtPurchase,
      (r) => r.playmakingAtSale,
    ),
    skillCol(
      "winger",
      terminoOficial("habilidades", "winger", "Lateral"),
      (r) => r.wingerAtPurchase,
      (r) => r.wingerAtSale,
    ),
    skillCol(
      "passing",
      terminoOficial("habilidades", "passing", "Pases"),
      (r) => r.passingAtPurchase,
      (r) => r.passingAtSale,
    ),
    skillCol(
      "scoring",
      terminoOficial("habilidades", "scoring", "Anotación"),
      (r) => r.scoringAtPurchase,
      (r) => r.scoringAtSale,
    ),
    skillCol(
      "setPieces",
      "BP",
      (r) => r.setPiecesAtPurchase,
      (r) => r.setPiecesAtSale,
    ),
    {
      key: "specialty",
      header: tx("Especialidad"),
      align: "left",
      value: (r) => r.specialty,
      render: (r) => <Specialty specialty={r.specialty} />,
    },
    skillCol(
      "tsi",
      "TSI",
      (r) => r.tsiAtPurchase,
      (r) => r.tsiAtSale,
    ),
    {
      key: "purchasedAt",
      header: tx("Fecha de compra"),
      align: "right",
      value: (r) =>
        r.purchasedAt ? new Date(r.purchasedAt).getTime() : -Infinity,
      render: (r) => (
        <span className="tabular-nums">{date(r.purchasedAt)}</span>
      ),
    },
    {
      key: "isAcademyGraduate",
      header: tx("Origen"),
      align: "left",
      value: (r) =>
        r.originUnknown
          ? tx("Sin origen conocido")
          : r.isAcademyGraduate
            ? "Canterano"
            : "Comprado",
    },
    {
      key: "ageAtPurchase",
      header: tx("Edad de compra"),
      align: "right",
      value: (r) => (r.ageAtPurchase === "?" ? -Infinity : r.ageAtPurchase),
      render: (r) => (
        <span className="tabular-nums">{formatAgeYD(r.ageAtPurchase)}</span>
      ),
    },
    {
      key: "purchasePrice",
      header: tx("Precio compra"),
      align: "right",
      value: (r) => r.purchasePrice ?? -1,
      render: (r) => {
        if (r.purchasePrice != null) {
          return (
            <span className="tabular-nums">
              {money(r.purchasePrice, currency)}
              {r.isPurchasePriceManual && (
                <span className="text-[var(--muted)]"> {tx("(manual)")}</span>
              )}
              {/* Un canterano no se compró: lo que se ve es lo que costó
                  subirlo al primer equipo. Decirlo evita leer esa cifra como
                  un fichaje que nunca hubo. */}
              {r.isAcademyGraduate && r.promotionCost > 0 && (
                <span className="text-[var(--muted)]"> {tx("(ascenso)")}</span>
              )}
            </span>
          );
        }
        if (editing === r.htPlayerId) {
          return (
            <ManualPriceForm
              onSave={(price) =>
                setManual.mutate({ htPlayerId: r.htPlayerId, price })
              }
              onCancel={() => setEditing(null)}
              saving={setManual.isPending}
            />
          );
        }
        return (
          <button
            className="text-xs text-[var(--accent)] underline"
            onClick={() => setEditing(r.htPlayerId)}
          >
            {tx("Escribir precio")}
          </button>
        );
      },
    },
    intCol(
      "daysSincePurchase",
      tx("Días desde la compra"),
      (r) => r.daysSincePurchase,
    ),
    {
      key: "agentPct",
      header: tx("% agente"),
      align: "right",
      value: (r) => r.agentPct ?? -1,
      render: (r) => (
        <span className="tabular-nums">
          {r.agentPct != null ? `${(r.agentPct * 100).toFixed(2)}%` : "-"}
        </span>
      ),
    },
    {
      key: "editar",
      header: "",
      align: "left",
      value: () => 0,
      // Solo para etapas cerradas: de quien sigue en la plantilla los datos
      // vienen de Hattrick y no se teclean.
      render: (r) =>
        r.stintId != null && r.soldAt ? (
          <button
            onClick={(e) => {
              e.stopPropagation();
              setEditando(r);
            }}
            className="rounded border border-[var(--border)] px-2 py-0.5 text-[10px] text-[var(--muted)] hover:border-[var(--accent)]"
            title={tx(
              "Atribuir a mano lo que falta, o sacar esta etapa de los cálculos",
            )}
          >
            {tx("Editar")}
          </button>
        ) : null,
    },
    {
      key: "gamesWithUs",
      header: tx("Partidos con nosotros"),
      align: "right",
      // Fija la comisión que nos toca si alguien lo revende. "?" mientras el
      // censo no haya pasado por él: contarlo exige leer la alineación de
      // cada partido de su etapa.
      value: (r) => (typeof r.gamesWithUs === "number" ? r.gamesWithUs : -1),
      render: (r) =>
        typeof r.gamesWithUs === "number" ? (
          <span className="tabular-nums">{r.gamesWithUs}</span>
        ) : (
          <span
            className="text-[var(--muted)]"
            title={tx(
              "Sin conteo verificable para esta etapa. El signo ? nunca significa cero: puede faltar el identificador real del jugador, la fecha inicial o un recuento pendiente.",
            )}
          >
            ?
          </span>
        ),
    },
    {
      key: "salaryTotal",
      header: tx("Salario acum."),
      align: "right",
      value: (r) => r.salaryTotal,
      // Tres estados, no dos (2026-09-04). Lo normal es tenerlo medido semana
      // a semana; para quien entró y salió entre dos sincronizaciones el dato
      // sigue llegando de la ficha del jugador. Y para quien pasó por el club
      // ANTES de que existiera Hattrick Lens no hay ni lo uno ni lo otro: ahí se
      // calcula a partir de su TSI y su edad, y se marca con «≈» para que no
      // se confunda con lo medido. Antes esa casilla era un "?" y su coste
      // entraba como 0, que inflaba el saldo.
      render: (r) =>
        r.salarySource === "observado" && r.salaryKnown ? (
          <span className="tabular-nums">{money(r.salaryTotal, currency)}</span>
        ) : r.salarySource === "estimado" ? (
          <span
            className="tabular-nums text-[var(--muted)]"
            title={tx(
              "Su etapa es anterior a Hattrick Lens, así que nadie anotó lo que cobraba y Hattrick no lo publica hacia atrás. Esta cifra sale de su TSI y su edad. Con el selector «Sin estimaciones» puedes dejarlo fuera.",
            )}
          >
            ≈ {money(r.salaryTotal, currency)}
          </span>
        ) : (
          <span
            className="text-[var(--muted)]"
            title={tx(
              "De este jugador no se guardó ningún salario, Hattrick tampoco lo reporta y no hay TSI con el que calcularlo. Su coste no se puede saber, así que el saldo sale mejor de lo que fue.",
            )}
          >
            ?
          </span>
        ),
    },
    {
      key: "salePrice",
      header: tx("Precio venta"),
      align: "right",
      value: (r) => r.salePrice ?? -1,
      render: (r) => (
        <span className="tabular-nums">
          {r.salePrice != null ? money(r.salePrice, currency) : "-"}
          {r.isDepartureWithoutSale && (
            <span className="text-[var(--muted)]"> {tx("(despedido)")}</span>
          )}
        </span>
      ),
    },
    {
      key: "derivedTrainingSkill",
      header: tx("Habilidad entrenada"),
      align: "left",
      value: (r) => r.derivedTrainingSkill ?? "",
      render: (r) =>
        r.derivedTrainingSkill
          ? tx(r.derivedTrainingSkill)
          : tx("Sin resolver"),
    },
    {
      key: "derivedTrainingLevels",
      header: tx("Niveles subidos"),
      align: "right",
      value: (r) => r.derivedTrainingLevels ?? -1,
      render: (r) =>
        r.derivedTrainingLevels != null ? (
          <span className="tabular-nums">
            {number(r.derivedTrainingLevels)}
          </span>
        ) : (
          "-"
        ),
    },
    {
      key: "derivedTrainingMethod",
      header: tx("Método de asignación"),
      align: "left",
      value: (r) => r.derivedTrainingMethodLabel,
    },
    {
      key: "trainingAtSale",
      header: tx("Entrenamiento del club en venta"),
      align: "left",
      value: (r) => r.trainingAtSale ?? "",
    },
    {
      key: "commissionAmount",
      header: tx("Comisiones"),
      align: "right",
      value: (r) => (r.commissionAmount === "?" ? -1 : r.commissionAmount),
      render: (r) => (
        <span className="tabular-nums">
          {r.commissionAmount === "?"
            ? "?"
            : money(r.commissionAmount, currency)}
        </span>
      ),
    },
    {
      key: "saldo",
      header: tx("Ganancia"),
      align: "right",
      value: (r) => r.saldo ?? 0,
      render: (r) => (
        <span
          className={
            r.saldo == null
              ? "text-[var(--muted)]"
              : r.saldo >= 0
                ? "font-medium tabular-nums text-[var(--positive)]"
                : "font-medium tabular-nums text-[var(--danger)]"
          }
        >
          {r.saldo != null ? money(r.saldo, currency) : "-"}
        </span>
      ),
    },
    {
      key: "saldoPerDeltaTsi",
      header: tx("Ganancia / Δ TSI"),
      align: "right",
      value: (r) =>
        r.saldoPerDeltaTsi === "?" ? -Infinity : r.saldoPerDeltaTsi,
      render: (r) => (
        <span className="tabular-nums">
          {r.saldoPerDeltaTsi === "?"
            ? "?"
            : money(r.saldoPerDeltaTsi, currency)}
        </span>
      ),
    },
    {
      key: "destinationCountry",
      header: tx("País destino"),
      align: "left",
      value: (r) => (r.isSold ? r.destinationCountry : tx("Sin destino")),
      render: (r) =>
        r.isSold ? (
          <CountryCell
            code={r.destinationCountryCode}
            country={r.destinationCountry}
            compact
          />
        ) : (
          <span className="whitespace-nowrap text-xs text-[var(--muted)]">
            {tx("Sin destino · despedido")}
          </span>
        ),
    },
  ];

  return (
    <>
      <DataTable
        conFiltro
        emptyMessage={tx("Ninguna venta registrada todavía.")}
        rows={data}
        columns={columns}
        // Por ETAPA, no por jugador: quien paso dos veces por el club tiene
        // dos filas y compartirian identificador.
        rowKey={(r) => r.stintId ?? r.htPlayerId}
        initialSort="soldAt"
        filterPlaceholder={tx("Filtrar jugadores…")}
        sinPartir
      />
      {editando && (
        <EditarEtapa
          fila={editando}
          onCerrar={() => setEditando(null)}
          onGuardado={() =>
            qc.invalidateQueries({ queryKey: ["player-balance"] })
          }
        />
      )}
    </>
  );
}

function ManualPriceForm({
  onSave,
  onCancel,
  saving,
}: {
  onSave: (price: number) => void;
  onCancel: () => void;
  saving: boolean;
}) {
  const [value, setValue] = useState("");
  const parsed = Number(value);
  const isValid = value.trim() !== "" && Number.isFinite(parsed) && parsed >= 0;

  return (
    <div className="flex items-center justify-end gap-1">
      <input
        type="number"
        min={0}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={tx("precio")}
        className="w-24 rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-right text-xs"
        autoFocus
      />
      <button
        className="rounded border border-[var(--border)] px-1.5 py-0.5 text-xs disabled:opacity-50"
        disabled={!isValid || saving}
        onClick={() => onSave(Math.round(parsed))}
      >
        {tx("Guardar")}
      </button>
      <button className="text-xs text-[var(--muted)]" onClick={onCancel}>
        {tx("Cancelar")}
      </button>
    </div>
  );
}
