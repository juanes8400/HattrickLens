import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, type ParteDeSincronizacion, type SyncResult } from "./api";
import { creaSincronizacion } from "./sincronizacionEnCurso";

const RESULTADO = { syncId: 7, status: "completed", changes: [] } as unknown;

/** Un servidor de mentira: la sincronización avanza por su cuenta, se le
 *  pregunte o no, que es justo lo que hay que respetar. */
function servidor() {
  const s = {
    id: null as string | null,
    estado: "ninguna" as ParteDeSincronizacion["estado"],
    lineas: [] as string[],
    hace: null as number | null,
    lanzadas: 0,
    sinRed: false,
    parte(desde = 0): ParteDeSincronizacion {
      return {
        id: s.id,
        estado: s.estado,
        lineas: s.lineas.slice(desde),
        resultado: s.estado === "lista" ? (RESULTADO as SyncResult) : null,
        error: s.estado === "fallo" ? "Hattrick no responde" : null,
        terminadaHaceSegundos: s.hace,
      };
    },
    iniciar: async () => {
      s.lanzadas += 1;
      s.id = `s${s.lanzadas}`;
      s.estado = "corriendo";
      s.lineas = [];
      if (s.sinRed) throw new TypeError("Failed to fetch");
      return s.parte();
    },
    progreso: async (desde: number) => {
      if (s.sinRed) throw new TypeError("Failed to fetch");
      return s.parte(desde);
    },
  };
  return s;
}

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

describe("la sincronización fuera de las pantallas", () => {
  it("sigue y se entera del final aunque nadie la esté mirando", async () => {
    const s = servidor();
    const sync = creaSincronizacion(s);
    const alTerminar = vi.fn();
    sync.alTerminar(alTerminar);
    const irse = sync.subscribe(() => undefined);
    await sync.empezar();
    irse();

    s.lineas.push("plantilla");
    await vi.advanceTimersByTimeAsync(1_500);
    s.lineas.push("economía");
    await vi.advanceTimersByTimeAsync(1_500);
    expect(sync.getSnapshot().lineas).toEqual(["plantilla", "economía"]);

    s.estado = "lista";
    await vi.advanceTimersByTimeAsync(1_500);
    expect(sync.getSnapshot().fase).toBe("lista");
    expect(sync.getSnapshot().resultado?.syncId).toBe(7);
    expect(alTerminar).toHaveBeenCalledTimes(1);
  });

  it("un corte de red no pierde líneas ni la da por fallida", async () => {
    const s = servidor();
    const sync = creaSincronizacion(s);
    await sync.empezar();
    s.sinRed = true;
    s.lineas.push("a", "b", "c");
    await vi.advanceTimersByTimeAsync(20_000);
    expect(sync.getSnapshot().fase).toBe("corriendo");
    s.sinRed = false;
    await vi.advanceTimersByTimeAsync(3_000);
    expect(sync.getSnapshot().lineas).toEqual(["a", "b", "c"]);
  });

  it("al volver a la ventana se pone al día sin esperar al reloj", async () => {
    const s = servidor();
    const sync = creaSincronizacion(s);
    await sync.empezar();
    s.estado = "lista";
    sync.asomarse();
    await vi.advanceTimersByTimeAsync(0);
    expect(sync.getSnapshot().fase).toBe("lista");
  });

  it("no lanza una segunda mientras corre la primera", async () => {
    const s = servidor();
    const sync = creaSincronizacion(s);
    await Promise.all([sync.empezar(), sync.empezar()]);
    await sync.empezar();
    expect(s.lanzadas).toBe(1);
  });

  it("si la respuesta se pierde al lanzarla, se engancha a la que corre", async () => {
    const s = servidor();
    const iniciar = async () => {
      await s.iniciar();
      throw new TypeError("Failed to fetch");
    };
    const sync = creaSincronizacion({ iniciar, progreso: s.progreso });
    await sync.empezar();
    expect(sync.getSnapshot().fase).toBe("corriendo");
  });

  it("si acabó con el teléfono dormido, enseña el resultado", async () => {
    const s = servidor();
    const iniciar = async () => {
      await s.iniciar();
      await new Promise((sigue) => setTimeout(sigue, 60_000));
      s.estado = "lista";
      s.hace = 20;
      s.sinRed = true;
      throw new TypeError("Failed to fetch");
    };
    const sync = creaSincronizacion({ iniciar, progreso: s.progreso });
    void sync.empezar();
    await vi.advanceTimersByTimeAsync(61_000);
    s.sinRed = false;
    await vi.advanceTimersByTimeAsync(3_000);
    expect(sync.getSnapshot().fase).toBe("lista");
  });

  it("no toma por nueva la que había acabado antes de pulsar", async () => {
    const s = servidor();
    s.id = "vieja";
    s.estado = "lista";
    s.hace = 300;
    const sync = creaSincronizacion({
      iniciar: () => Promise.reject(new TypeError("Failed to fetch")),
      progreso: s.progreso,
    });
    await sync.empezar();
    expect(sync.getSnapshot().fase).toBe("fallo");
  });

  it("recargar la página la retoma desde la primera línea", async () => {
    const s = servidor();
    await s.iniciar();
    s.lineas.push("plantilla");
    const sync = creaSincronizacion(s);
    await sync.retomar();
    expect(sync.getSnapshot().fase).toBe("corriendo");
    expect(sync.getSnapshot().lineas).toEqual(["plantilla"]);
  });

  it("enseña la que acabó hace poco y calla la de ayer", async () => {
    const s = servidor();
    s.id = "s1";
    s.estado = "lista";
    s.hace = 60;
    const reciente = creaSincronizacion(s);
    await reciente.retomar();
    expect(reciente.getSnapshot().fase).toBe("lista");
    s.hace = 90_000;
    const vieja = creaSincronizacion(s);
    await vieja.retomar();
    expect(vieja.getSnapshot().fase).toBe("reposo");
  });

  it("si el servidor se reinició lo dice, y deja volver a lanzarla", async () => {
    const s = servidor();
    const sync = creaSincronizacion(s);
    await sync.empezar();
    s.id = null;
    s.estado = "ninguna";
    await vi.advanceTimersByTimeAsync(1_500);
    expect(sync.getSnapshot().fase).toBe("fallo");
    await sync.empezar();
    expect(sync.getSnapshot().fase).toBe("corriendo");
  });

  it("un no del servidor es un no: no se insiste", async () => {
    const limite = new ApiError("429", 429, { detail: "límite" });
    const sync = creaSincronizacion({
      iniciar: () => Promise.reject(limite),
      progreso: async () => servidor().parte(),
    });
    await sync.empezar();
    expect(sync.getSnapshot()).toMatchObject({ fase: "fallo", error: limite });
  });
});
