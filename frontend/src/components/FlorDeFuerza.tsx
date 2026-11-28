import { useState } from "react";
import { useTranslation } from "react-i18next";
import i18n from "../i18n";
import { Empty, Loading, Panel } from "./Panels";
import {
  useLeague,
  useLeagueComparison,
  useSectoresRecientes,
} from "../hooks/useTeam";
import { decimal, number, ordinal } from "../hooks/useFormat";

/**
 * La flor de fuerza del Dashboard (2026-09-13, sustituye al radar).
 *
 * Ocho pétalos, y cada uno es, por definición del usuario,
 *
 *     (X − mínimo de la serie) / (máximo − mínimo) × 100
 *
 * es decir: 0 es el peor equipo de la serie en esa medida y 100 el mejor.
 * La posición esperada va al revés, porque en ella lo menor es lo mejor.
 *
 * De dónde sale cada X:
 *   · Ataque, Defensa, Mediocampo: media de los últimos cinco partidos
 *     oficiales de cada equipo (defensa y ataque en HatStats, la suma de sus
 *     tres sectores).
 *   · TSI, Forma, Experiencia, Condición: la comparativa de liga, sobre los
 *     11 mejores de cada equipo.
 *   · Posición: el puesto esperado de la simulación de Liga.
 *
 * Al lado va siempre abierto el porqué de un pétalo --al entrar, el más flojo--
 * y se cambia pasando el ratón o tocando otro.
 *
 * 2026-09-15, pedido del usuario: mientras sigas en la Copa, tu próximo rival
 * de Copa entra en la flor como uno más --también en la escala-- con su nombre
 * seguido de «(Copa …)». En Posición no aparece: es el puesto de tu Liga.
 */

export interface Equipo {
  htTeamId: number;
  nombre: string;
  propio: boolean;
  /** El próximo rival de Copa. */
  copa?: boolean;
  /** El rival de Promoción, mientras ese partido esté por jugarse. */
  promocion?: boolean;
}

/** «Copa Cocuy Rubí» tal cual; un nombre sin «Copa» delante, con ella. */
function etiquetaDeCopa(copa: string | null | undefined): string {
  if (!copa) return i18n.t("flor.copa", "Copa");
  return /^(copa|cup)\b/i.test(copa)
    ? copa
    : i18n.t("flor.copaDe", "Copa {{copa}}", { copa });
}

export interface Petalo {
  clave: string;
  nombre: string;
  /** Crudo por equipo; `null` si ese equipo no tiene el dato. */
  valores: Map<number, number | null>;
  /** En la posición esperada lo menor es lo mejor. */
  menorEsMejor?: boolean;
  formato: (v: number) => string;
  frase: (mio: string, n: number) => string;
}

export interface Normalizado {
  htTeamId: number;
  nombre: string;
  propio: boolean;
  copa: boolean;
  crudo: number;
  /** 0-100 sin redondear. Es lo único comparable ENTRE pétalos. */
  exacto: number;
  /** 0-100 redondeado: lo que se pinta en la columna «flor». */
  valor: number;
}

/** Mismas 2.000 simulaciones que el resto del Dashboard: misma caché. */
const RUNS = 2_000;

export function normalizar(p: Petalo, equipos: Equipo[]): Normalizado[] {
  const con = equipos
    .map((e) => ({ ...e, crudo: p.valores.get(e.htTeamId) }))
    .filter(
      (e): e is Equipo & { crudo: number } =>
        e.crudo != null && Number.isFinite(e.crudo),
    );
  if (con.length === 0) return [];
  const min = Math.min(...con.map((e) => e.crudo));
  const max = Math.max(...con.map((e) => e.crudo));
  return (
    con
      .map((e) => {
        const t = max === min ? 1 : (e.crudo - min) / (max - min);
        const exacto = (p.menorEsMejor ? 1 - t : t) * 100;
        return {
          htTeamId: e.htTeamId,
          nombre: e.nombre,
          propio: e.propio,
          copa: Boolean(e.copa),
          crudo: e.crudo,
          exacto,
          valor: Math.round(exacto),
        };
      })
      // SE ORDENA POR EL DATO, NO POR LA COLUMNA «FLOR» (2026-11-03, pedido
      // del usuario). La flor es el dato redondeado a entero, así que dos
      // equipos que no empatan de verdad empatan ahí, y el desempate por
      // nombre los dejaba en un orden que no es el real: el puesto que se
      // anuncia arriba («3.º de 8») sale de esta misma lista.
      .sort(
        (a, b) =>
          (p.menorEsMejor ? a.crudo - b.crudo : b.crudo - a.crudo) ||
          a.nombre.localeCompare(b.nombre),
      )
  );
}

