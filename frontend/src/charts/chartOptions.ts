import type { EChartsOption } from "echarts";
import { decimal, metric, number } from "../hooks/useFormat";
import { tx } from "../i18n/tx";

/** Horizontal bars, the most common shape in this product. */
export function barOption(
  labels: string[],
  values: number[],
  name: string,
): EChartsOption {
  return {
    xAxis: { type: "value", splitLine: { lineStyle: { opacity: 0.15 } } },
    yAxis: {
      type: "category",
      data: labels,
      inverse: true,
      axisLabel: { width: 150, overflow: "truncate" },
    },
    series: [
      {
        type: "bar",
        name,
        data: values,
        barMaxWidth: 18,
        itemStyle: { borderRadius: 3 },
      },
    ],
    tooltip: { trigger: "item" },
  };
}

/** Desviación típica muestral. Cero con menos de dos datos. */
function desviacion(xs: number[]): number {
  if (xs.length < 2) return 0;
  const media = xs.reduce((a, b) => a + b, 0) / xs.length;
  const v = xs.reduce((a, b) => a + (b - media) ** 2, 0) / (xs.length - 1);
  return Math.sqrt(v);
}

function cuartil(ordenados: number[], q: number): number {
  const i = (ordenados.length - 1) * q;
  const bajo = Math.floor(i);
  const alto = Math.ceil(i);
  return ordenados[bajo]! + (ordenados[alto]! - ordenados[bajo]!) * (i - bajo);
}

/** El ancho de campana del kernel, por la regla de Silverman.
 *
 *  Se toma la menor de las dos escalas --desviación típica y rango
 *  intercuartílico-- porque un solo error enorme infla la primera y
 *  aplanaría toda la curva.
 *
 *  EL SUELO SON DOS DÉCIMAS DE SEMANA, el doble de la resolución del dato
 *  (el backend manda los errores con un decimal). Más fino que eso dibujaría
 *  un pico por cada observación y la curva dejaría de suavizar nada; y con
 *  una o dos subidas, que es lo normal al principio, no hay dispersión de la
 *  que deducir un ancho, así que manda el suelo.
 */
export function anchoDeKernel(errores: number[], suelo = 0.2): number {
  if (errores.length < 2) return suelo;
  const ord = [...errores].sort((a, b) => a - b);
  const escalas = [
    desviacion(errores),
    (cuartil(ord, 0.75) - cuartil(ord, 0.25)) / 1.349,
  ].filter((x) => x > 0);
  if (escalas.length === 0) return suelo;
  return Math.max(
    suelo,
    0.9 * Math.min(...escalas) * errores.length ** (-1 / 5),
  );
}

/** En qué se mide el error, y con ello lo fino que se dibuja y se cuenta. */
export interface EscalaDelError {
  /** El ancho mínimo de la campana: lo más fino que distingue el dato. */
  suelo: number;
  /** Lo que el eje abarca como poco a cada lado del cero. */
  minimo: number;
  /** Desde qué distancia deja de ser «lo previsto». */
  clavado: number;
  decimales: number;
  textos: () => {
    serie: string;
    densidad: string;
    clavado: string;
    mas: (v: string) => string;
    menos: (v: string) => string;
  };
}

const EN_SEMANAS: EscalaDelError = {
  suelo: 0.2,
  minimo: 1,
  clavado: 0.05,
  decimales: 2,
  textos: () => ({
    serie: tx("Subidas por semana"),
    densidad: tx("subidas por semana"),
    clavado: tx("en la semana prevista"),
    mas: (v0) => tx("{{v0}} semana(s) MÁS de lo previsto", { v0 }),
    menos: (v0) => tx("{{v0}} semana(s) menos de lo previsto", { v0 }),
  }),
};

/** El error de la Experiencia (2026-12-21, pedido del usuario): su tabla
 *  predice puntos y no semanas. El suelo son 3,5 puntos, un partido de liga:
 *  una subida llega siempre con un partido, así que más fino que eso no hay
 *  nada que distinguir. */
export const EN_PUNTOS_DE_EXPERIENCIA: EscalaDelError = {
  suelo: 3.5,
  minimo: 10,
  clavado: 0.5,
  decimales: 1,
  textos: () => ({
    serie: tx("Subidas por punto"),
    densidad: tx("subidas por punto"),
    clavado: tx("con los puntos previstos"),
    mas: (v0) => tx("{{v0}} puntos MÁS de lo previsto", { v0 }),
    menos: (v0) => tx("{{v0}} puntos menos de lo previsto", { v0 }),
  }),
};

/** El reparto del error de una fórmula, centrado en el cero.
 *
 *  2026-11-01, pedido del usuario: «Transparencia / Entrenamiento debe tener
 *  un histograma de error, sería bonito».
 *
 *  CON SIGNO Y CENTRADO EN EL CERO, y eso es lo único que lo hace valer algo:
 *  el error absoluto ya está arriba, en la media y el máximo, y un histograma
 *  de valores absolutos no dice nada que esos dos números no digan. Con signo
 *  sí: lo de la izquierda son subidas que costaron MÁS de lo previsto y lo de
 *  la derecha, menos. Un montón corrido a un lado es un sesgo, y se ve de un
 *  golpe.
 *
 *  SIN REDONDEAR, CON KERNEL (2026-11-03, pedido del usuario). Antes esto era
 *  una cubeta por semana entera y cada error se metía en la suya con
 *  `Math.round`: el backend manda los errores con un decimal y el dibujo los
 *  tiraba, así que un −1,4 y un −0,6 --que no se parecen-- salían en la misma
 *  barra, y un −0,5 y un −0,4 en barras distintas. Ahora cada subida va en su
 *  decimal exacto: la curva es la suma de una campana gaussiana por
 *  observación (ver `anchoDeKernel`) y debajo, en la línea del cero, está la
 *  marca de cada subida en su sitio. El área bajo la curva es el número de
 *  subidas, así que el eje se lee en «subidas por semana de error».
 *
 *  LAS MARCAS DE ABAJO NO SON DECORACIÓN: con cuatro o cinco subidas la curva
 *  es más ancho de campana que dato, y las marcas son lo que impide leerla
 *  como si hubiera una población detrás.
 *
 *  NO SIRVE PARA AJUSTAR NADA. Enseña el error de una fórmula externa sobre
 *  los pops confirmados; los coeficientes son del Manual y no se tocan con
 *  esto. Prohibido expresamente por el usuario el 2026-08-14.
 */
