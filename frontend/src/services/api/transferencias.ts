/** Transferencias y saldo por jugador.
 *
 *  Sale de partir `services/api.ts`, que tenia 4147 lineas y se leia entero
 *  en cada cambio del frontend. La fachada `index.ts` lo reexporta, asi que
 *  `import { ... } from "../services/api"` sigue valiendo igual.
 */
import { request } from "./nucleo";

export interface TransferAttemptRow {
  /** "483141997_2": el segundo intento de ese jugador. */
  key: string;
  id: number;
  attemptNumber: number;
  htPlayerId: number | null;
  name: string;

  detectedAt: string;
  /** Cuando cerro la puja. En un intento fallido no hay fecha de venta. */
  closedAt: string | null;
  open: boolean;
  sold: boolean;

  askingPrice: number | null;
  highestBid: number | null;
  salePrice: number | null;
  /** Solo en los exitosos. */
  agentPct: number | "?";
  timesSeen: number | null;
  asked: boolean;

  tsi: number | "?";
  age: string;
  skills: Record<string, number | "?">;
  specialty: string;
  character: string;
  nativeCountry: string;
  /** Para pintar la bandera. */
  nativeCountryCode: string | null;
  snapshotAt: string | null;
  /** La foto esta lejos del cierre: no leerla como exacta. */
  stale: boolean;

  fromAcademy: boolean;
  purchasedAt: string | null;
  purchasePrice: number | "?";
  ageAtPurchase: string;
  daysSincePurchase: number | "?";
  salaryToDate: number | "?";
  trainingThatWeek: string;
}

export interface TransferAttempts {
  currency: string;
  rows: TransferAttemptRow[];
  /** Los que terminaron y siguen sin respuesta. */
  pendingQuestion: TransferAttemptRow[];
}

export interface TransfersHistorySyncResult {
  status: string;
  pagesFetched: number;
  transfersSeen: number;
  transfersNew: number;
  snapshotsWritten: number;
  errors: string[];
}

