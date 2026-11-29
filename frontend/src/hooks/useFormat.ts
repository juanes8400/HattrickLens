import i18n from "../i18n";

// Separador de miles: punto en español y coma en inglés (2026-09-16, pedido
// del usuario). No sale del locale del navegador sino del idioma elegido,
// que es lo que el usuario está leyendo. Los decimales no cambian: punto
// siempre, en todos los idiomas.
//
// UNA ENTRADA POR IDIOMA, Y NO «SI EMPIEZA POR EN» (2026-09-21, al añadir el
// italiano). Con dos idiomas la bifurcación acertaba, pero era una moneda al
// aire: el italiano escribe como el español y habría acertado sola, mientras
// que el francés o el sueco separan con un espacio fino y habrían salido mal
// sin que nadie tocara nada. Cada idioma dice el suyo, y añadir uno obliga a
// decidirlo.
// El polaco separa los miles con un espacio (2026-10-03). Va duro y no
// partible (U+00A0) para que «1 234 567» no se corte a final de renglón
// y se lea como dos cifras.
const MILES: Record<string, string> = {
  es: ".",
  en: ",",
  it: ".",
  de: ".",
  pl: "\u00a0",
};
const separadorDeMiles = () => MILES[idiomaDeLaApp()] ?? ".";

/** El código del idioma elegido, a secas: «es-ES» y «es» son el mismo. */
const idiomaDeLaApp = () => (i18n.language || "es").slice(0, 2);

/** Cómo escribe cada idioma un ordinal. Tres formas distintas y ninguna
 *  deducible de las otras: «3º» (español e italiano), «3rd» (inglés) y «3.»
 *  (alemán, con punto y sin nada más). Por eso es una tabla y no un `if`:
 *  el alemán entró en 2026-09-29 y habría salido «3º» sin que nadie lo
 *  notara, porque no rompe nada, sólo está mal escrito. */
const ORDINAL: Record<string, "masculino" | "sufijo" | "punto"> = {
  es: "masculino",
  it: "masculino",
  en: "sufijo",
  de: "punto",
  pl: "punto",
};

export const number = (v: number) =>
  Math.round(v)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, separadorDeMiles());

/** El ordinal como se dice en cada idioma: «3º», «3rd» y «3.».
 *
 *  Un número con decimales no es un ordinal: «1.44º» en español es la
 *  posición media de la simulación y se escribe así, pero «1.44th» no
 *  existe en inglés, así que allí va el número solo. En alemán tampoco,
 *  por lo mismo. */
export const ordinal = (v: number | string) => {
  const n = Number(v);
  const forma = ORDINAL[idiomaDeLaApp()] ?? "masculino";
  if (forma === "masculino") return `${v}º`;
  if (!Number.isFinite(n) || !Number.isInteger(n)) return String(v);
  if (forma === "punto") return `${v}.`;
  const resto = Math.abs(n) % 100;
  if (resto >= 11 && resto <= 13) return `${v}th`;
  const sufijo = { 1: "st", 2: "nd", 3: "rd" }[Math.abs(n) % 10] ?? "th";
  return `${v}${sufijo}`;
};

// Una cifra que puede llegar como número o como texto: un TSI es 207890 y un
// nivel de confianza es «Excelente». Los enteros se formatean; el texto pasa
// tal cual. Existe porque los feeds de cambios pintaban `String(valor)` y se
// veía «207890 ▼ 177190 (-30.700)»: el delta con separador y los extremos sin
// él, en el mismo renglón (2026-09-04).
export const cifra = (v: string | number | boolean | null | undefined) =>
  typeof v === "number"
    ? Number.isInteger(v)
      ? number(v)
      : v.toFixed(2)
    : String(v ?? "");

export const money = (v: number, currency = "") =>
  `${number(v)}${currency ? ` ${currency}` : ""}`;

// Política numérica de Hattrick Lens (2026-08-14): los valores decimales usan
// punto, nunca la coma dependiente del locale del navegador. Desde la 8.14.0
// (regla del usuario: «dos decimales en toda la app a menos que sea número
// entero por naturaleza»), dos decimales: 3.50 semanas, 10.99 puntos.
export const decimal = (v: number, digits = 2) => Number(v).toFixed(digits);

// Para tooltips y métricas genéricas. Dos decimales, como en toda la app
// (8.14.0, regla del usuario: «dos decimales en toda la app a menos que sea
// número entero por naturaleza»); un valor entero se escribe entero.
export const metric = (v: number, digits = 2) => {
  const value = Number(v);
  if (Number.isInteger(value)) return number(value);
  return value.toFixed(digits);
};