export function histogramaDeErrorOption(
  errores: number[],
  escala: EscalaDelError = EN_SEMANAS,
): EChartsOption {
  const textos = escala.textos();
  const datos = errores.filter((e) => Number.isFinite(e));
  const h = anchoDeKernel(datos, escala.suelo);
  // El eje se estira dos campanas más allá del error más grande para que la
  // cola no salga cortada por el borde, y nunca baja de una semana: un eje
  // de ±0,3 haría parecer enorme un error diminuto.
  const extremo = Math.max(escala.minimo, ...datos.map((e) => Math.abs(e)));
  const limite = Math.ceil((extremo + 2 * h) * 10) / 10;
  const PASOS = 161;
  const xs = Array.from(
    { length: PASOS },
    (_, i) => -limite + (2 * limite * i) / (PASOS - 1),
  );
  const curva = xs.map((x) => [
    Number(x.toFixed(3)),
    Number(
      (
        datos.reduce((a, e) => a + Math.exp(-0.5 * ((x - e) / h) ** 2), 0) /
        (h * Math.sqrt(2 * Math.PI))
      ).toFixed(4),
    ),
  ]);
  const cifra = (v: number) => decimal(v, escala.decimales);
  const firmado = (v: number) => (v > 0 ? `+${cifra(v)}` : cifra(v));
  return {
    grid: { left: 8, right: 8, top: 24, bottom: 24, containLabel: true },
    xAxis: {
      type: "value",
      min: -limite,
      max: limite,
      axisLabel: { fontSize: 10, formatter: (v: number) => firmado(v) },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    yAxis: {
      type: "value",
      min: 0,
      // Ya no son subidas contadas de una en una sino densidad, así que un
      // valor intermedio SÍ significa algo y el eje puede partirse.
      splitLine: { lineStyle: { opacity: 0.15 } },
      // Con decimales: el formato de serie redondea a entero y, siendo una
      // densidad, el eje salía con el mismo número repetido.
      axisLabel: { fontSize: 10, formatter: (v: number) => metric(v) },
    },
    series: [
      {
        type: "line",
        name: textos.serie,
        data: curva,
        smooth: true,
        symbol: "none",
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.18 },
        markLine: {
          silent: true,
          symbol: "none",
          label: { show: false },
          lineStyle: { type: "dashed", opacity: 0.5 },
          data: [{ xAxis: 0 }],
        },
      },
      {
        type: "scatter",
        name: tx("Cada subida"),
        // En la línea del cero, una marca por subida y en su decimal.
        data: datos.map((e) => [e, 0]),
        symbol: "rect",
        symbolSize: [2, 9],
        itemStyle: { opacity: 0.85 },
      },
    ],
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "line" },
      formatter: (p: unknown) => {
        const partes = (Array.isArray(p) ? p : [p]) as {
          seriesType?: string;
          value?: number[];
        }[];
        const punto = partes.find((x) => x.seriesType === "line");
        const x = Number(punto?.value?.[0] ?? 0);
        const alto = Number(punto?.value?.[1] ?? 0);
        // Cuántas subidas REALES hay bajo la campana que se está señalando.
        // Sin esto el número de arriba es una densidad y no se puede atar a
        // ningún dato.
        const dentro = datos.filter((e) => Math.abs(e - x) <= h / 2);
        const frase =
          Math.abs(x) < escala.clavado
            ? textos.clavado
            : x < 0
              ? textos.mas(cifra(Math.abs(x)))
              : textos.menos(cifra(x));
        const cerca = tx("{{v0}} subida(s) entre {{v1}} y {{v2}}", {
          v0: dentro.length,
          v1: firmado(x - h / 2),
          v2: firmado(x + h / 2),
        });
        return `${frase}<br/>${decimal(alto, 2)} ${textos.densidad} · ${cerca}`;
      },
    },
  };
}

/** Radar for skill profiles. */
export function radarOption(
  indicators: { name: string; max: number }[],
  series: { name: string; value: number[] }[],
): EChartsOption {
  return {
    tooltip: {},
    legend:
      series.length > 1
        ? { bottom: 0, data: series.map((s) => s.name) }
        : undefined,
    // 55 % y no 60 %: con el radar en media columna, los nombres de los ejes
    // de los lados («Balón parado», «Resistencia») se salían por el borde.
    radar: { indicator: indicators, radius: "55%", splitNumber: 4 },
    series: [
      {
        type: "radar",
        data: series,
        areaStyle: { opacity: 0.15 },
        lineStyle: { width: 2 },
      },
    ],
  };
}

/** Serie(s) de tiempo, categoría en el eje X (fechas ya formateadas).
 * `dashed: true` en una serie la pinta como proyección (línea punteada,
 * sin símbolos) en vez de dato real, p.ej. la previsión de Resistencia
 * sobre el mismo eje que las habilidades observadas. `null` en `values`
 * deja un hueco real en la línea (semana sin dato), no la interpola. */
export function timelineOption(
  dates: string[],
  series: { name: string; values: (number | null)[]; dashed?: boolean }[],
): EChartsOption {
  return {
    legend: { bottom: 0, type: "scroll" },
    grid: { left: 48, right: 16, top: 24, bottom: 40, containLabel: true },
    xAxis: { type: "category", data: dates, boundaryGap: false },
    yAxis: { type: "value", splitLine: { lineStyle: { opacity: 0.15 } } },
    dataZoom: [{ type: "inside" }],
    tooltip: { trigger: "axis" },
    series: series.map((s) => ({
      name: s.name,
      type: "line",
      data: s.values,
      smooth: false,
      symbol: s.dashed ? "none" : "circle",
      symbolSize: 5,
      lineStyle: { width: 2, type: s.dashed ? "dashed" : "solid" },
    })),
  };
}

/** Marca de las dos series auxiliares que dibujan una zona sombreada. No son
 * datos: van fuera de la leyenda y fuera del tooltip. */
const BAND_PREFIX = "__banda";

/** Marca, en el `id`, de las series que sólo dibujan los tramos de una línea
 *  de «Mirar a». Llevan el MISMO nombre que su serie para que ECharts les dé
 *  su mismo color y la leyenda las encienda y apague juntas; por eso se
 *  reconocen por el id y no por el nombre. */
const TRAMO_PREFIX = "__tramo";

/** Por dónde se parte la línea de un grupo cuyo número de jugadores cambia.
 *
 *  `continuos` reparte los tramos de conteo fijo en dos series alternas: así
 *  dos tramos seguidos nunca están en la misma y la línea no los une. `puentes`
 *  son los saltos entre ellos, `[x, y]` del último punto de un tramo y del
 *  primero del siguiente, cerrados con `null`. Un salto desde una semana sin
 *  nadie no se dibuja: no hay de dónde saltar. */
export function tramosPorConteo(
  valores: (number | null)[],
  conteos: number[],
): {
  continuos: [(number | null)[], (number | null)[]];
  puentes: ([number, number] | null)[];
} {
  const pares: (number | null)[] = [];
  const nones: (number | null)[] = [];
  const saltos: ([number, number] | null)[] = [];
  let tramo = 0;
  valores.forEach((v, i) => {
    if (i > 0 && conteos[i] !== conteos[i - 1]) {
      tramo += 1;
      const antes = valores[i - 1];
      if (antes != null && v != null) saltos.push([i - 1, antes], [i, v], null);
    }
    pares.push(tramo % 2 === 0 ? v : null);
    nones.push(tramo % 2 === 1 ? v : null);
  });
  return { continuos: [pares, nones], puentes: saltos };
}

/** «Mirar a» (2026-11-17, decisión del usuario): las series de un grupo cuyo
 *  número de jugadores cambia de semana a semana.
 *
 *  Cuando llega alguien la media salta, y ese salto lo trae el fichaje, no el
 *  entrenamiento. Se dibuja punteado. Bajo cada semana, en el eje, cuántos
 *  jugadores entran en su media.
 *
 *  ECharts no estila una línea por tramos, así que cada serie va en cuatro:
 *  la de verdad, con sus puntos y su tooltip pero sin línea; dos que dibujan
 *  los tramos continuos alternos, y una con los puentes punteados. La
 *  referencia (`reference`, la plantilla entera) va entera y en gris.
 *
 *  6.10.0: varios grupos a la vez. Cada serie puede llevar sus `conteos`, y
 *  `filas` son las del eje, una por grupo y en su color. Con una sola fila,
 *  las series sin conteos propios usan el de esa fila. */