export interface PlayerBalanceRow {
  htPlayerId: number;
  name: string;
  isAcademyGraduate: boolean;
  /** Ni comprado ni de cantera: el movimiento llegó sin identificador. */
  originUnknown: boolean;
  /** El identificador que se enseña es el de la transferencia. */
  htPlayerIdIsTransfer: boolean;
  /** Lo que costó ascenderlo desde la cantera, en moneda local. 0 para quien
   *  llegó fichado: ese tiene precio de compra. */
  promotionCost: number;
  isPurchasePriceManual: boolean;
  purchasePrice: number | null;
  purchasedAt: string | null;
  salePrice: number | null;
  soldAt: string | null;
  salaryTotal: number;
  /** False cuando no hay ningun salario guardado del jugador: el 0
   *  de salaryTotal es ignorancia, no un calculo. */
  /** Partidos que jugo de verdad con nosotros; "?" si aun no se conto. */
  gamesWithUs: number | string;
  salaryKnown: boolean;
  /** De dónde sale `salaryTotal`: `observado` es lo que se vio cobrar,
   *  `estimado` lo que la curva calcula para una etapa anterior a Hattrick Lens, y
   *  `desconocido` es que no hay ni lo uno ni lo otro. */
  salarySource: "observado" | "estimado" | "desconocido";
  /** Identificador de la ETAPA. Dos filas del mismo jugador comparten
   *  htPlayerId, asi que esto es lo que las distingue. */
  stintId: number | null;
  salaryBreakdown: {
    /** Se conserva el nombre por compatibilidad; representa cobros. */
    weeks: number;
    /** Salario unitario de cada cobro del tramo. */
    salary: number;
    season: string;
    /** Subtotal: cobros por salario unitario. */
    total: number;
  }[];
  listingCount: number;
  listingAttempts: { highestBid: number | null; detectedAt: string }[];
  listingCost: number;
  agentPct: number | null;
  /** Lo que se llevaría la casa si lo vendieras HOY, para quien sigue en el
   *  club: la tabla del agente por los días que lleva, más el 5 % de
   *  siempre, o el 5 % plano si es canterano en su primera venta. `null` en
   *  cuanto la venta es real, que entonces manda `agentPct`. Lo calcula el
   *  servidor con la misma función que cobra una venta de verdad. */
  agentPctIfSoldNow: number | null;
  // HL-161, 2026-08-14: comisión de club anterior EXACTA (partidos reales
  // jugados con nosotros × tabla oficial de Hattrick), 0 si el club al
  // que se lo vendimos todavía no lo ha revendido. Reemplaza el reparto
  // heurístico "de origen desconocido" que existía antes.
  resaleBonusShare: number;
  saldo: number | null;
  isSold: boolean;
  /** Entrenamiento individual inferido por el mayor aumento de las siete
   * habilidades entre el primer snapshot y el ultimo anterior a la venta.
   * Los casos ambiguos usan niveles, jugadores y desempates de temporada. */
  derivedTrainingSkill: string | null;
  derivedTrainingLevels: number | null;
  derivedTrainingMethod:
    | "direct_maximum"
    | "season_levels"
    | "season_players"
    | "season_current_training"
    | "season_skill_priority"
    | "insufficient_evidence";
  derivedTrainingMethodLabel: string;
  /** Entrenamiento del club que estaba activo cuando se produjo la venta.
   * Se conserva como dato historico, pero no clasifica el saldo por jugador. */
  trainingAtSale: string | null;
  seasonAtSale: string | null;
  /** La semana de temporada (1-16) de cada movimiento, sin la temporada
   *  delante: las cascadas de Transferencias juntan todas las semanas 05 de
   *  cualquier temporada en la misma columna. */
  weekAtSale: number | null;
  weekAtPurchase: number | null;
  topSkillAtSale: string | null;
  bidHourAtSale: string | null;
  nativeCountry: string;
  nativeCountryCode: string | null;
  character: string;
  specialty: string;
  tsiAtPurchase: number | "?";
  tsiAtSale: number | "?";
  deltaTsi: number | "?";
  commissionAmount: number | "?";
  roiPct: number | "?";
  /** Lo invertido en la etapa. Los desgloses ROI suman esto y el saldo
   *  por grupo, y dividen al final. */
  totalCost: number;
  /** Comisión perdida en los autotraspasos de la etapa (el club en los dos
   *  lados de un movimiento): ya va dentro de `totalCost` y del saldo. */
  selfTransferCost: number;
  destinationCountry: string;
  destinationCountryCode: string | null;
  /** La zona del mapa de países: ISO en minúscula, salvo las cuatro ligas
   *  británicas («gb-eng»…) y Oceanía entera («oc»). `null`: no se sabe. */
  destinationRegion: string | null;
  nativeRegion: string | null;
  ageAtSale: number | "?";
  // 2026-08-05: tabla "Detalle" de transferencias.
  ageAtPurchase: number | "?";
  experienceAtPurchase: number | "?";
  leadershipAtPurchase: number | "?";
  formAtPurchase: number | "?";
  staminaAtPurchase: number | "?";
  keeperAtPurchase: number | "?";
  defendingAtPurchase: number | "?";
  playmakingAtPurchase: number | "?";
  wingerAtPurchase: number | "?";
  passingAtPurchase: number | "?";
  scoringAtPurchase: number | "?";
  setPiecesAtPurchase: number | "?";
  experienceAtSale: number | "?";
  formAtSale: number | "?";
  staminaAtSale: number | "?";
  keeperAtSale: number | "?";
  defendingAtSale: number | "?";
  playmakingAtSale: number | "?";
  wingerAtSale: number | "?";
  passingAtSale: number | "?";
  scoringAtSale: number | "?";
  setPiecesAtSale: number | "?";
  daysSincePurchase: number | "?";
  saldoPerDeltaTsi: number | "?";
  isDepartureWithoutSale: boolean;
}

export interface PlayerBalance {
  teamName: string;
  currency: string;
  players: PlayerBalanceRow[];
  totalSaldo: number;
  unknownPurchaseCount: number;
  byTrainingType: Record<string, number>;
  bySeason: Record<string, number>;
  byAgeBucket: Record<string, number>;
  byTopSkill: Record<string, number>;
  byBidHour: Record<string, number>;
  // HL-161, 2026-08-04: <Stats> de transfersteam.xml, TODA la historia de
  // compraventas del equipo, para los KPI de "Resumen".
  transferTotalBuys: number;
  transferTotalSales: number;
  transferNumberBuys: number;
  transferNumberSales: number;
}