// La edad, UN formato para toda la aplicación (2026-09-13, pedido del
// usuario): «17;003». Salía «28.101» en Jugadores y Posiciones --que se lee
// como un decimal-- y «15;088» en Juveniles.
export const htAge = (years: number, days: number) =>
  `${years};${String(days).padStart(3, "0")}`;

/** Lo mismo para una edad que ya llega del servidor como texto: «28.101» o
 *  «28;101». Lo que no se entienda pasa tal cual. */
export const htAgeTexto = (edad: string) => {
  const m = /^(\d+)[.;](\d+)$/.exec(edad.trim());
  return m ? htAge(Number(m[1]), Number(m[2])) : edad;
};

/** «1 jugador», «3 jugadores». Nunca «jugador(es)». */
export const plural = (n: number, singular: string, plural: string) =>
  `${number(n)} ${n === 1 ? singular : plural}`;

// Formato de fecha único para TODA la herramienta, pedido explícitamente
// 2026-08-05: dd/mm/yyyy con ceros a la izquierda, Intl.toLocaleDateString
// con locale "es-CO" da d/m/yyyy (sin ceros), que no es lo pedido.
/**
 * Toda fecha que sale del backend está en UTC. Las que llegan sin marca de
 * zona ("2026-08-19T22:10:00") las interpretaría el navegador como hora
 * local, que es justo el error que hacía ver un partido de Copa siete horas
 * más tarde de lo real. Añadir la Z que falta lo convierte a la hora del
 * usuario correctamente.
 */
export const parseUtc = (iso: string) =>
  new Date(/(?:Z|[+-]\d{2}:\d{2})$/i.test(iso) ? iso : `${iso}Z`);

export const date = (iso: string | null | undefined) => {
  // Una fecha que falta es una raya. Aquí había una coma, y como este
  // formateador lo usa media aplicación, era la FUENTE de las comas sueltas
  // que se fueron arreglando una a una en las celdas (2026-08-30 y 08-31):
  // se estaban tapando los síntomas mientras el origen seguía en pie.
  if (!iso) return "-";
  // Una fecha SIN hora es un día, no un instante (2026-09-13). Pasada por
  // `parseUtc` era la medianoche UTC, que en Colombia cae el día anterior: el
  // partido de Copa del 26/08 salía el 25/08, en la tarjeta y en el Historial.
  const soloDia = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (soloDia) return `${soloDia[3]}/${soloDia[2]}/${soloDia[1]}`;
  const d = parseUtc(iso);
  if (Number.isNaN(d.getTime())) return "-";
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}/${d.getFullYear()}`;
};

/** Cuánto hace, en el idioma de la app (traducción 2026-09-15; en español
 *  dice lo mismo de siempre: «nunca», «ahora», «hace 3 h»). */
export const relative = (iso: string | null) => {
  if (!iso) return i18n.t("formato.nunca", "nunca");
  const then = parseUtc(iso).getTime();
  const mins = Math.round((Date.now() - then) / 60000);
  if (mins < 1) return i18n.t("formato.ahora", "ahora");
  if (mins < 60)
    return i18n.t("formato.haceMin", "hace {{n}} min", { n: mins });
  const h = Math.round(mins / 60);
  return h < 24
    ? i18n.t("formato.haceH", "hace {{n}} h", { n: h })
    : i18n.t("formato.haceD", "hace {{n}} d", { n: Math.round(h / 24) });
};

/** Un porcentaje con la politica de la casa: decimales con PUNTO.
 *
 *  Existia disperso como `toLocaleString("es", {...})`, que da coma decimal
 *  --exactamente lo que la politica de arriba prohibe-- y ademas mezclaba
 *  tres criterios de idioma distintos por la aplicacion (2026-08-31). */
export const percent = (v: number, digits = 2) => `${decimal(v, digits)}%`;

/** Cifras grandes abreviadas para los ejes: «2.4 M» en vez de «2400000».
 *  Sin `Intl`, que en espanol devuelve coma decimal. */
export const compact = (v: number) => {
  const abs = Math.abs(v);
  if (abs >= 1_000_000) return `${decimal(v / 1_000_000)} M`;
  if (abs >= 1_000) return `${decimal(v / 1_000)} mil`;
  return number(v);
};

/** Fecha y hora en el formato de la casa. La unica del codigo que se
 *  formateaba con `toLocaleString()` SIN idioma usaba el del navegador de
 *  quien mira: en un navegador en ingles la pantalla de Uso mostraba
 *  «8/31/2026, 4:12:00 PM» mientras el resto de la app iba en espanol. */
export const dateTime = (iso: string | null | undefined) => {
  if (!iso) return "-";
  const d = parseUtc(iso);
  if (Number.isNaN(d.getTime())) return "-";
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  return `${date(iso)} ${hh}:${mm}`;
};