export function lineasDeUnGrupo(
  semanas: string[],
  series: {
    name: string;
    values: (number | null)[];
    reference?: boolean;
    /** Explícito para la línea del grupo: sin él, ECharts reparte la paleta
     *  por orden y el sombreado, que va delante, le quitaba su color. */
    color?: string;
    /** Cuántos entran en la media de esta serie cada semana. */
    conteos?: number[];
  }[],
  filas: { conteos: number[]; color?: string }[],
): EChartsOption {
  const auxiliar = {
    type: "line" as const,
    symbol: "none" as const,
    silent: true,
    connectNulls: false,
    emphasis: { disabled: true },
    tooltip: { show: false },
  };
  return {
    legend: {
      bottom: 0,
      type: "scroll",
      data: series.map((s) => s.name),
    },
    grid: { left: 48, right: 16, top: 24, bottom: 40, containLabel: true },
    xAxis: {
      type: "category",
      data: semanas,
      boundaryGap: false,
      axisLabel: {
        formatter: (valor: string, i: number) =>
          valor +
          filas
            .map((f, r) => `\n{f${r}|${f.conteos[i] ? f.conteos[i] : "–"}}`)
            .join(""),
        rich: Object.fromEntries(
          filas.map((f, r) => [
            `f${r}`,
            {
              fontWeight: "bold",
              lineHeight: 16,
              ...(f.color ? { color: f.color } : {}),
            },
          ]),
        ),
      },
    },
    yAxis: { type: "value", splitLine: { lineStyle: { opacity: 0.15 } } },
    dataZoom: [{ type: "inside" }],
    tooltip: withoutBandInTooltip(),
    series: series.flatMap((s, k): Record<string, unknown>[] => {
      if (s.reference) {
        return [
          {
            name: s.name,
            type: "line" as const,
            data: s.values,
            symbol: "circle",
            symbolSize: 4,
            color: "#94a3b8",
            lineStyle: { width: 2 },
          },
        ];
      }
      const conteos =
        s.conteos ?? (filas.length === 1 ? filas[0]?.conteos : undefined);
      const { continuos, puentes } = tramosPorConteo(
        s.values,
        conteos ?? s.values.map(() => 0),
      );
      const color = s.color ? { color: s.color } : {};
      return [
        {
          ...color,
          name: s.name,
          type: "line" as const,
          data: s.values,
          symbol: "circle",
          symbolSize: 5,
          lineStyle: { width: 2, opacity: 0 },
        },
        ...continuos.map((data, j) => ({
          ...auxiliar,
          ...color,
          id: `${TRAMO_PREFIX}-${k}-${j}`,
          name: s.name,
          data,
          lineStyle: { width: 2 },
        })),
        {
          ...auxiliar,
          ...color,
          id: `${TRAMO_PREFIX}-${k}-puente`,
          name: s.name,
          data: puentes,
          lineStyle: { width: 2, type: "dashed" as const, opacity: 0.75 },
        },
      ];
    }),
  };
}

/** Los colores del comparador de transferencias, compartidos por sus DOS
 *  graficas (2026-10-09).
 *
 *  Van explicitos porque antes no lo estaban: ECharts reparte su paleta por
 *  ORDEN DE SERIE, y la tira tiene dos series mientras la serie en el tiempo
 *  tiene tres --la media va primero--. El resultado era que, en dos graficas
 *  pegadas una encima de otra, el verde significaba «venta cerrada» arriba y
 *  «subasta abierta» abajo. Nadie lo escribio: lo decidio un indice.
 *
 *  Azul para lo provisional y verde para lo firme, que es el orden en que se
 *  leen: una puja todavia puede moverse, un precio pagado ya no. La media va
 *  en gris a proposito, para no competir con los datos que resume. */
/** El peso de un comparable que es EL MISMO JUGADOR. Espejo de
 *  `PESO_DEL_CLAVADO` del motor: si allí cambia, aquí también. */
const PESO_DEL_CLAVADO = 100;

/** El tamaño y la opacidad de un punto según su peso, en DOS escalones.
 *
 *  VIENE DE UNA RAMPA, `segunElParecido`, que mapeaba 75→100 sobre cuatro
 *  píxeles y dos canales a la vez (2026-10-09, pedido del usuario: «algún
 *  indicador de Se parece en la gráfica, puede ser puntos más pequeños,
 *  colores más suaves»). Tenía sentido con cinco pesos entre 75 y 100.
 *
 *  Con sólo dos desde el 2026-10-27 --100 el clavado, 90 el avalado-- la rampa
 *  los dejaba casi iguales: 6,4 px contra 8, opacidades 0,78 contra 1. En
 *  pantalla no se distinguían, así que el peso estaba dibujado y no se veía.
 *
 *  Ahora son dos escalones de verdad, como en el boceto: el clavado es el mismo
 *  jugador y se pinta grande y entero; el avalado sale en el comparador de
 *  Hattrick sin serlo, y se pinta pequeño y más suave.
 *
 *  EL COLOR NO ENTRA AQUÍ porque ya dice otra cosa --verde cerrada, azul puja
 *  abierta-- y dos significados en el mismo canal no se leen.
 *
 *  Y EL TAMAÑO SOLO NO BASTA (2026-11-01, pedido del usuario: «quiero que se
 *  diferencie mejor»). Con 11 px contra 5 hay que tener los dos delante para
 *  saber cuál es cuál: un punto suelto no dice nada, porque no hay con qué
 *  compararlo. Así que el peso va ahora por DOS canales, y el segundo es la
 *  FORMA: el idéntico es un disco lleno, el equivalente un aro hueco. Una
 *  forma se lee sola, sin vecino al lado, y sobrevive a la impresión en gris y
 *  al daltonismo, que el color no.
 *
 *  El aro sube de 5 a 6 px porque a 5 el hueco no se veía: quedaba un borrón
 *  del grosor del borde. Siguen siendo 5 px de diferencia, que es lo que la
 *  prueba exige. */
function segunElPeso(peso: number, base: number) {
  return (peso ?? PESO_DEL_CLAVADO) >= PESO_DEL_CLAVADO
    ? { symbolSize: base + 3, opacity: 1 }
    : { symbolSize: base - 2, opacity: 0.8 };
}

const VENTA_CERRADA = "#2fbf71";
const LINEA_DE_LA_MEDIA = "#94a3b8";

/** El disco del idéntico y el aro del equivalente, para las dos gráficas.
 *
 *  AQUÍ NO VALE `emptyCircle`, que es el símbolo hueco de ECharts y lo que
 *  parecía la respuesta: su centro no es transparente, es el `backgroundColor`
 *  del tema, y en ECharts eso es BLANCO salvo que se diga otra cosa. Medido en
 *  el navegador el 2026-11-01: el píxel del centro sale 255,255,255 sobre la
 *  tarjeta oscura, así que el aro pequeño se convertía en un punto blanco que
 *  gritaba más que el disco grande. Justo al revés de lo que tiene que decir.
 *
 *  Un círculo normal con el relleno en `transparent` y el borde en color sí deja
 *  ver la tarjeta por dentro, y se lee igual en claro y en oscuro.
 *
 *  La subasta abierta llevaba `emptyCircle` desde el principio, asi que tenia
 *  el mismo nucleo blanco sin que se notara, por grande y por azul. Pasa por
 *  la misma fabrica. */
function aro(color: string) {
  return {
    symbol: "circle",
    itemStyle: { color: "transparent", borderColor: color, borderWidth: 1.5 },
  } as const;
}

const DISCO = { symbol: "circle" } as const;
const ARO = aro(VENTA_CERRADA);

/** Sombrea el hueco entre dos líneas de la MISMA magnitud.
 *
 * ECharts no tiene una serie "banda", así que se apilan dos: una base
 * invisible a la altura de la línea de abajo y encima la diferencia, que es
 * la única con relleno. Por eso la base se calcula punto a punto con
 * `Math.min` en vez de fijar cuál de las dos va debajo, si se cruzaran, la
 * banda seguiría cubriendo el hueco real en lugar de invertirse.
 *
 * Una semana sin lectura en cualquiera de las dos deja hueco en la banda
 * también: sombrear ahí inventaría una diferencia que no se midió.
 */
export function bandBetween(
  a: (number | null)[],
  b: (number | null)[],
): Record<string, unknown>[] {
  const base: (number | null)[] = [];
  const gap: (number | null)[] = [];
  a.forEach((low, i) => {
    const high = b[i];
    if (low == null || high == null) {
      base.push(null);
      gap.push(null);
      return;
    }
    base.push(Math.min(low, high));
    gap.push(Math.abs(high - low));
  });
  const invisible = {
    type: "line" as const,
    stack: BAND_PREFIX,
    // Sin esto la banda se rompe en cuanto la base es negativa: ECharts apila
    // los valores positivos y los negativos por separado, así que el relleno
    // dejaba de arrancar en la base y arrancaba en el cero del eje. Se ve con
    // una proyección de caja que se va a números rojos, reportado el
    // 2026-08-19 sobre la gráfica de Economía.
    stackStrategy: "all" as const,
    symbol: "none" as const,
    silent: true,
    z: 1,
    lineStyle: { opacity: 0 },
    emphasis: { disabled: true },
    tooltip: { show: false },
  };
  return [
    { ...invisible, name: `${BAND_PREFIX}-base`, data: base },
    {
      ...invisible,
      name: `${BAND_PREFIX}-hueco`,
      data: gap,
      // Gris neutro y translúcido: funciona sobre el fondo claro y el oscuro,
      // y no compite con el color de ninguna de las dos líneas.
      areaStyle: { color: "rgba(148, 163, 184, 0.28)" },
    },
  ];
}