/** El número que se PINTA del equipo propio: entero.
 *
 *  Es lo que se lee encima del pétalo y en la columna «flor», y por eso va
 *  redondeado: nadie quiere ver «99,8333» dentro de una flor.
 */
export function valorPintado(lista: Normalizado[]): number | null {
  return lista.find((x) => x.propio)?.valor ?? null;
}

/** El número que se COMPARA entre pétalos: sin redondear.
 *
 *  Hace falta aparte de `valorPintado` porque el entero convierte en empate lo
 *  que no lo es, y entonces al entrar se abriría un pétalo que no es el más
 *  flojo. Es el 0-100 y no el dato crudo porque los datos crudos de Ataque y
 *  de TSI no se pueden comparar entre sí.
 *
 *  LAS DOS NO SE PUEDEN MEZCLAR. El 2026-11-03 una sola de estas lecturas
 *  servía para las dos cosas y devolvía el valor sin redondear: la flor se
 *  llenó de decimales. Separadas y con nombre, cambiar una no toca la otra.
 */
export function valorComparable(lista: Normalizado[]): number | null {
  return lista.find((x) => x.propio)?.exacto ?? null;
}

export function FlorDeFuerza() {
  const { t } = useTranslation();
  const league = useLeague(RUNS);
  const comparison = useLeagueComparison(false, true, true, true);
  const sectores = useSectoresRecientes();
  const [elegido, setElegido] = useState<string | null>(null);
  const titulo = t("flor.titulo", "Fuerza en la serie");

  if (league.isLoading || comparison.isLoading || sectores.isLoading) {
    return (
      <Panel title={titulo}>
        <div className="p-4">
          <Loading />
        </div>
      </Panel>
    );
  }
  const liga = league.data;
  if (!liga || liga.standings.length < 2) {
    return (
      <Panel title={titulo}>
        <Empty>
          {t(
            "dashboard.sinClasificacion",
            "Todavía no hay clasificación de tu serie.",
          )}
        </Empty>
      </Panel>
    );
  }

  const serie = liga.seriesName ?? t("flor.laSerie", "la serie");
  const equipos: Equipo[] = liga.standings.map((s) => ({
    htTeamId: s.htTeamId,
    nombre: s.name,
    propio: s.isOwnTeam,
  }));
  // El próximo rival de Copa: sus sectores y su plantilla llegan aparte, y
  // basta con que llegue uno de los dos para que entre en la flor.
  const copaSect = sectores.data?.equipos.find((e) => e.esCopa);
  const copaComp = comparison.data?.cupRival ?? null;
  const rivalDeCopa = copaSect
    ? {
        htTeamId: copaSect.htTeamId,
        nombre: copaSect.nombre,
        copa: copaSect.copa ?? null,
      }
    : copaComp
      ? {
          htTeamId: copaComp.teamHtId,
          nombre: copaComp.teamName,
          copa: copaComp.cupName,
        }
      : null;
  if (
    rivalDeCopa &&
    !equipos.some((e) => e.htTeamId === rivalDeCopa.htTeamId)
  ) {
    equipos.push({
      htTeamId: rivalDeCopa.htTeamId,
      nombre: `${rivalDeCopa.nombre} (${etiquetaDeCopa(rivalDeCopa.copa)})`,
      propio: false,
      copa: true,
    });
  }
  // EL RIVAL DE PROMOCIÓN (2026-11-01, pedido del usuario: «desde que se
  // conoce hasta que ya se haya jugado»). Esa ventana la decide el servidor:
  // manda el pétalo mientras el partido esté pendiente y deja de mandarlo en
  // cuanto hay marcador.
  //
  // Sus sectores llegan por el mismo camino que los del rival de Copa. Sus
  // cifras de plantilla --TSI, forma, experiencia, resistencia-- no llegan,
  // porque la comparativa es de tu serie y él es de la de arriba: esos
  // pétalos salen vacíos para él, igual que ya le pasa al de Copa cuando la
  // comparativa no lo trae.
  const promoSect = sectores.data?.equipos.find((e) => e.esPromocion);
  if (promoSect && !equipos.some((e) => e.htTeamId === promoSect.htTeamId)) {
    equipos.push({
      htTeamId: promoSect.htTeamId,
      nombre: `${promoSect.nombre} (${i18n.t("flor.promocion", "Promoción")})`,
      propio: false,
      promocion: true,
    });
  }
  const hayCopa = equipos.some((e) => e.copa);
  const hayPromocion = equipos.some((e) => e.promocion);
  const ranking = new Map(
    [...(comparison.data?.ranking ?? []), ...(copaComp ? [copaComp] : [])].map(
      (t) => [t.teamHtId, t],
    ),
  );
  const sect = new Map(
    (sectores.data?.equipos ?? []).map((e) => [e.htTeamId, e]),
  );
  const mioSect = sectores.data?.equipos.find((e) => e.esPropio);
  const partidos = mioSect?.partidos ?? 0;
  const deComparativa = (
    f: (
      t: NonNullable<ReturnType<typeof ranking.get>>,
    ) => number | null | undefined,
  ) =>
    new Map(
      equipos.map((e) => {
        const t = ranking.get(e.htTeamId);
        return [e.htTeamId, t ? (f(t) ?? null) : null];
      }),
    );
  const deSectores = (clave: "medio" | "defensa" | "ataque") =>
    new Map(
      equipos.map((e) => [e.htTeamId, sect.get(e.htTeamId)?.[clave] ?? null]),
    );
  const uno = (v: number) => decimal(v, 1);

  const petalos: Petalo[] = [
    {
      clave: "ataque",
      nombre: t("flor.ataque", "Ataque"),
      valores: deSectores("ataque"),
      formato: uno,
      frase: (mio, n) =>
        t(
          "flor.fraseAtaque",
          "Tu ataque suma {{mio}} de HatStats de media en tus últimos {{n}} partidos oficiales.",
          { mio, n },
        ),
    },
    {
      clave: "defensa",
      nombre: t("flor.defensa", "Defensa"),
      valores: deSectores("defensa"),
      formato: uno,
      frase: (mio, n) =>
        t(
          "flor.fraseDefensa",
          "Tu defensa suma {{mio}} de HatStats de media en tus últimos {{n}} partidos oficiales.",
          { mio, n },
        ),
    },
    {
      clave: "medio",
      nombre: t("flor.medio", "Mediocampo"),
      valores: deSectores("medio"),
      formato: uno,
      frase: (mio, n) =>
        t(
          "flor.fraseMedio",
          "Tu medio campo promedia {{mio}} en tus últimos {{n}} partidos oficiales.",
          { mio, n },
        ),
    },
    {
      clave: "tsi",
      nombre: "TSI",
      valores: deComparativa((c) => c.totalTsi),
      formato: (v) => number(v),
      frase: (mio) =>
        t("flor.fraseTsi", "Tus 11 mejores suman {{mio}} de TSI.", { mio }),
    },
    {
      clave: "forma",
      nombre: t("flor.forma", "Forma"),
      valores: deComparativa((c) => c.avgForm),
      formato: uno,
      frase: (mio) =>
        t("flor.fraseForma", "La forma media de tus 11 mejores es {{mio}}.", {
          mio,
        }),
    },
    {
      clave: "experiencia",
      nombre: t("flor.experiencia", "Experiencia"),
      valores: deComparativa((c) => c.avgExperience),
      formato: uno,
      frase: (mio) =>
        t(
          "flor.fraseExperiencia",
          "La experiencia media de tus 11 mejores es {{mio}}.",
          { mio },
        ),
    },
    {
      clave: "condicion",
      nombre: t("flor.resistencia", "Resistencia"),
      valores: deComparativa((c) => c.avgStamina),
      formato: uno,
      frase: (mio) =>
        t(
          "flor.fraseResistencia",
          "La resistencia media de tus 11 mejores es {{mio}}.",
          { mio },
        ),
    },
    {
      clave: "posicion",
      nombre: t("flor.posicion", "Posición"),
      valores: new Map(
        liga.outlook.map((o) => [o.htTeamId, o.expectedPosition]),
      ),
      menorEsMejor: true,
      formato: (v) => t("flor.puesto", "{{v}}", { v: ordinal(decimal(v, 2)) }),
      frase: (mio) =>
        t(
          "flor.frasePosicion",
          "En la simulación de Liga acabas, de media, {{mio}}.",
          { mio },
        ),
    },
  ];

  const filas = petalos.map((p) => ({ p, lista: normalizar(p, equipos) }));
  // Al entrar se abre el pétalo más flojo: es el que más dice. Se elige con
  // `valorComparable`, sin redondear; lo que se pinta es `valorPintado`.
  const masFlojo = filas
    .filter((f) => valorComparable(f.lista) != null)
    .sort((a, b) => valorComparable(a.lista)! - valorComparable(b.lista)!)[0]
    ?.p.clave;
  const activo =
    filas.find((f) => f.p.clave === (elegido ?? masFlojo)) ?? filas[0]!;

  return (
    <Panel
      title={titulo}
      meta={t("flor.meta", "0 = el peor de {{ambito}} · 100 = el mejor", {
        // Qué entra en la normalización, dicho entero: si el 0 y el 100 los
        // fija un rival de fuera de la serie, el que lee tiene que saberlo.
        ambito:
          hayCopa && hayPromocion
            ? t(
                "flor.serieCopaYPromocion",
                "{{serie}}, tu rival de Copa y el de Promoción",
                { serie },
              )
            : hayPromocion
              ? t("flor.serieYPromocion", "{{serie}} y tu rival de Promoción", {
                  serie,
                })
              : hayCopa
                ? t("flor.serieYCopa", "{{serie}} y tu rival de Copa", {
                    serie,
                  })
                : serie,
      })}
    >
      <div className="grid items-center gap-4 p-4 md:grid-cols-[340px_1fr]">
        <Flor
          filas={filas.map((f) => ({
            clave: f.p.clave,
            nombre: f.p.nombre,
            valor: valorPintado(f.lista),
          }))}
          activo={activo.p.clave}
          onElegir={setElegido}
        />
        <Porque
          petalo={activo.p}
          lista={activo.lista}
          serie={serie}
          partidos={partidos}
        />
      </div>
    </Panel>
  );
}

