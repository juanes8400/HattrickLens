import { useState } from "react";
import { useTranslation } from "react-i18next";
import { PlayerLink } from "../PlayerLink";
import { Specialty, specialtyIcon, specialtyLabel } from "../Specialty";
import { Pastilla } from "../clases/comun";
import { fraseDeRentabilidad, fraseDeTitularidad } from "../clases/frases";
import { htAge, number } from "../../hooks/useFormat";
import { tx } from "../../i18n/tx";
import { abreviatura } from "../../utils/abreviaturas";
import type {
  ClasesDeJugador,
  JugadorDeClases,
  SquadPlayer,
} from "../../services/api";

const HABILIDADES = [
  "keeper",
  "defending",
  "playmaking",
  "winger",
  "passing",
  "scoring",
  "set_pieces",
] as const;

type Orden = "tsi" | "htms" | "best" | "age" | "salary";

const VALOR: Record<Orden, (p: SquadPlayer) => number> = {
  tsi: (p) => p.tsi,
  htms: (p) => p.htms,
  best: (p) => p.bestPosition.rating,
  age: (p) => p.ageYears + p.ageDays / 112,
  salary: (p) => p.salary,
};

/**
 * Jugadores → Tabla en el móvil, una ficha por jugador (2026-12-22, pedido
 * del usuario). La tabla tiene 39 columnas y en un teléfono ocupaba diez
 * pantallas de ancho: aquí va lo que se mira de un vistazo y el nombre abre
 * la ficha completa. En pantallas anchas sigue la tabla, sin cambios.
 *
 * Recibe los jugadores ya filtrados por grupos, igual que la tabla.
 */
export function FichasDeJugadores({
  jugadores,
  clases,
  porId,
  vacia,
}: {
  jugadores: SquadPlayer[];
  clases: ClasesDeJugador | undefined;
  porId: Map<number, JugadorDeClases>;
  vacia: string;
}) {
  const { t } = useTranslation();
  const [orden, setOrden] = useState<Orden>("tsi");
  const opciones: { key: Orden; texto: string }[] = [
    { key: "tsi", texto: "TSI" },
    { key: "htms", texto: "HTMS" },
    { key: "best", texto: t("jugadores.mejorPosicion", "Mejor posición") },
    { key: "age", texto: t("jugadores.edad", "Edad") },
    { key: "salary", texto: t("jugadores.salario", "Salario") },
  ];
  // El buscador de la tabla, también aquí (Codex, PR 199): sin él, en el
  // móvil había que recorrer la plantilla entera para dar con alguien. Busca
  // en lo que se ve en la ficha y en el país, como la tabla en sus columnas.
  const [filtro, setFiltro] = useState("");
  const aguja = filtro.trim().toLowerCase();
  const buscados = aguja
    ? jugadores.filter((p) =>
        [
          p.name,
          p.bestPosition.label,
          specialtyLabel(p.specialty),
          p.nativeLeagueName ?? "",
        ].some((x) => x.toLowerCase().includes(aguja)),
      )
    : jugadores;
  // La edad, de menor a mayor; lo demás, de mayor a menor.
  const signo = orden === "age" ? 1 : -1;
  const lista = [...buscados].sort(
    (a, b) => signo * (VALOR[orden](a) - VALOR[orden](b)),
  );
  const placeholder = t(
    "jugadores.filtrar",
    "Filtrar por jugador, posición o habilidad…",
  );

  return (
    <div className="space-y-2.5">
      <input
        value={filtro}
        onChange={(e) => setFiltro(e.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
        className="w-full rounded-md border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-sm"
      />
      <div className="flex items-center gap-2 text-sm">
        <label htmlFor="fichas-orden" className="text-[var(--muted)]">
          {tx("Ordenar por")}
        </label>
        <select
          id="fichas-orden"
          value={orden}
          onChange={(e) => setOrden(e.target.value as Orden)}
          className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-1"
        >
          {opciones.map((o) => (
            <option key={o.key} value={o.key}>
              {o.texto}
            </option>
          ))}
        </select>
        <span className="ml-auto text-xs text-[var(--muted)]">
          {tx("{{v0}} jugadores", { v0: lista.length })}
        </span>
      </div>

      {lista.length === 0 && (
        <p className="py-6 text-center text-sm text-[var(--muted)]">{vacia}</p>
      )}

      {lista.map((p) => {
        const j = porId.get(p.htPlayerId);
        const pastillas =
          clases && j
            ? [fraseDeRentabilidad(clases, j), fraseDeTitularidad(clases, j)]
            : [];
        return (
          <article
            key={p.htPlayerId}
            className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3.5 py-3"
          >
            <div className="flex items-baseline justify-between gap-2">
              <span className="font-semibold">
                <PlayerLink htPlayerId={p.htPlayerId} name={p.name} />
              </span>
              <span className="whitespace-nowrap text-xs tabular-nums text-[var(--muted)]">
                {htAge(p.ageYears, p.ageDays)}
              </span>
            </div>
            <div className="mt-0.5 text-sm">
              {p.bestPosition.label}{" "}
              <b className="text-[var(--accent)]">
                {p.bestPosition.rating.toFixed(2)}
              </b>
            </div>
            <div className="mt-1.5 flex flex-wrap items-center gap-1">
              {pastillas.map(
                (x) =>
                  x && (
                    <span key={x.grupo} title={x.frase}>
                      <Pastilla texto={x.grupo} color={x.color} />
                    </span>
                  ),
              )}
              {/* Sin especialidad no se pinta nada, como en las fichas de la
                  plantilla: un hueco dice lo mismo. */}
              {specialtyIcon(p.specialty) && (
                <span className="text-xs">
                  <Specialty specialty={p.specialty} />
                </span>
              )}
            </div>
            <dl className="mt-2.5 grid grid-cols-7 gap-0.5 text-center">
              {HABILIDADES.map((k) => (
                <div key={k}>
                  <dt className="text-[10px] text-[var(--muted)]">
                    {abreviatura(k)}
                  </dt>
                  <dd className="font-semibold tabular-nums">
                    {p.skills[k] ?? 0}
                  </dd>
                </div>
              ))}
            </dl>
            <div className="mt-2.5 flex flex-wrap justify-between gap-x-3 text-xs text-[var(--muted)]">
              <span>
                TSI{" "}
                <b className="tabular-nums text-[var(--text)]">
                  {number(p.tsi)}
                </b>
              </span>
              <span>
                HTMS{" "}
                <b className="tabular-nums text-[var(--text)]">
                  {number(p.htms)}
                </b>
              </span>
              <span>
                {abreviatura("form")}{" "}
                <b className="tabular-nums text-[var(--text)]">{p.form}</b>
              </span>
              <span>
                {t("jugadores.salario", "Salario")}{" "}
                <b className="tabular-nums text-[var(--text)]">
                  {number(p.salary)}
                </b>
              </span>
            </div>
          </article>
        );
      })}
    </div>
  );
}