/** El número de un tooltip, con sus decimales cuando importan.
 *
 *  6.9.1 (2026-11-17, pedido del usuario: «recupera los decimales»). Este
 *  tooltip redondeaba todo a entero, y con «Mirar a» pasó a ser el de TODAS
 *  las gráficas de Habilidades: un Lateral medio de 3,67 salía como 4 y el
 *  coste por punto de TSI, 0,27, como 0. Por debajo de 100 --niveles, edad,
 *  coste por punto-- los decimales son el dato; por encima --sueldo, TSI,
 *  HTMS-- se queda como estaba, entero con separador de miles. */
export function valorDelTooltip(v: number): string {
  if (Math.abs(v) >= 100) return number(v);
  return String(Math.round(v * 10000) / 10000);
}

/** Quita del tooltip los puntos de las series auxiliares de `bandBetween` y
 *  de `lineasDeUnGrupo`. */
export function withoutBandInTooltip(): EChartsOption["tooltip"] {
  return {
    trigger: "axis",
    // El `params` de un tooltip de eje trae un punto por serie, incluidas las
    // dos de la banda; sin este filtro la caja mostraría "__banda-hueco".
    formatter: (params: unknown) => {
      const points = (Array.isArray(params) ? params : [params]) as {
        seriesName?: string;
        seriesId?: string;
        marker?: string;
        value?: unknown;
        axisValueLabel?: string;
      }[];
      // Y los tramos de «Mirar a», que repiten el punto de su serie.
      const real = points.filter(
        (p) =>
          !p.seriesName?.startsWith(BAND_PREFIX) &&
          !String(p.seriesId ?? "").startsWith(TRAMO_PREFIX),
      );
      if (real.length === 0) return "";
      const head = real[0]?.axisValueLabel ?? "";
      const rows = real.map(
        (p) =>
          `${p.marker ?? ""}${p.seriesName ?? ""}: <b>${
            p.value == null ? "-" : valorDelTooltip(Number(p.value))
          }</b>`,
      );
      return [head, ...rows].join("<br/>");
    },
  };
}

// Marca invisible para desambiguar un nodo del lado de gastos que se llama
// igual que uno del lado de ingresos (p.ej. "Otros" existe en ambos, tal como
// lo llama Hattrick). El sankey necesita nombres de nodo únicos; el
// formatter de abajo la retira antes de pintar la etiqueta, así que el
// rótulo visible queda idéntico al nombre real de Hattrick, sin prefijos
// inventados como "Gasto · ".
const NODE_DEDUP_MARK = "​";

/** Flujo de una lectura observada: ingresos → resultado semanal → gastos.
 * No recibe ni representa datos de forecast. */
export function economySankeyOption(
  income: { label: string; amount: number | null }[],
  costs: { label: string; amount: number | null }[],
  currency = "",
): EChartsOption {
  const hasPositiveAmount = (item: {
    label: string;
    amount: number | null;
  }): item is { label: string; amount: number } =>
    item.amount != null && item.amount > 0;
  const positiveIncome = income.filter(hasPositiveAmount);
  const positiveCosts = costs.filter(hasPositiveAmount);
  const incomeTotal = positiveIncome.reduce(
    (sum, item) => sum + item.amount,
    0,
  );
  const costsTotal = positiveCosts.reduce((sum, item) => sum + item.amount, 0);
  const balance = incomeTotal - costsTotal;
  // El nodo central ES el saldo: todo ingreso entra por la izquierda, todo
  // gasto sale por la derecha, y lo que sobra o falta en el medio es
  // exactamente el resultado de la semana, con nombre propio, no un "hub"
  // técnico sin significado.
  const hub = tx("Saldo de la semana");
  const incomeLabels = new Set(positiveIncome.map((item) => item.label));
  const costNode = (label: string) =>
    incomeLabels.has(label) ? `${label}${NODE_DEDUP_MARK}` : label;

  // La Caja no es un gasto ni un ingreso más: es la reserva del club
  // recibiendo el sobrante o cubriendo el déficit. Color propio y sólido, no
  // el degradado por defecto que comparte con los nodos de gasto.
  const CAJA_COLOR = "#f5a524";
  // EL NOMBRE DE LA CAJA, UNA SOLA VEZ (2026-09-26). El nodo se creaba con
  // `tx("Caja")` y los enlaces apuntaban al literal "Caja". En español los
  // dos son la misma palabra y coincidían de casualidad; en inglés el nodo se
  // llamaba «Cash» y el enlace buscaba «Caja», que no existe, así que el
  // diagrama se rompía. Era el fallo que reportó el usuario.
  const caja = tx("Caja");
  const cajaLinkStyle = { color: CAJA_COLOR, opacity: 0.55 };
  // Rojo si la semana pierde, verde si gana, gris si queda en cero.
  const colorDelSaldo =
    balance < 0 ? "#e5484d" : balance > 0 ? "#2fbf71" : "#8b8b93";

  const links = [
    ...positiveIncome.map((item) => ({
      source: item.label,
      target: hub,
      value: item.amount,
    })),
    ...positiveCosts.map((item) => ({
      source: hub,
      target: costNode(item.label),
      value: item.amount,
    })),
    ...(balance > 0
      ? [
          {
            source: hub,
            target: caja,
            value: balance,
            lineStyle: cajaLinkStyle,
          },
        ]
      : balance < 0
        ? [
            {
              source: caja,
              target: hub,
              value: Math.abs(balance),
              lineStyle: cajaLinkStyle,
            },
          ]
        : []),
  ];

  return {
    tooltip: {
      trigger: "item",
      valueFormatter: (value) => metric(Number(value)),
    },
    series: [
      {
        type: "sankey",
        data: [
          ...positiveIncome.map((item) => ({ name: item.label })),
          // EL SALDO CON SIGNO (2026-09-13, pedido del usuario). Con el nodo
          // sin color y sin cifra no se sabía si la semana ganaba o perdía:
          // ahora es rojo o verde y lleva el resultado encima, que es donde
          // ya mira el ojo.
          {
            name: hub,
            itemStyle: { color: colorDelSaldo },
            label: {
              position: "top",
              color: colorDelSaldo,
              fontSize: 12,
              fontWeight: 600,
              formatter: () =>
                `${tx("Saldo")}: ${balance > 0 ? "+" : balance < 0 ? "−" : ""}${number(Math.abs(balance))}${currency ? ` ${currency}` : ""}`,
            },
          },
          ...positiveCosts.map((item) => ({ name: costNode(item.label) })),
          ...(balance !== 0
            ? [{ name: caja, itemStyle: { color: CAJA_COLOR } }]
            : []),
        ],
        links,
        left: 12,
        // «Mantenimiento del estadio» no cabía en 130 y se cortaba.
        right: 170,
        // Sitio para la etiqueta del saldo, que va encima de su nodo.
        top: 32,
        bottom: 18,
        nodeWidth: 14,
        // Los nodos pequeños (comisiones, temporal) iban pegados y sus nombres
        // se montaban unos encima de otros.
        nodeGap: 14,
        draggable: false,
        lineStyle: { color: "gradient", curveness: 0.45, opacity: 0.45 },
        label: {
          color: "inherit",
          fontSize: 11,
          formatter: (params) =>
            String(params.name).replace(NODE_DEDUP_MARK, ""),
        },
        emphasis: { focus: "adjacency" },
        // Los ingresos pequeños (comisiones, temporal) van pegados y sus
        // nombres se pisaban: el que no cabe se esconde y sigue en el tooltip.
        labelLayout: { hideOverlap: true },
      },
    ],
  };
}

/** Dona de resultados (Ganados/Empatados/Perdidos). Colores fijos por
 * estado, no por orden de categoría, igual que en el resto de la app
 * (verde=positivo, ámbar=neutro, rojo=negativo). */
