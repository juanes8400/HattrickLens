/** Qué dejaría vender a alguien que TODAVÍA está en el club.
 *
 *  2026-10-03, pedido por un usuario: Transferencias sólo miraba hacia atrás,
 *  lo ya comprado y vendido. Esto mira hacia delante con un precio que te
 *  inventas tú, y responde la pregunta de siempre: a este precio, ¿gano o
 *  pierdo con él?
 *
 *  LA FÓRMULA ES LA DE LA CASA, NO UNA NUEVA. Es exactamente la que el libro
 *  de transferencias aplica a una venta de verdad:
 *
 *      venta_neta = precio · (1 − %agente)
 *      saldo      = venta_neta − gastos + reventa
 *      ROI        = saldo ÷ gastos · 100
 *
 *  Los dos números que no se calculan aquí son justo los que no se pueden
 *  adivinar desde el navegador: `agentPct` --que depende de los días que
 *  lleva en el club y de si es canterano-- y `gastos` --compra o ascenso, más
 *  los sueldos que se le han pagado, más los intentos de venta--. Los dos
 *  llegan del servidor, de la misma fila que cuenta la historia real, para
 *  que la simulación de hoy y la venta de mañana no digan cosas distintas.
 */

export interface SimulacionDeVenta {
  /** Lo que entra en caja: el precio menos lo que se lleva la casa. */
  neto: number;
  /** Neto menos lo invertido. Negativo es pérdida. */
  saldo: number;
  /** El saldo como porcentaje de lo invertido; `null` si no se invirtió nada
   *  (no se puede dividir, y un ROI infinito no significa nada). */
  roiPct: number | null;
  /** El precio al que el saldo sería exactamente cero: lo que hay que pedir
   *  para no perder. `null` cuando la casa se lo llevaría todo. */
  precioDeEquilibrio: number | null;
}

/** Redondeo al par, como el `round` de Python.
 *
 *  Importa aquí y en ningún otro sitio: el saldo lo escribe el servidor para
 *  las ventas reales y el navegador para las simuladas, y con `Math.round`
 *  --que sube siempre-- un precio que cae justo en medio daba una unidad de
 *  diferencia entre lo que la simulación prometió y lo que el libro apuntó.
 */
function redondeoAlPar(valor: number): number {
  const entero = Math.floor(valor);
  const resto = valor - entero;
  if (resto > 0.5) return entero + 1;
  if (resto < 0.5) return entero;
  return entero % 2 === 0 ? entero : entero + 1;
}

/** El precio que hay que pedir para sacarle a la venta un ROI dado
 *  (2026-12-31, pedido del usuario). Es la fórmula de arriba despejada:
 *
 *      precio = (gastos · (1 + ROI/100) − reventa) ÷ (1 − %agente)
 *
 *  Se redondea hacia arriba, para que el ROI pedido se alcance y no se quede
 *  a una unidad. `null` cuando no hay precio que valga: sin gastos no hay ROI
 *  del que hablar, y si la casa se lo lleva todo no se llega nunca. */
export function precioParaRoi({
  roiPct,
  agentPct,
  gastos,
  resaleBonusShare = 0,
}: {
  /** Porcentaje, como se lee en pantalla: 30 es el 30 %. */
  roiPct: number;
  agentPct: number;
  gastos: number;
  resaleBonusShare?: number;
}): number | null {
  if (gastos <= 0 || agentPct >= 1) return null;
  // La millonésima quita el ruido de los decimales binarios, que al redondear
  // hacia arriba convertiría un 1.300.000,0000000002 en una unidad de más.
  const haciaArriba = (valor: number) => Math.ceil(valor - 1e-6);
  // Lo que entra en caja también se redondea a unidades: si hacen falta
  // 1.301,3 hay que ir a por 1.302, porque 1.301 dejaría el ROI en 29,97 %.
  const netoNecesario = haciaArriba(
    (gastos * (100 + roiPct)) / 100 - resaleBonusShare,
  );
  return Math.max(0, haciaArriba(netoNecesario / (1 - agentPct)));
}

/** El ROI escrito a mano, con coma o con punto. `null` si no es un porcentaje
 *  de cero o más. */
export function leerRoi(texto: string): number | null {
  const limpio = texto.trim().replace(",", ".");
  return /^(\d+\.?\d*|\.\d+)$/.test(limpio) ? Number(limpio) : null;
}

export function simularVenta({
  precio,
  agentPct,
  gastos,
  resaleBonusShare = 0,
}: {
  precio: number;
  /** Fracción, no porcentaje: 0,1327 es el 13,27 %. */
  agentPct: number;
  gastos: number;
  resaleBonusShare?: number;
}): SimulacionDeVenta {
  const neto = redondeoAlPar(precio * (1 - agentPct));
  const saldo = neto - gastos + resaleBonusShare;
  const roiPct = gastos > 0 ? Math.round((saldo / gastos) * 10000) / 100 : null;
  const precioDeEquilibrio =
    agentPct < 1
      ? Math.ceil((gastos - resaleBonusShare) / (1 - agentPct))
      : null;
  return { neto, saldo, roiPct, precioDeEquilibrio };
}