// ── Cierre de la fórmula de entrenamiento ────────────────────────────────────

/** «Precio de venta vs costo» de un jugador, una semana por punto desde su
 *  llegada (2026-11-21). `venta` es el precio por comparables menos la
 *  comisión del agente de esa fecha; `null` antes de la primera lectura. */
export interface VentaVsCostoDeUnJugador {
  moneda: string;
  puntos: {
    fecha: string;
    /** «TT-ss», la semana de Hattrick del punto: el eje de la gráfica. */
    semana: string | null;
    costo: number;
    precio: number | null;
    comision: number | null;
    venta: number | null;
  }[];
}

export const apiTransferencias = {
  ventaVsCosto: (teamId: number, htPlayerId: number) =>
    request<VentaVsCostoDeUnJugador>(
      `/teams/${teamId}/players/${htPlayerId}/venta-vs-costo`,
    ),
  /** Lo que ha costado la gente parecida a este jugador. No gasta cuota de
   *  Hattrick: sirve lo que dejo el paso semanal del mercado. */
  precioComparable: (teamId: number, htPlayerId: number) =>
    request<PrecioComparable>(
      `/teams/${teamId}/players/${htPlayerId}/precio-comparable`,
    ),
  /** El precio comparable de TODA la plantilla, de una sentada. El fondo del
   *  mercado es del equipo, así que se lee una vez y se mide contra todos:
   *  pedirlo jugador a jugador leería las mismas ventas veinticinco veces. */
  preciosComparables: (teamId: number) =>
    request<PreciosDeLaPlantilla>(`/teams/${teamId}/precios-comparables`),
  playerBalance: (teamId: number, season?: string) => {
    const params = new URLSearchParams();
    if (season && season !== "all") params.set("season", season);
    const qs = params.toString();
    return request<PlayerBalance>(
      `/teams/${teamId}/player-balance${qs ? `?${qs}` : ""}`,
    );
  },
  syncTransfersHistory: (teamId: number) =>
    request<TransfersHistorySyncResult>(`/teams/${teamId}/transfers/sync`, {
      method: "POST",
    }),
  /** Cuantas fichas quedan por descargar. No llama a Hattrick: solo lee la base. */
  transferAttempts: (teamId: number) =>
    request<TransferAttempts>(`/teams/${teamId}/transfer-attempts`),
  /** Las firmas del libro de visitas, de la más nueva a la más vieja. */
  setTimesSeen: (
    teamId: number,
    attemptId: number,
    cambios: {
      times_seen?: number;
      asking_price?: number;
      dismissed?: boolean;
    },
  ) =>
    request<{
      id: number;
      timesSeen: number | null;
      askingPrice: number | null;
      asked: boolean;
    }>(`/teams/${teamId}/transfer-attempts/${attemptId}`, {
      method: "PATCH",
      body: JSON.stringify(cambios),
    }),
  /** Borra un intento de venta. Distinto de "no tener en cuenta". */
  deleteTransferAttempt: (teamId: number, attemptId: number) =>
    request<{ deleted: number }>(
      `/teams/${teamId}/transfer-attempts/${attemptId}`,
      { method: "DELETE" },
    ),
  /** Atribuye a mano lo que falta de una etapa cerrada, o la excluye. */
};

/** Una habilidad y su nivel, sin formatear: el nombre viene con la clave
 *  interna y lo traduce la pantalla con el glosario oficial. */
export interface RasgoVisible {
  habilidad: string;
  nivel: number;
}