export function resultsPieOption(
  won: number,
  drawn: number,
  lost: number,
): EChartsOption {
  return {
    tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
    legend: { bottom: 0 },
    series: [
      {
        type: "pie",
        radius: ["45%", "70%"],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: "transparent", borderWidth: 2 },
        label: { formatter: "{b}\n{c}" },
        data: [
          { name: tx("Ganados"), value: won, itemStyle: { color: "#2fbf71" } },
          {
            name: tx("Empatados"),
            value: drawn,
            itemStyle: { color: "#f5a524" },
          },
          {
            name: tx("Perdidos"),
            value: lost,
            itemStyle: { color: "#e5484d" },
          },
        ],
      },
    ],
  };
}

/**
 * Barras enfrentadas desde un eje central: lo propio crece hacia la izquierda
 * y lo del rival hacia la derecha, una fila por categoría.
 *
 * Es la forma honesta de comparar dos recuentos sobre las mismas categorías:
 * con dos barras independientes el ojo tiene que medir dos longitudes y
 * restarlas, mientras que aquí la diferencia ES el desequilibrio de la fila.
 * Los valores propios viajan negados para que ECharts los dibuje a la
 * izquierda; las etiquetas y el tooltip muestran el número real.
 */
export function facingBarsOption(
  categories: string[],
  own: number[],
  opponent: number[],
  ownLabel: string,
  opponentLabel: string,
): EChartsOption {
  const OWN = "#4f7cff";
  const RIVAL = "#e5484d";
  return {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (params: unknown) => {
        const items = (Array.isArray(params) ? params : [params]) as {
          name: string;
          seriesName: string;
          value: number;
        }[];
        if (items.length === 0) return "";
        const cabecera = items[0]?.name ?? "";
        const filas = items.map(
          (p) => `${p.seriesName}: <b>${Math.abs(Number(p.value))}</b>`,
        );
        return [`<b>${cabecera}</b>`, ...filas].join("<br/>");
      },
    },
    legend: { bottom: 0, data: [ownLabel, opponentLabel] },
    grid: { left: 8, right: 8, top: 8, bottom: 32, containLabel: true },
    xAxis: {
      type: "value",
      axisLabel: { formatter: (v: number) => String(Math.abs(v)) },
      splitLine: { lineStyle: { opacity: 0.15 } },
    },
    yAxis: { type: "category", data: categories, axisTick: { show: false } },
    series: [
      {
        name: ownLabel,
        type: "bar" as const,
        stack: "ocasiones",
        data: own.map((v) => -v),
        itemStyle: { color: OWN, borderRadius: [4, 0, 0, 4] as const },
        label: {
          show: true,
          position: "left" as const,
          // El valor viaja negado para dibujarse a la izquierda; la etiqueta
          // enseña el número real.
          formatter: (p: { value: unknown }) =>
            String(Math.abs(Number(p.value))),
          fontSize: 10,
        },
      },
      {
        name: opponentLabel,
        type: "bar" as const,
        stack: "ocasiones",
        data: opponent,
        itemStyle: { color: RIVAL, borderRadius: [0, 4, 4, 0] as const },
        label: { show: true, position: "right" as const, fontSize: 10 },
      },
    ],
  };
}

/** Dona de reparto: una porción por categoría, con el conteo en la etiqueta.
 *  Misma forma que la de resultados en Partidos, pero con categorías libres
 *  (tácticas de un rival, competiciones de una muestra…). */
export function sharePieOption(
  slices: { name: string; value: number }[],
): EChartsOption {
  return {
    tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
    legend: { bottom: 0, type: "scroll" },
    series: [
      {
        type: "pie",
        // Más pequeña y algo más arriba: con una sola porción la etiqueta cae
        // justo debajo, y a todo el alto se montaba encima de la leyenda.
        radius: ["38%", "60%"],
        center: ["50%", "44%"],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: "transparent", borderWidth: 2 },
        label: { formatter: "{b}\n{c}" },
        data: slices,
      },
    ],
  };
}

/** Donde arranca el eje de toda gráfica de edad (2026-12-01, regla del
 *  usuario): un jugador sénior no tiene menos de 17 años. */
export const EDAD_MINIMA_DE_LAS_GRAFICAS = 17;

/** El eje de una gráfica de edad: arranca en 17 y sus marcas cuentan desde
 *  ahí (17, 20, 23…). Con sólo `min: 17`, ECharts dejaba las marcas en
 *  múltiplos redondos y la primera que se leía era 18 o 20: el eje empezaba
 *  en 17 sin que se viera. El paso es el más corto que deja como mucho seis
 *  tramos, y el techo, el primer múltiplo que cubre al mayor. */
export function ejeDeEdad(valores: (number | null | undefined)[]): {
  min: number;
  max: number;
  interval: number;
} {
  const desde = EDAD_MINIMA_DE_LAS_GRAFICAS;
  const conDato = valores.filter(
    (v): v is number => v != null && Number.isFinite(v),
  );
  const tramo = Math.max(1, Math.max(desde, ...conDato) - desde);
  const paso = [1, 2, 3, 4, 5, 10].find((p) => tramo / p <= 6) ?? 10;
  return {
    min: desde,
    max: desde + Math.ceil(tramo / paso) * paso,
    interval: paso,
  };
}

/** Dispersión x/y con un punto propio resaltado. Cada punto viaja como
 * [x, y, nombre], `nombre` solo se usa en el tooltip.
 *
 * `ejeX` fija los límites del eje horizontal: lo usan las de edad, que
 * arrancan en 17 (ver `ejeDeEdad`). */
export function highlightedScatterOption(
  points: { x: number; y: number; label: string }[],
  own: { x: number; y: number; label: string },
  xName: string,
  yName: string,
  ejeX?: { min: number; max: number; interval: number },
): EChartsOption {
  const others = points.filter((p) => p.label !== own.label);
  return {
    grid: { left: 56, right: 16, top: 20, bottom: 44, containLabel: true },
    xAxis: {
      type: "value",
      name: xName,
      nameLocation: "middle",
      nameGap: 28,
      ...ejeX,
    },
    yAxis: { type: "value", name: yName, nameLocation: "middle", nameGap: 44 },
    tooltip: {
      trigger: "item",
      formatter: (p: unknown) => {
        const item = p as { value: [number, number, string] };
        const [x, y, name] = item.value;
        return `${name}<br/>${xName}: ${number(x)}<br/>${yName}: ${number(y)}`;
      },
    },
    series: [
      {
        name: tx("Plantilla"),
        type: "scatter",
        data: others.map((p) => [p.x, p.y, p.label]),
        symbolSize: 9,
        itemStyle: { opacity: 0.55 },
        z: 1,
      },
      {
        name: own.label,
        type: "scatter",
        data: [[own.x, own.y, own.label]],
        symbolSize: 16,
        itemStyle: { color: "#e5484d", borderColor: "#fff", borderWidth: 1.5 },
        z: 2,
      },
    ],
  };
}

/** Una cifra de dinero en corto, para que quepa en un eje: «332 k», «1.3 M». */
function corto(v: number): string {
  if (Math.abs(v) >= 1_000_000) return `${metric(v / 1_000_000, 2)} M`;
  if (Math.abs(v) >= 1_000) return `${Math.round(v / 1_000)} k`;
  return number(Math.round(v));
}

/**
 * La serie del precio como COLUMNAS DE PUNTOS, no como una línea sola.
 *
 * Cada lectura dibuja todas sus ventas sobre el eje de precio, y una línea
 * une las medias. La línea sola decía «520.000» y callaba que sus seis
 * ventas iban de 260.000 a 700.000, que es la mitad de lo que hay que
 * juzgar.
 *
 * POR QUÉ PUNTOS Y NO UN VIOLÍN, que fue lo que se consideró: un violín
 * dibuja una curva de densidad estimada, y con siete datos esa curva la
 * decide el suavizado y no los datos. Un punto es una venta que existió.
 * Cuando una lectura traiga veinte o treinta, el violín empezará a tener
 * sentido y la nube a estorbar.
 *
 * Sólo ventas cerradas: las subastas abiertas no se pintan (2026-11-14).
 *
 * LA LÍNEA ES OPCIONAL desde el 2026-10-24, y ésa es la parte importante.
 * Los puntos son HECHOS --ventas que existieron, a precios que se pagaron-- y
 * se pueden enseñar siempre. La línea no: es una respuesta, y el panel que
 * dibuja esto tiene estados en los que afirma, con todas las letras, que
 * TODAVÍA NO HAY RESPUESTA. Enseñar la línea ahí convierte el gráfico en la
 * contradicción de su propio titular. Ver `conMedia`.
 */
