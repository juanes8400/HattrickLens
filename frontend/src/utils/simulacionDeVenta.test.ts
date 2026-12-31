import { describe, expect, it } from "vitest";
import { leerRoi, precioParaRoi, simularVenta } from "./simulacionDeVenta";

/** La simulación tiene que decir lo mismo que dirá el libro de transferencias
 *  el día que la venta ocurra de verdad. Las cifras de aquí salen de la misma
 *  fórmula que el servidor aplica a una venta real:
 *
 *      venta_neta = precio · (1 − %agente)
 *      saldo      = venta_neta − gastos
 *      ROI        = saldo ÷ gastos · 100
 */
describe("simularVenta", () => {
  it("descuenta lo que se lleva la casa", () => {
    const s = simularVenta({ precio: 4_000_000, agentPct: 0.1327, gastos: 0 });
    expect(s.neto).toBe(3_469_200);
  });

  it("el saldo es lo que entra menos lo invertido", () => {
    const s = simularVenta({
      precio: 4_000_000,
      agentPct: 0.1327,
      gastos: 3_000_000,
    });
    expect(s.saldo).toBe(469_200);
    expect(s.roiPct).toBe(15.64);
  });

  it("una venta ruinosa sale en negativo, no en cero", () => {
    const s = simularVenta({
      precio: 500_000,
      agentPct: 0.15,
      gastos: 3_000_000,
    });
    expect(s.saldo).toBe(-2_575_000);
    expect(s.roiPct).toBe(-85.83);
  });

  it("suma la comisión de reventa, que también es dinero suyo", () => {
    const s = simularVenta({
      precio: 1_000_000,
      agentPct: 0.1,
      gastos: 1_000_000,
      resaleBonusShare: 50_000,
    });
    expect(s.saldo).toBe(-50_000);
  });

  it("sin nada invertido no hay ROI, y eso no es un cero", () => {
    // Dividir por cero daría infinito, y un infinito en pantalla no dice nada.
    const s = simularVenta({ precio: 1_000_000, agentPct: 0.1, gastos: 0 });
    expect(s.roiPct).toBeNull();
  });

  it("dice a qué precio se queda uno igual que estaba", () => {
    const s = simularVenta({
      precio: 0,
      agentPct: 0.2,
      gastos: 800_000,
    });
    expect(s.precioDeEquilibrio).toBe(1_000_000);
    // Y pedir eso deja el saldo en cero, que es lo que significa.
    const equilibrio = simularVenta({
      precio: s.precioDeEquilibrio ?? 0,
      agentPct: 0.2,
      gastos: 800_000,
    });
    expect(equilibrio.saldo).toBe(0);
  });

  it("redondea al par, como el servidor", () => {
    // 1.000.001 × 0,5 = 500.000,5: `Math.round` daría 500.001 y el libro de
    // transferencias, que redondea con Python, apunta 500.000.
    const s = simularVenta({ precio: 1_000_001, agentPct: 0.5, gastos: 0 });
    expect(s.neto).toBe(500_000);
  });
});

describe("precioParaRoi", () => {
  it("despeja el precio del ROI que se pide", () => {
    expect(
      precioParaRoi({ roiPct: 30, agentPct: 0.1, gastos: 1_000_000 }),
    ).toBe(1_444_445);
  });

  it("con ROI cero es el precio de equilibrio", () => {
    const base = { agentPct: 0.1327, gastos: 3_833_432 };
    expect(precioParaRoi({ roiPct: 0, ...base })).toBe(
      simularVenta({ precio: 0, ...base }).precioDeEquilibrio,
    );
  });

  it("vender a ese precio da el ROI pedido", () => {
    for (const roiPct of [0, 12.5, 30, 100, 250]) {
      for (const agentPct of [0.05, 0.1327, 0.17]) {
        const base = { agentPct, gastos: 3_833_432, resaleBonusShare: 50_000 };
        const precio = precioParaRoi({ roiPct, ...base }) ?? 0;
        expect(simularVenta({ precio, ...base }).roiPct).toBe(roiPct);
      }
    }
  });

  it("no pide una unidad de más por el ruido de los decimales", () => {
    // 800.000 × 1,3 ÷ 0,8 son 1.300.000 justos.
    expect(precioParaRoi({ roiPct: 30, agentPct: 0.2, gastos: 800_000 })).toBe(
      1_300_000,
    );
  });

  it("con gastos pequeños el redondeo de la caja no lo deja corto", () => {
    const base = { agentPct: 0.1, gastos: 1_001 };
    expect(precioParaRoi({ roiPct: 30, ...base })).toBe(1_447);
    for (let gastos = 1; gastos <= 3_000; gastos += 1) {
      for (const agentPct of [0.05, 0.1, 0.1327, 0.17]) {
        const venta = { agentPct, gastos };
        const precio = precioParaRoi({ roiPct: 30, ...venta }) ?? 0;
        const { saldo } = simularVenta({ precio, ...venta });
        expect(saldo * 100).toBeGreaterThanOrEqual(gastos * 30);
      }
    }
  });

  it("sin nada gastado no hay precio que dé un ROI", () => {
    expect(precioParaRoi({ roiPct: 30, agentPct: 0.1, gastos: 0 })).toBeNull();
  });
});

describe("leerRoi", () => {
  it("entiende la coma y el punto", () => {
    expect(leerRoi("30")).toBe(30);
    expect(leerRoi(" 12,5 ")).toBe(12.5);
    expect(leerRoi("12.5")).toBe(12.5);
  });

  it("no se inventa un número con lo que no lo es", () => {
    for (const texto of ["", "-5", "abc", "1e9", "."]) {
      expect(leerRoi(texto)).toBeNull();
    }
  });
});