/** Un comparable: una venta del mercado que se parece a tu jugador. */
export interface ComparableDeMercado {
  htPlayerId: number;
  nombre: string;
  /** Lo que se pagó. Desde el 2026-11-07 la lista es sólo de ventas cerradas,
   *  así que ya no es «el de cierre o la puja»: es el de cierre. */
  precio: number;
  /** La puja con la que entró, siempre. Junto a `precio` deja ver cuánto se
   *  quedaba corta. */
  puja: number;
  /** Cuánto se parece, del 100% al 75%. Es NUESTRA medida. */
  peso: number;
  /** Si el propio Hattrick enseñaría esta venta al comparar a este jugador,
   *  comprobado contra la regla que se le sondeó el 2026-10-10. Va aparte del
   *  peso y no lo cambia. Falso en las ventas guardadas antes de esa fecha,
   *  de las que no se anotaron las siete habilidades. */
  avaladoPorHattrick: boolean;
  /** Si ya se vendió de verdad. En la lista es siempre cierto --es lo que la
   *  define-- y sólo la fila del jugador propio lo trae en falso. */
  firme: boolean;
  /** Ya cumplió su vida --veinticuatro semanas-- y sigue por no haber nada
   *  mejor. */
  viejo: boolean;
  edad: number;
  /** Los DÍAS de su edad, además de los años. `-1` es «no los sabemos»: las
   *  ventas anotadas antes de que hubiera columna. */
  dias: number;
  perfil: RasgoVisible[];
  semanas: number;
  /** Cuándo cierra su subasta, mientras sea una puja. Nulo si ya es firme. */
  cierra: string | null;
  /** El nombre, ya resuelto por el servidor. Vacío si no tiene. */
  especialidad: string;
  tsi: number;
  /** Su forma, de 1 a 8. `-1` es «no la sabemos». */
  forma: number;
  /** Lo que PEDÍA el vendedor cuando se encontró el anuncio. Cero es «no lo
   *  sabemos». No es un precio: es lo que una persona decidió pedir, y por
   *  eso no entra en ninguna media. */
  precioPedido: number;
  /** Si en ningún momento se vio una puja sobre este anuncio. En una venta ya
   *  cerrada dice que la subasta se movió entre dos barridos nuestros. */
  sinPuja: boolean;
  /** Código de dos letras para la bandera. Vacío si no se guardó. */
  paisCodigo: string;
  paisNombre: string;
  /** Si es la fila de referencia: tu propio jugador, no una venta. Va fijada
   *  arriba y sombreada, y sus columnas de dinero y de plazo salen vacías. */
  propio?: boolean;
  /** Su nivel en las tres habilidades de TU jugador, en el orden de las
   *  columnas. `perfil` son las suyas, que en un «Equivalente» pueden ser
   *  otras. `null` es «no lo sabemos» (2026-11-15). */
  enTusHabilidades?: (number | null)[];
}

/** Lo que ha costado la gente parecida a un jugador tuyo. */
/** Una lectura pasada del precio, para dibujar cómo fue cambiando. */
export interface PuntoDeLaSerie {
  cuando: string;
  /** «TT-ss», la semana de Hattrick de este punto. Desde el 2026-11-08 la
   *  serie es semanal y cada punto vale lo que se pagó ESA semana, no el
   *  acumulado: el usuario quiere ver la fluctuación. */
  semana: string;
  /** Si es la semana en curso, la única que todavía puede cambiar. Se dibuja
   *  hueca. */
  enCurso: boolean;
  media: number | null;
  mediana: number | null;
  n: number;
  /** `[precio, firme]` por cada venta que formó esa lectura. */
  /** `[precio, firme, peso]`. El peso es el «se parece» de esa venta, de 0 a
   *  100: la gráfica pinta más pequeño y más suave lo que se parece menos.
   *  Las lecturas anotadas antes del 2026-10-09 no lo guardaron y llegan
   *  como 100. */
  precios: [number, boolean, number][];
  /** Lo que cambió en la búsqueda desde el punto anterior --al cumplir años
   *  o al subir una habilidad--, vacío si nada. Desde el 2026-11-15 la serie
   *  no vuelve a empezar con un cambio: sigue, y esa semana se marca. */
  cambios: CambioDeCriterio[];
}

/** Una parte de la búsqueda que se movió. `que` es «edad» o el nombre de
 *  una habilidad (`scoring`...); `antes` y `despues` son franjas «7-9», y
 *  una vacía dice que esa habilidad entró o salió de las tres. */
export interface CambioDeCriterio {
  que: string;
  antes: string;
  despues: string;
}

/** El precio comparable de un jugador, resumido para la tabla de la plantilla.
 *
 *  Es `PrecioComparable` sin la lista de ventas ni los criterios: la tabla
 *  enseña una fila por jugador y el detalle está a un clic, en su ficha. Lo que
 *  sí lleva es de qué está hecho el número, porque una cifra sin eso al lado
 *  invita a creérsela. */