/** Las semanas de Hattrick entre dos etiquetas «TT-ss», las dos incluidas.
 *
 *  Hace falta porque el eje tiene que enseñar TAMBIÉN las semanas en las que
 *  no se vendió nadie: son la mitad de lo que cuenta una gráfica de
 *  fluctuación. Sin ellas, dos ventas separadas por un mes se dibujarían
 *  pegadas y la línea mentiría sobre el ritmo.
 *
 *  Dieciséis semanas por temporada, que es el calendario del juego. */
export function semanasEntre(primera: string, ultima: string): string[] {
  const indice = (s: string) => {
    const [t, w] = s.split("-").map(Number);
    return (t ?? 0) * 16 + ((w ?? 1) - 1);
  };
  const etiqueta = (i: number) => {
    const temporada = Math.floor(i / 16);
    const semana = (i % 16) + 1;
    return `${String(temporada).padStart(2, "0")}-${String(semana).padStart(2, "0")}`;
  };
  const desde = indice(primera);
  const hasta = indice(ultima);
  if (!Number.isFinite(desde) || !Number.isFinite(hasta) || hasta < desde)
    return [primera];
  // Una temporada y media de tope. Con más, el eje es ilegible y la gráfica
  // deja de ser de fluctuación para ser de historia.
  const total = Math.min(hasta - desde, 24);
  return Array.from({ length: total + 1 }, (_, k) =>
    etiqueta(hasta - total + k),
  );
}

/** Los tramos que cruzan semanas vacías, y sólo ésos: `[x, y]` del último
 *  punto antes del hueco y del primero después, cada tramo cerrado con un
 *  `null` para que la línea no siga hasta el siguiente. Dos semanas seguidas
 *  no dan tramo: ésas las une la línea continua. */
export function puentes(
  valores: (number | null)[],
): ([number, number] | null)[] {
  const tramos: ([number, number] | null)[] = [];
  let anterior: number | undefined;
  valores.forEach((v, x) => {
    if (v == null) return;
    if (anterior !== undefined && x - anterior > 1) {
      tramos.push([anterior, valores[anterior]!], [x, v], null);
    }
    anterior = x;
  });
  return tramos;
}

