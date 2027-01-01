/** La sincronización, fuera de las pantallas.
 *
 *  2027-01-01, reporte del usuario: «mientras la aplicación sincroniza yo debo
 *  estar en la ventana; asegurarse de que sea posible que yo vaya a otra
 *  ventana y nada se pierda». El progreso y el resultado vivían dentro de la
 *  pantalla Sincronización: salir de ella los tiraba, y al volver el botón
 *  ofrecía empezar otra con la primera todavía corriendo.
 *
 *  Aquí viven en un almacén del módulo, así que cambiar de pantalla no los
 *  toca. Y en vez de mantener una petición abierta durante minutos --que el
 *  teléfono corta en cuanto duerme la pestaña-- se PREGUNTA cada poco: si una
 *  pregunta se pierde, la siguiente trae lo que faltó, porque quien lleva la
 *  cuenta es el servidor.
 */
import type { ParteDeSincronizacion, SyncResult } from "./api";
import { ApiError } from "./api";
import { tx } from "../i18n/tx";

export interface EstadoDeSincronizacion {
  fase: "reposo" | "corriendo" | "lista" | "fallo";
  lineas: string[];
  resultado: SyncResult | null;
  error: unknown;
}

const REPOSO: EstadoDeSincronizacion = {
  fase: "reposo",
  lineas: [],
  resultado: null,
  error: null,
};

/** Cada cuánto se pregunta, y cada cuánto si la anterior no llegó. */
const CADA_MS = 1_500;
const TRAS_UN_CORTE_MS = 3_000;
/** Preguntas seguidas sin respuesta antes de rendirse: unos dos minutos, lo
 *  que tarda el servidor en volver de un reinicio. */
const CORTES_SEGUIDOS = 40;
/** Hasta cuándo se enseña, al abrir la app, el resultado de una que acabó sin
 *  nadie delante. */
const RECIENTE_SEGUNDOS = 30 * 60;

export interface ServidorDeSincronizacion {
  iniciar: () => Promise<ParteDeSincronizacion>;
  progreso: (desde: number) => Promise<ParteDeSincronizacion>;
}

export function creaSincronizacion(servidor: ServidorDeSincronizacion) {
  let estado = REPOSO;
  let id: string | null = null;
  let cortes = 0;
  let preguntando = false;
  let reloj: ReturnType<typeof setTimeout> | null = null;
  const oyentes = new Set<() => void>();
  const alTerminar = new Set<() => void>();

  const cambia = (nuevo: Partial<EstadoDeSincronizacion>) => {
    estado = { ...estado, ...nuevo };
    for (const avisar of [...oyentes]) avisar();
  };
  const falla = (error: unknown) => cambia({ fase: "fallo", error });
  const volverEn = (ms: number) => {
    if (reloj) clearTimeout(reloj);
    reloj = setTimeout(() => void preguntar(), ms);
  };

  const leer = (parte: ParteDeSincronizacion) => {
    if (parte.lineas.length > 0)
      cambia({ lineas: [...estado.lineas, ...parte.lineas] });
    if (parte.estado === "lista") {
      cambia({ fase: "lista", resultado: parte.resultado });
      for (const avisar of [...alTerminar]) avisar();
    } else if (parte.estado === "fallo") {
      falla(new Error(parte.error ?? ""));
    } else {
      volverEn(CADA_MS);
    }
  };

  /** Se engancha a la que corre, desde su primera línea. */
  const enganchar = (parte: ParteDeSincronizacion) => {
    id = parte.id;
    cortes = 0;
    cambia({ ...REPOSO, fase: "corriendo" });
    leer(parte);
  };

  async function preguntar(): Promise<void> {
    if (estado.fase !== "corriendo" || preguntando) return;
    preguntando = true;
    try {
      const parte = await servidor.progreso(estado.lineas.length);
      cortes = 0;
      if (parte.id === id) leer(parte);
      else
        falla(
          new Error(
            tx(
              "La sincronización se cortó: el servidor se reinició. Vuelve a lanzarla.",
            ),
          ),
        );
    } catch (error) {
      cortes += 1;
      // Un 4xx es el servidor diciendo que no; lo demás es que ahora mismo no
      // se llega hasta él, y la sincronización sigue por su lado.
      const esUnNo = error instanceof ApiError && error.status < 500;
      if (esUnNo || cortes >= CORTES_SEGUIDOS) falla(error);
      else volverEn(TRAS_UN_CORTE_MS);
    } finally {
      preguntando = false;
    }
  }

  /** Al despertar el teléfono la red tarda unos segundos: no basta con un
   *  intento para saber si la sincronización llegó a lanzarse. */
  async function insistir(): Promise<ParteDeSincronizacion | null> {
    for (let intento = 0; intento < 4; intento += 1) {
      if (intento > 0)
        await new Promise((sigue) => setTimeout(sigue, TRAS_UN_CORTE_MS));
      const parte = await servidor.progreso(0).catch(() => null);
      if (parte) return parte;
    }
    return null;
  }

  return {
    subscribe(oyente: () => void) {
      oyentes.add(oyente);
      return () => {
        oyentes.delete(oyente);
      };
    },
    getSnapshot: () => estado,
    /** Avisa cuando una acaba bien mientras la app estaba abierta. */
    alTerminar(oyente: () => void) {
      alTerminar.add(oyente);
      return () => {
        alTerminar.delete(oyente);
      };
    },

    async empezar(): Promise<void> {
      if (estado.fase === "corriendo") return;
      id = null;
      const pulsado = Date.now();
      cambia({ ...REPOSO, fase: "corriendo" });
      try {
        enganchar(await servidor.iniciar());
      } catch (error) {
        // Sin respuesta no se sabe si llegó a lanzarse: pulsar y bloquear el
        // teléfono corta justo aquí. Se mira antes de darla por fallida.
        if (!(error instanceof ApiError)) {
          const parte = await insistir();
          // Puede haber acabado ya, con el teléfono dormido. Es la de ahora
          // sólo si terminó DESPUÉS de pulsar; si no, es la anterior.
          const desdePulsar = (Date.now() - pulsado) / 1_000;
          if (
            parte?.estado === "corriendo" ||
            (parte?.terminadaHaceSegundos ?? Infinity) < desdePulsar
          )
            return enganchar(parte!);
        }
        falla(error);
      }
    },

    /** Al abrir la app: si hay una en marcha se engancha; si acabó hace poco
     *  sin nadie delante, deja su resultado a la vista. */
    async retomar(): Promise<void> {
      if (estado.fase !== "reposo") return;
      const parte = await servidor.progreso(0).catch(() => null);
      if (!parte || estado.fase !== "reposo") return;
      if (parte.estado === "corriendo") enganchar(parte);
      else if ((parte.terminadaHaceSegundos ?? Infinity) < RECIENTE_SEGUNDOS) {
        if (parte.estado === "lista")
          cambia({ fase: "lista", resultado: parte.resultado });
        else if (parte.estado === "fallo") falla(new Error(parte.error ?? ""));
      }
    },

    /** La ventana vuelve a estar a la vista: se pregunta ya, sin esperar a un
     *  reloj que el navegador pudo dejar dormido. */
    asomarse(): void {
      if (estado.fase === "corriendo" && id != null) void preguntar();
    },
  };
}