export interface PrecioDeUnJugador {
  htPlayerId: number;
  nombre: string;
  edad: number;
  tsi: number;
  especialidad: string;
  perfil: RasgoVisible[];
  /** `null` cuando no hay ni una venta cerrada parecida. NUNCA cero: cero
   *  diría que no vale nada, y lo que pasa es que no se sabe. */
  media: number | null;
  mediana: number | null;
  minimo: number | null;
  maximo: number | null;
  n: number;
  faltan: number;
  /** Cuántas de las que cuentan son clavadas, o sea el mismo jugador; el resto
   *  son avaladas. Sólo hay dos pesos. */
  clavadas: number;
  avaladas: number;
  /** Subastas abiertas: se enseñan, no promedian. */
  provisionales: number;
  semanasDelMasViejo: number;
  /** Las medias de las lecturas del tramo vigente, de la más vieja a la más
   *  nueva, para dibujar una chispa. */
  serie: number[];
}

export interface PreciosDeLaPlantilla {
  moneda: string;
  jugadores: PrecioDeUnJugador[];
  /** Cuántos de la plantilla NO salen en `jugadores`.
   *
   *  La consulta deja fuera a quien todavía no tiene una foto de sus
   *  habilidades y a aquél del que no se puede sacar una terna. Mientras sólo
   *  se enseñaba una fila por jugador, faltar no se notaba; en cuanto algo
   *  SUMA y dice «de X de Y», contar las filas devueltas como si fueran la
   *  plantilla entera es mentir sin que se pueda ver. */
  sinMedir: number;
}

/** Un filtro de los que usaría el propio Hattrick para buscar comparables.
 *
 *  `operador` dice cómo leer los números: `=` es un nivel clavado, `banda` es
 *  un rango de verdad y `<=` es un techo con el mínimo en cero. La habilidad
 *  llega con su clave interna y la nombra el glosario oficial. */
export interface CriterioDeHattrick {
  habilidad: string;
  /** `>=` es un suelo sin techo, como lo dice Hattrick (2026-11-14). */
  operador: "=" | "banda" | "<=" | ">=";
  minimo: number;
  maximo: number;
}

export interface PrecioComparable {
  /** `null` mientras no haya seis ventas. */
  media: number | null;
  mediana: number | null;
  minimo: number | null;
  maximo: number | null;
  n: number;
  faltan: number;
  pesoMinimo: number;
  /** Cuántas son todavía pujas en curso y no ventas cerradas. */
  provisionales: number;
  semanasDelMasViejo: number;
  perfil: RasgoVisible[];
  /** Los filtros con los que el propio Hattrick buscaría a este jugador, en su
   *  orden de importancia. Es lo único que esta pantalla no podía decir: por
   *  qué estas ventas y no otras. */
  criterios: CriterioDeHattrick[];
  edadMinima: number;
  edadMaxima: number;
  /** A los 17 años Hattrick parte el año en dos mitades por los días:
   *  `topeDeDias` (≤ 24) en la primera, `sueloDeDias` (≥ 25) en la segunda.
   *  Nunca vienen los dos; fuera de los 17, ninguno. */
  topeDeDias: number | null;
  sueloDeDias: number | null;
  /** Cómo se llama el dinero. Las cifras ya vienen en la moneda del
   *  equipo, divididas por la tasa del país. */
  moneda: string;
  comparables: ComparableDeMercado[];
  /** Lo que todavía no ha cerrado: anuncios y subastas vivas. Va aparte de
   *  `comparables` porque no promedia nada, y la pantalla lo pinta en su
   *  propia tabla, debajo (2026-11-08). Lleva todo lo pendiente, con puja o
   *  sin ella: un anuncio a cero es un comparable futuro. */
  enEspera: ComparableDeMercado[];
  /** De la más vieja a la más nueva. Vacía mientras no haya historia. */
  serie: PuntoDeLaSerie[];
  /** Tu propio jugador, con la misma forma que una venta, para encabezar la
   *  tabla y leer las demás contra él. */
  jugador: ComparableDeMercado | null;
}