export function serieDePuntosOption(
  lecturas: {
    cuando: string;
    /** «TT-ss», la semana de Hattrick a la que pertenece el punto. */
    semana: string;
    /** Si es la semana en curso: se dibuja hueca, porque es la única que
     *  todavía puede cambiar. */
    enCurso: boolean;
    media: number | null;
    precios: [number, boolean, number][];
    /** Si en esta semana cambiaron los criterios de comparación. */
    cambios?: unknown[];
  }[],
  opciones: {
    // AQUÍ VIVÍA `etiqueta`, la que convertía la fecha de cada lectura en el
    // rótulo del eje. Desde que el eje son semanas de Hattrick (2026-11-08)
    // el rótulo es la propia semana y no hay fecha que formatear.
    detalle: (v: number) => string;
    etiquetaMedia: string;
    /** Si se dibuja la línea de medias. `false` cuando el panel dice que
     *  todavía no hay precio: los puntos siguen, que son hechos, pero no la
     *  línea, que se lee como la respuesta que el texto acaba de negar. */
    conMedia?: boolean;
    /** La media ACUMULADA del panel --24 semanas, hasta 30 ventas--, dibujada
     *  como raya horizontal de referencia. Con ella la fluctuación se lee
     *  sola: se ve de un vistazo qué semanas estuvieron por encima de lo
     *  normal y cuáles por debajo (2026-11-08, pedido del usuario). */
    acumulado?: number | null;
    etiquetaAcumulado?: string;
    /** El rótulo de la raya vertical de las semanas en que cambiaron los
     *  criterios, y el texto de su tooltip (2026-11-15: la gráfica sigue
     *  tras un cambio y la semana se marca). Sin ellos no se marca nada. */
    etiquetaCambio?: string;
    describirCambio?: (lectura: number) => string;
  },
): EChartsOption {
  const conMedia = opciones.conMedia !== false;
  // LA LINEA DE TIEMPO SE DIBUJA CON VENTAS CERRADAS (2026-10-09, decision
  // del usuario). Una puja no es un precio: ese mismo dia, en la tabla de
  // Imam Ece, Edu Fuenllana figuraba con 6.000 US$ de puja y se vendio en
  // 1.241.000, un +20.583 %. Una nube con pujas dentro cuenta como «lo que
  // valen estos jugadores» algo que todavia no ha pasado.
  //
  // La excepcion, y por lectura, no para la serie entera: si una lectura NO
  // TIENE ninguna venta cerrada, se enseñan sus pujas. Esconderlas dejaria la
  // columna vacia, y una columna vacia se lee como «aquel dia no habia nada»,
  // que es distinto de «aquel dia todo estaba sin cerrar».
  type Punto = {
    value: [number, number];
    symbolSize: number;
    itemStyle: { opacity: number };
    tip: string;
  };
  // Cada punto con su texto, y el texto dice de qué lectura es: en esta
  // gráfica el eje son fechas, así que el precio solo no basta para situarlo.
  const punto = (
    i: number,
    precio: number,
    firme: boolean,
    peso: number,
  ): Punto => {
    const x = dondeVa.get(lecturas[i]?.semana ?? "") ?? i;
    const clavado = (peso ?? PESO_DEL_CLAVADO) >= PESO_DEL_CLAVADO;
    const { symbolSize, opacity } = segunElPeso(peso ?? PESO_DEL_CLAVADO, 8);
    return {
      value: [x, precio],
      symbolSize,
      itemStyle: { opacity },
      tip: [
        lecturas[i]?.semana ?? "",
        `<b>${opciones.detalle(precio)}</b>`,
        clavado ? tx("idéntico") : tx("equivalente"),
        firme ? tx("venta cerrada") : tx("puja abierta, no promedia"),
      ].join("<br/>"),
    };
  };
  const reparte = (p: Punto, peso: number) => {
    if ((peso ?? PESO_DEL_CLAVADO) >= PESO_DEL_CLAVADO) clavadas.push(p);
    else avaladas.push(p);
  };
  // EL EJE SON TODAS LAS SEMANAS, también las vacías (2026-11-08). Una
  // gráfica de fluctuación tiene que enseñar los silencios: dos ventas
  // separadas por un mes dibujadas pegadas mentirían sobre el ritmo.
  const eje = lecturas.length
    ? semanasEntre(lecturas[0]!.semana, lecturas[lecturas.length - 1]!.semana)
    : [];
  const dondeVa = new Map(eje.map((s, i) => [s, i]));

  const clavadas: Punto[] = [];
  const avaladas: Punto[] = [];
  // LA LÍNEA TAMBIÉN LLEVA TOOLTIP, y por eso sus puntos son objetos y no
  // números sueltos: cada uno dice de qué lectura es, cuánto vale la media y
  // sobre cuántas ventas se hizo.
  type Media = {
    value: number;
    tip: string;
    symbolSize?: number;
    itemStyle?: Record<string, unknown>;
  };
  const medias: (Media | null)[] = eje.map(() => null);
  const anotaLaMedia = (i: number, valor: number, cuantas: number) => {
    const lectura = lecturas[i];
    const x = dondeVa.get(lectura?.semana ?? "");
    if (x === undefined) return;
    // LA SEMANA EN CURSO, HUECA. Es la única cuyo valor de mañana puede no
    // ser el de hoy --todavía le pueden cerrar ventas-- y mezclarla con las
    // selladas haría leer como cerrado algo que no lo está.
    const viva = lectura?.enCurso === true;
    medias[x] = {
      value: valor,
      symbolSize: viva ? 9 : 6,
      itemStyle: viva
        ? {
            color: "transparent",
            borderColor: LINEA_DE_LA_MEDIA,
            borderWidth: 2.5,
          }
        : { color: LINEA_DE_LA_MEDIA },
      tip: [
        `${lectura?.semana ?? ""}${viva ? ` · ${tx("en curso")}` : ""}`,
        `${opciones.etiquetaMedia}: <b>${opciones.detalle(Math.round(valor))}</b>`,
        // Con un punto por semana, «una sola venta» es lo corriente y no la
        // excepción: «sobre 1 ventas» se iba a leer casi siempre.
        cuantas === 1
          ? tx("sobre 1 venta")
          : tx("sobre {{v0}} ventas", { v0: cuantas }),
      ].join("<br/>"),
    };
  };
  // AQUÍ HABÍA UN INTERRUPTOR, `soloCerradas`, y con él una segunda forma de
  // dibujar la serie: todos los puntos y la media de todos. Se fue el
  // 2026-11-07 con el mando que lo movía --«quitar el Qué se dibuja, porque de
  // ahora en adelante solo tendremos ventas cerradas»-- y con él las veinte
  // líneas que nadie podía volver a alcanzar.
  lecturas.forEach((l, i) => {
    // FUERA DEL EJE NO SE PINTA. El eje son las 25 semanas más recientes, y
    // desde que la serie ya no se corta al cambiar los criterios (2026-11-15)
    // puede traer más: sin esto, esos puntos caían en la posición de su
    // índice, encima de semanas que no eran las suyas.
    if (!dondeVa.has(l.semana)) return;
    const firmes = l.precios.filter(([, firme]) => firme);
    if (firmes.length > 0) {
      for (const [precio, , peso] of firmes)
        reparte(punto(i, precio, true, peso), peso);
      // LA LINEA ES LA MEDIA DE LO QUE SE VE (2026-10-09, decision del
      // usuario). Antes era la media ponderada del panel --la cifra grande de
      // arriba-- y al quitar las pujas de los puntos dejaba de describir el
      // dibujo: en la ultima lectura de Imam Ece los tres puntos estaban en
      // 595.000, 792.000 y 1.241.000 y la linea pasaba por 436.144, por debajo
      // de los tres. Una media por debajo de todos los puntos se lee como un
      // error aunque sea correcta.
      anotaLaMedia(
        i,
        firmes.reduce((s, [precio]) => s + precio, 0) / firmes.length,
        firmes.length,
      );
      return;
    }
    // SIN PUJAS, NI SIQUIERA AQUÍ (2026-11-14, pedido del usuario: «quitar
    // los puntos azules del histograma»). Una semana sin ventas cerradas se
    // queda vacía, que es lo que es: las subastas siguen en la tabla
    // «Esperando su precio», que es donde se explica que todavía no cuentan.
  });

  const marcas = opciones.describirCambio
    ? lecturas.flatMap((l, i) =>
        l.cambios?.length && dondeVa.has(l.semana)
          ? [{ xAxis: l.semana, tip: opciones.describirCambio!(i) }]
          : [],
      )
    : [];

  return {
    grid: { left: 8, right: 14, top: 18, bottom: 46, containLabel: true },
    xAxis: {
      type: "category",
      data: eje,
      // LA ÚLTIMA SEMANA SE ROTULA SIEMPRE. En un móvil no caben todas y
      // `hideOverlap` se lleva una de cada dos; sin esto la que desaparecía
      // era justo la de la derecha, que es la semana en curso y la que más
      // se mira.
      axisLabel: { fontSize: 10, hideOverlap: true, showMaxLabel: true },
      axisTick: { show: false },
      boundaryGap: true,
    },
    yAxis: {
      type: "value",
      // DESDE 0, SIEMPRE (2026-11-22, pedido del usuario): la altura de un
      // punto se lee como su precio entero, no como lo que sobra de un corte.
      min: 0,
      axisLabel: { fontSize: 10, formatter: (v: number) => corto(v) },
      splitLine: { lineStyle: { opacity: 0.15 } },
    },
    series: [
      // Fuera del array cuando no toca, y no con `show: false`: una serie
      // oculta sigue saliendo en la leyenda, y una leyenda que dice «Media de
      // las ventas cerradas» sin línea que enseñar es la misma afirmación con
      // otra letra.
      ...(conMedia
        ? [
            {
              type: "line" as const,
              name: opciones.etiquetaMedia,
              data: medias,
              // CON SÍMBOLO, para que la línea se pueda preguntar. Iba
              // `symbol: "none"` y entonces no habia nada sobre lo que posarse:
              // la linea era lo unico de la grafica sin tooltip (2026-10-28).
              symbol: "circle" as const,
              symbolSize: 6,
              lineStyle: { width: 2, color: LINEA_DE_LA_MEDIA },
              itemStyle: { color: LINEA_DE_LA_MEDIA },
              connectNulls: false,
              z: 1,
              ...(opciones.acumulado != null
                ? {
                    markLine: {
                      silent: true,
                      symbol: "none" as const,
                      label: {
                        formatter: opciones.etiquetaAcumulado ?? "",
                        fontSize: 10,
                        position: "insideStartTop" as const,
                      },
                      lineStyle: {
                        type: "dashed" as const,
                        width: 1,
                        opacity: 0.5,
                      },
                      data: [{ yAxis: opciones.acumulado }],
                    },
                  }
                : {}),
            },
          ]
        : []),
      // EL PUENTE PUNTEADO, por debajo (z 0) y DESPUÉS en el array: la sólida
      // tiene que ir primera para que sea la que se encuentra por nombre, que
      // es la que lleva los símbolos y los tooltips.
      //
      // Cruza las semanas sin ventas con una línea de puntos: dice «de aquí a
      // aquí no medimos» sin cortar el dibujo ni inventar un precio. Lo eligió
      // el usuario el 2026-11-08 sobre las dos opciones que se le dieron,
      // hueco o línea partida, y es mejor que las dos.
      //
      // SÓLO EN LOS HUECOS (2026-11-15, decisión del usuario). Antes llevaba
      // todos los valores con `connectNulls` y corría por debajo de la sólida
      // de punta a punta: en los bordes de un tramo continuo asomaban sus
      // puntos, y dos semanas seguidas parecían unidas con punteado. Ahora
      // son tramos sueltos, `[x, y]`, separados por `null`.
      ...(conMedia
        ? [
            {
              type: "line" as const,
              name: opciones.etiquetaMedia,
              data: puentes(medias.map((p) => (p ? p.value : null))),
              symbol: "none" as const,
              lineStyle: {
                width: 1.5,
                color: LINEA_DE_LA_MEDIA,
                type: "dotted" as const,
                opacity: 0.55,
              },
              connectNulls: false,
              silent: true,
              z: 0,
            },
          ]
        : []),
      // EN PANTALLA SE LLAMAN DISTINTO desde el 2026-10-31: el 100 es
      // «idéntico» y el 90 «equivalente». Aqui siguen siendo el clavado y
      // el avalado, que es como se llaman en el dominio.
      // El avalado debajo del clavado, y no al reves: el grande tapa al
      // pequeño, asi que el que manda en la media va encima.
      {
        type: "scatter",
        name: tx("Equivalente"),
        data: avaladas,
        ...ARO,
        z: 3,
      },
      {
        type: "scatter",
        name: tx("Idéntico"),
        data: clavadas,
        itemStyle: { color: VENTA_CERRADA },
        ...DISCO,
        z: 4,
        // LA SEMANA EN QUE CAMBIARON LOS CRITERIOS, una raya vertical
        // (2026-11-15, decisión del usuario). Va en esta serie porque es la
        // única que existe siempre: la de la media se va cuando el panel aún
        // no tiene número, y el cambio hay que verlo igual.
        ...(marcas.length
          ? {
              markLine: {
                symbol: "none" as const,
                label: {
                  formatter: opciones.etiquetaCambio ?? "",
                  fontSize: 10,
                  position: "end" as const,
                },
                lineStyle: {
                  type: "dashed" as const,
                  width: 1,
                  color: LINEA_DE_LA_MEDIA,
                },
                emphasis: { lineStyle: { width: 2 } },
                data: marcas,
              },
            }
          : {}),
      },
    ],
    legend: { bottom: 0, itemHeight: 8, textStyle: { fontSize: 10 } },
    tooltip: {
      trigger: "item",
      formatter: (p: unknown) => {
        const d = p as {
          seriesType?: string;
          data?: { tip?: string };
          value?: unknown;
          name?: string;
        };
        // Puntos y linea traen su texto hecho; lo de abajo es la red por si
        // alguna serie futura no lo trae.
        if (d.data?.tip) return d.data.tip;
        if (d.seriesType === "line") {
          return `${d.name}<br/>${opciones.detalle(Number(d.value ?? 0))}`;
        }
        const par = Array.isArray(d.value) ? d.value : [0, 0];
        return opciones.detalle(Number(par[1] ?? 0));
      },
    },
  };
}