function Flor({
  filas,
  activo,
  onElegir,
}: {
  filas: { clave: string; nombre: string; valor: number | null }[];
  activo: string;
  onElegir: (clave: string) => void;
}) {
  const { t } = useTranslation();
  const cx = 150;
  const cy = 145;
  const R = 92;
  const n = filas.length;
  const paso = (2 * Math.PI) / n;
  const P = (a: number, r: number) =>
    [cx + Math.cos(a) * r, cy + Math.sin(a) * r] as const;

  /** El radio que hace que el ÁREA valga lo que dice el número.
   *
   *  2026-09-26, pedido del usuario. El radio era el valor a secas, y el área
   *  de un sector crece con el CUADRADO del radio: un 55 pintaba un 30 % del
   *  pétalo y un 25 pintaba un 6 %. La vista compara manchas, no radios, así
   *  que la flor decía que ibas bastante peor de lo que ibas.
   *
   *  Con la raíz, un 55 ocupa el 55 % del pétalo lleno. Y los anillos de
   *  referencia pasan por la misma función a propósito: si el pétalo se mide
   *  por área, el anillo de «50» tiene que encerrar la mitad del área, o la
   *  rejilla contaría una cosa distinta de lo que pinta. */
  const radio = (valor: number) => R * Math.sqrt(Math.max(valor, 0) / 100);

  return (
    <svg
      // Margen a los lados para los nombres: «Resistencia» y «Mediocampo»
      // se salían del dibujo y se leían cortados.
      viewBox="-50 0 400 290"
      className="mx-auto w-full max-w-[340px]"
      role="img"
      aria-label={t(
        "flor.aria",
        "Flor de fuerza: un pétalo por medida, de 0 (el peor de la serie) a 100 (el mejor)",
      )}
    >
      {[25, 50, 75, 100].map((v) => (
        <circle
          key={v}
          cx={cx}
          cy={cy}
          r={radio(v)}
          fill="none"
          stroke="var(--border)"
          strokeWidth={0.6}
        />
      ))}
      {filas.map((f, i) => {
        const centro = -Math.PI / 2 + i * paso;
        const a0 = centro - paso / 2 + 0.04;
        const a1 = centro + paso / 2 - 0.04;
        const valor = f.valor ?? 0;
        const r = Math.max(R * 0.06, radio(valor));
        const [x0, y0] = P(a0, r);
        const [x1, y1] = P(a1, r);
        const on = f.clave === activo;
        const [nx, ny] = P(centro, r * 0.72);
        const [lx, ly] = P(centro, R + 16);
        const anchor =
          Math.abs(lx - cx) < 6 ? "middle" : lx > cx ? "start" : "end";
        return (
          <g
            key={f.clave}
            onMouseEnter={() => onElegir(f.clave)}
            onClick={() => onElegir(f.clave)}
            className="cursor-pointer"
          >
            {/* Un sector entero invisible detrás: el pétalo corto también se
                puede señalar sin apuntar a un píxel. */}
            <path
              d={`M${cx} ${cy} L${P(a0, R)[0]} ${P(a0, R)[1]} A${R} ${R} 0 0 1 ${P(a1, R)[0]} ${P(a1, R)[1]} Z`}
              fill="transparent"
            />
            <path
              d={`M${cx} ${cy} L${x0} ${y0} A${r} ${r} 0 0 1 ${x1} ${y1} Z`}
              fill="var(--accent)"
              fillOpacity={on ? 0.9 : 0.25}
              stroke="var(--accent)"
              strokeWidth={on ? 1.5 : 0.5}
            />
            {f.valor != null && r > 18 && (
              <text
                x={nx}
                y={ny + 4}
                textAnchor="middle"
                fontSize={12}
                fill={on ? "white" : "var(--text)"}
              >
                {f.valor}
              </text>
            )}
            <text
              x={lx}
              y={ly + 4}
              textAnchor={anchor}
              fontSize={12}
              fontWeight={on ? 600 : 400}
              fill={on ? "var(--text)" : "var(--muted)"}
            >
              {f.nombre}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Porque({
  petalo,
  lista,
  serie,
  partidos,
}: {
  petalo: Petalo;
  lista: Normalizado[];
  serie: string;
  partidos: number;
}) {
  const { t } = useTranslation();
  const mio = lista.find((x) => x.propio);
  if (!mio) {
    return (
      <div className="rounded-lg border border-[var(--border)] p-3 text-sm text-[var(--muted)]">
        {t("flor.sinDato", "{{petalo}}: todavía no hay dato de tu equipo.", {
          petalo: petalo.nombre,
        })}
      </div>
    );
  }
  const puesto = lista.findIndex((x) => x.propio) + 1;
  const mejor = lista[0]!;
  const peor = lista[lista.length - 1]!;
  const nombreDe = (x: Normalizado) =>
    x.propio ? t("comun.tu", "tú") : x.nombre;
  // Con el rival de Copa dentro, «el mejor de la serie» ya no sería verdad.
  const ambito = lista.some((x) => x.copa)
    ? t("flor.serieYCopa", "{{serie}} y tu rival de Copa", { serie })
    : serie;
  const extremos = mejor.propio
    ? t(
        "flor.eresMejor",
        "Eres el mejor de {{ambito}}; el peor es {{otro}} ({{v}}).",
        {
          ambito,
          otro: peor.nombre,
          v: petalo.formato(peor.crudo),
        },
      )
    : peor.propio
      ? t(
          "flor.eresPeor",
          "Eres el peor de {{ambito}}; el mejor es {{otro}} ({{v}}).",
          { ambito, otro: mejor.nombre, v: petalo.formato(mejor.crudo) },
        )
      : t(
          "flor.extremos",
          "El mejor de {{ambito}} es {{mejor}} ({{vMejor}}) y el peor, {{peor}} ({{vPeor}}).",
          {
            ambito,
            mejor: nombreDe(mejor),
            vMejor: petalo.formato(mejor.crudo),
            peor: nombreDe(peor),
            vPeor: petalo.formato(peor.crudo),
          },
        );

  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3 text-sm">
      <div className="mb-1 flex items-baseline justify-between font-semibold">
        <span>
          {t("flor.puestoDe", "{{petalo}} · {{puesto}} de {{total}}", {
            petalo: petalo.nombre,
            puesto: ordinal(puesto),
            total: lista.length,
          })}
        </span>
        <span className="tabular-nums">{mio.valor}</span>
      </div>
      <p className="mb-2 text-xs leading-5 text-[var(--muted)]">
        {petalo.frase(petalo.formato(mio.crudo), partidos)} {extremos}
      </p>
      <div className="mb-0.5 grid grid-cols-[7.5rem_1fr_4.5rem_2rem] gap-2 text-[11px] text-[var(--muted)]">
        <span />
        <span />
        <span className="text-right">{t("flor.dato", "dato")}</span>
        <span className="text-right">{t("flor.flor", "flor")}</span>
      </div>
      <ul className="space-y-0.5">
        {lista.map((x) => (
          <li
            key={x.htTeamId}
            className={`grid grid-cols-[7.5rem_1fr_4.5rem_2rem] items-center gap-2 text-xs ${
              x.propio ? "font-semibold" : "text-[var(--muted)]"
            }`}
          >
            <span className="truncate" title={x.nombre}>
              {x.nombre}
            </span>
            <span className="h-1.5 overflow-hidden rounded bg-[var(--surface-2)]">
              <span
                className="block h-full rounded"
                style={{
                  width: `${Math.max(1, x.valor)}%`,
                  background: x.propio ? "var(--accent)" : "var(--border)",
                }}
              />
            </span>
            <span className="truncate text-right tabular-nums">
              {petalo.formato(x.crudo)}
            </span>
            <span className="text-right tabular-nums">{x.valor}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