/**
 * El reparto de precios como UNA TIRA DE PUNTOS, no como barras.
 *
 * Cada punto es una venta cerrada sobre el eje de precio; las subastas
 * abiertas no se pintan desde el 2026-11-14.
 *
 * POR QUÉ NO UN HISTOGRAMA, que fue lo primero que se construyó: con siete
 * ventas los cubos salen de cuatro, y los tres precios bajos --1.000, 3.000 y
 * 6.000-- caían los tres en la misma barra, indistinguibles. La tira los
 * separa y además enseña dónde NO hay nada, que es la mitad de la forma.
 * El histograma vuelve a tener sentido con quince o veinte ventas.
 *
 * Los que casi coinciden se APILAN en vez de taparse: sin eso, tres ventas
 * pegadas al cero parecen una.
 */
export function tiraDePuntosOption(
  precios: [number, boolean, number][],
  opciones: {
    media: number | null;
    mediana: number | null;
    detalle: (v: number) => string;
    etiquetaMedia: string;
    etiquetaMediana: string;
  },
): EChartsOption {
  const orden = [...precios].sort((a, b) => a[0] - b[0]);
  const minimo = orden.length ? orden[0]![0] : 0;
  const maximo = orden.length ? orden[orden.length - 1]![0] : 1;
  // Dos puntos a menos de un 2,5 % del rango se pisan a este tamaño. La
  // cuenta tiene que hacerse EN EL EJE QUE SE DIBUJA: hubo un rato, el
  // 2026-10-09, en que el eje era logarítmico y esta cuenta seguía siendo
  // lineal, y entonces 1.000 y 3.000 se apilaban uno encima de otro aunque en
  // pantalla quedaran a medio dedo. Hoy el eje es lineal y coinciden; si
  // alguna vez vuelve a cambiar, esto cambia con él.
  const juntos = Math.max((maximo - minimo) * 0.025, 1);

  // CADA PUNTO LLEVA SU PROPIO TEXTO (2026-10-28, pedido del usuario: «que cada
  // punto, la línea, todo saque tooltip»). Se arma aquí y no en el formateador
  // porque aquí se sabe todo del punto --precio, si cerró, cuánto se parece-- y
  // allí sólo llega lo que ECharts quiera pasar.
  type Punto = {
    value: [number, number];
    symbolSize: number;
    itemStyle: { opacity: number };
    tip: string;
  };
  const clavadas: Punto[] = [];
  const avaladas: Punto[] = [];
  let anterior = -Infinity;
  let piso = 0;
  for (const [precio, firme, peso] of orden) {
    piso = precio - anterior <= juntos ? piso + 1 : 0;
    anterior = precio;
    const clavado = (peso ?? PESO_DEL_CLAVADO) >= PESO_DEL_CLAVADO;
    const { symbolSize, opacity } = segunElPeso(peso ?? PESO_DEL_CLAVADO, 11);
    const punto: Punto = {
      value: [precio, piso],
      symbolSize,
      itemStyle: { opacity },
      tip: [
        `<b>${opciones.detalle(precio)}</b>`,
        clavado ? tx("idéntico") : tx("equivalente"),
        firme ? tx("venta cerrada") : tx("puja abierta, no promedia"),
      ].join("<br/>"),
    };
    if (!firme) continue;
    if (clavado) clavadas.push(punto);
    else avaladas.push(punto);
  }
  const alto = Math.max(piso, 2);

  // LAS DOS ETIQUETAS, UNA EN CADA PUNTA (2026-10-27). Las dos marcas iban
  // `insideEndTop`, o sea a la misma altura, y cuando la media y la mediana
  // caen cerca --408.361 y 399.000 sobre un rango de 350.000: dos pixeles--
  // los rotulos se pisaban y se leia «MedianaMedia». Separarlas por el eje no
  // se puede: la posicion ES el dato. Separarlas en altura, si.
  const marcas = [
    opciones.media != null
      ? {
          xAxis: opciones.media,
          name: opciones.etiquetaMedia,
          label: { position: "insideEndTop" as const },
        }
      : null,
    opciones.mediana != null
      ? {
          xAxis: opciones.mediana,
          name: opciones.etiquetaMediana,
          label: { position: "insideStartTop" as const },
        }
      : null,
  ].filter(Boolean) as {
    xAxis: number;
    name: string;
    label: { position: "insideEndTop" | "insideStartTop" };
  }[];

  return {
    grid: { left: 8, right: 16, top: 26, bottom: 46, containLabel: true },
    xAxis: {
      type: "value",
      min: minimo,
      max: maximo,
      axisLabel: { fontSize: 10, formatter: (v: number) => corto(v) },
      splitLine: { lineStyle: { opacity: 0.12 } },
    },
    yAxis: {
      type: "value",
      min: -0.6,
      max: alto + 0.6,
      show: false,
    },
    series: [
      // LAS MARCAS VAN CON LOS IDÉNTICOS desde el 2026-11-14. Iban en la
      // serie de las subastas abiertas, que se fue con ellas: «quitar los
      // puntos azules del histograma». Aunque no hubiera ninguna, la serie
      // dejaba su punto azul en la leyenda.
      {
        type: "scatter",
        name: tx("Idéntico"),
        data: clavadas,
        itemStyle: { color: VENTA_CERRADA },
        ...DISCO,
        markLine: {
          symbol: "none",
          // CON TOOLTIP, no `silent` (2026-10-28). Las dos marcas llevan el
          // dato que mas se mira --la media y la mediana-- y eran lo unico de
          // la grafica que no se podia preguntar.
          silent: false,
          lineStyle: { type: "dashed", opacity: 0.55 },
          // `rotate: 0` porque ECharts gira la etiqueta de una linea
          // VERTICAL por defecto, y «media» salia escrito de arriba
          // abajo (2026-10-08).
          label: {
            fontSize: 10,
            formatter: "{b}",
            position: "insideEndTop",
            rotate: 0,
          },
          data: marcas,
        },
      },
      // DOS SERIES PARA LAS CERRADAS, y no una, para que el tamaño tenga
      // leyenda: con una sola serie el clavado y el avalado se dibujaban
      // distinto y nada decia por que.
      {
        type: "scatter",
        name: tx("Equivalente"),
        data: avaladas,
        ...ARO,
      },
    ],
    legend: { bottom: 0, itemHeight: 8, textStyle: { fontSize: 10 } },
    tooltip: {
      trigger: "item",
      formatter: (p: unknown) => {
        const d = p as {
          componentType?: string;
          data?: { tip?: string };
          name?: string;
          value?: unknown;
        };
        // Un punto trae su texto hecho; una marca --media o mediana-- trae su
        // nombre y su valor en el eje.
        if (d.data?.tip) return d.data.tip;
        if (d.componentType === "markLine") {
          const x = (d.value as number | undefined) ?? 0;
          return `${d.name ?? ""}<br/><b>${opciones.detalle(x)}</b>`;
        }
        const par = Array.isArray(d.value) ? d.value : [0, 0];
        return opciones.detalle(Number(par[0] ?? 0));
      },
    },
  };
}
