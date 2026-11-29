import { PrediccionEnLaCancha } from "./PrediccionEnLaCancha";
import { Empty, Loading, Panel } from "./Panels";
import { useMatchAutopsy, useMatchDetail } from "../hooks/useTeam";
import { decimal, percent } from "../hooks/useFormat";
import type {
  LastMatchReport,
  MatchAutopsy,
  MatchDetail,
} from "../services/api";
import i18n from "../i18n";
import { terminoOficial } from "../i18n/glosario";
import { tx } from "../i18n/tx";

/**
 * La autopsia del último partido (2026-11-22, pedido del usuario: «hacerle una
 * autopsia completa al partido como tal y a la predicción»).
 *
 * Va DEBAJO del parte de siempre, que se queda arriba tal cual (decisión del
 * usuario: «ya haremos cambios si vale la pena»). Tres bloques:
 *
 *   · el veredicto, en una frase;
 *   · qué pasó: posesión, ocasiones, conversión y quién jugó por debajo de su
 *     media;
 *   · la predicción desarmada: el mismo motor pasado tres veces, cuánto de la
 *     diferencia fue tuyo y cuánto del rival, y lo supuesto frente a lo real.
 *     Desde la 8.13.0 (2026-11-29) va dibujada sobre la cancha
 *     (`PrediccionEnLaCancha`), que es también la única cancha de la
 *     autopsia: el mapa de sectores de «Qué pasó» salió por elección del
 *     usuario.
 *
 * Como en el parte, el servidor manda claves y números y TODA FRASE SE
 * ESCRIBE AQUÍ, entera, para que se pueda traducir.
 */

/** Los sectores con su nombre del glosario oficial de Hattrick. */
const SECTOR: Record<string, [string, string]> = {
  midfield: ["Midfield", "Mediocampo"],
  left_def: ["LeftDefense", "Defensa izquierda"],
  central_def: ["CentralDefense", "Defensa central"],
  right_def: ["RightDefense", "Defensa derecha"],
  left_att: ["LeftAttack", "Ataque izquierdo"],
  central_att: ["CentralAttack", "Ataque central"],
  right_att: ["RightAttack", "Ataque derecho"],
};

const nombreDelSector = (clave: string): string => {
  const [oficial, respaldo] = SECTOR[clave] ?? ["", clave];
  return terminoOficial("sectores", oficial, respaldo);
};

/** Dentro de una frase en español el sector va en minúscula; en los demás
 *  idiomas se deja como lo escribe el glosario (en alemán los sustantivos
 *  van siempre en mayúscula). */
const enLaFrase = (clave: string): string => {
  const nombre = nombreDelSector(clave);
  return i18n.language.startsWith("es") ? nombre.toLowerCase() : nombre;
};

/** Lo que más pesó a favor y lo que más frenó (2026-11-22, pedido del
 *  usuario: «¿por qué eso es lo que más afecta?»). Sale de igualar cada
 *  duelo y volver a pasar el motor, no del reparto más desigual. */
function frasesDelPeso(a: MatchAutopsy): string[] {
  const peso = a.loQueMasPeso;
  const frases: string[] = [];
  if (peso?.aFavor)
    frases.push(
      tx(
        "Lo que más pesó a tu favor: tu {{v0}} contra su {{v1}}. Si ese duelo hubiera quedado parejo, tu probabilidad de ganar bajaba de {{v2}} a {{v3}}.",
        {
          v0: enLaFrase(peso.aFavor.sector),
          v1: enLaFrase(peso.aFavor.contra),
          v2: percent(peso.aFavor.gana * 100, 0),
          v3: percent(peso.aFavor.igualado * 100, 0),
        },
      ),
    );
  if (peso?.enContra)
    frases.push(
      tx(
        "Lo que más te frenó: tu {{v0}} contra su {{v1}}. Si ese duelo hubiera quedado parejo, subía a {{v2}}.",
        {
          v0: enLaFrase(peso.enContra.sector),
          v1: enLaFrase(peso.enContra.contra),
          v2: percent(peso.enContra.igualado * 100, 0),
        },
      ),
    );
  return frases;
}

function fraseDelVeredicto(a: MatchAutopsy): string {
  const v = a.veredicto!;
  const sector = v.sector ? nombreDelSector(v.sector) : null;
  const capa = (clave: string) => a.capas!.find((c) => c.clave === clave);
  if (v.tipo === "sinPrediccion")
    return tx("No guardamos qué dijimos de este partido.");
  if (v.tipo === "esperado")
    return a.resultado === "empate"
      ? tx("Salió lo que esperábamos: un empate.")
      : tx("Salió lo que esperábamos.");
  if (v.tipo === "azar") {
    const real = capa("real")!;
    const favorito =
      real.gana >= real.empate && real.gana >= real.pierde
        ? "gana"
        : real.pierde >= real.empate
          ? "pierde"
          : "empate";
    if (favorito === "gana")
      return tx(
        "Pasó lo improbable: con lo que salió al campo, lo más probable era ganar.",
      );
    if (favorito === "pierde")
      return tx(
        "Pasó lo improbable: con lo que salió al campo, lo más probable era perder.",
      );
    return tx(
      "Pasó lo improbable: con lo que salió al campo, lo más probable era empatar.",
    );
  }
  // Información: con lo real, lo que pasó era lo más probable. «Valoraciones
  // más altas / más bajas» y no «más fuerte / más flojo» (2026-11-22, elegido
  // por el usuario): es lo que se mide, y no suena a juicio de los jugadores.
  if (v.culpa === "propio") {
    const peor = capa("realPropio")!.gana < capa("dicho")!.gana;
    return peor
      ? tx(
          "Tu equipo sacó valoraciones más bajas de lo que suponíamos, sobre todo en: {{v0}}.",
          { v0: sector },
        )
      : tx(
          "Tu equipo sacó valoraciones más altas de lo que suponíamos, sobre todo en: {{v0}}.",
          { v0: sector },
        );
  }
  if (v.culpa === "rival") {
    const peor = capa("real")!.gana < capa("realPropio")!.gana;
    return peor
      ? tx(
          "El rival sacó valoraciones más altas de lo que suponíamos, sobre todo en: {{v0}}.",
          { v0: sector },
        )
      : tx(
          "El rival sacó valoraciones más bajas de lo que suponíamos, sobre todo en: {{v0}}.",
          { v0: sector },
        );
  }
  return tx(
    "El partido no se jugó como suponíamos: con lo que salió al campo, lo que pasó era lo más probable.",
  );
}

function QuePaso({
  detalle,
  autopsia,
}: {
  detalle: MatchDetail | undefined;
  autopsia: MatchAutopsy;
}) {
  const flojos = autopsia.porDebajoDeSuMedia ?? [];
  return (
    <div className="space-y-3">
      <div className="text-sm font-medium">{tx("1. Qué pasó")}</div>
      {detalle && (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
          <Cifra
            etiqueta={tx("Posesión")}
            valor={percent(
              (detalle.possession[0] + detalle.possession[1]) / 2,
              0,
            )}
          />
          <Cifra
            etiqueta={tx("Ocasiones")}
            valor={`${detalle.ownChances.total} – ${detalle.opponentChances.total}`}
          />
          <Cifra
            etiqueta={tx("Conversión")}
            valor={`${percent(detalle.ownChances.conversion * 100, 0)} – ${percent(
              detalle.opponentChances.conversion * 100,
              0,
            )}`}
          />
        </div>
      )}
      <p className="text-sm">
        <span className="text-[var(--muted)]">
          {tx("Por debajo de su media:")}
        </span>{" "}
        {flojos.length === 0
          ? tx("nadie jugó una estrella o más por debajo de su media.")
          : flojos
              .map(
                (f) =>
                  `${f.nombre} ${tx("{{v0}}★ (suele {{v1}}★)", {
                    v0: decimal(f.estrellas, 1),
                    v1: decimal(f.media, 1),
                  })}`,
              )
              .join(" · ")}
      </p>
    </div>
  );
}

function Cifra({ etiqueta, valor }: { etiqueta: string; valor: string }) {
  return (
    <div className="rounded-lg bg-[var(--surface-2)] px-3 py-2">
      <div className="text-xs text-[var(--muted)]">{etiqueta}</div>
      <div className="text-lg font-medium tabular-nums">{valor}</div>
    </div>
  );
}

function LaPrediccion({
  autopsia,
  detalle,
  marcadorReal,
}: {
  autopsia: MatchAutopsy;
  detalle: MatchDetail | undefined;
  marcadorReal: string;
}) {
  const sinSupuestos =
    (autopsia.supuestoVsReal ?? []).length === 0 &&
    (autopsia.capas ?? []).some((c) => c.clave === "dicho");
  return (
    <div className="space-y-3">
      <div className="text-sm font-medium">
        {tx("2. La predicción, desarmada")}
      </div>
      <PrediccionEnLaCancha
        autopsia={autopsia}
        detalle={detalle}
        marcadorReal={marcadorReal}
      />
      {sinSupuestos && (
        <p className="text-xs text-[var(--muted)]">
          {autopsia.fuente === "goles"
            ? tx(
                "Este partido se predijo con los goles de la temporada, sin valoraciones, así que no hay supuestos que comparar.",
              )
            : tx(
                "Lo que suponíamos de cada lado se guarda desde la versión 7.1.0: este partido es de antes.",
              )}
        </p>
      )}
      <p className="rounded-md border border-dashed border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)]">
        {tx(
          "En un solo partido no se puede separar «el motor se equivocó» de «mala suerte». Eso sólo se ve sumando muchos partidos.",
        )}
      </p>
    </div>
  );
}

export function AutopsiaDelPartido({ parte }: { parte: LastMatchReport }) {
  const autopsia = useMatchAutopsy();
  const detalle = useMatchDetail(parte.htMatchId);
  if (autopsia.isLoading)
    return (
      <Panel title={tx("Autopsia del partido")}>
        <Loading />
      </Panel>
    );
  const a = autopsia.data;
  // Si falla, el parte de arriba sigue: la autopsia no se lleva la pantalla.
  if (autopsia.isError || a == null || a.htMatchId !== parte.htMatchId)
    return null;
  if (a.sinValoraciones)
    return (
      <Panel title={tx("Autopsia del partido")}>
        <Empty>
          {tx(
            "La autopsia necesita las valoraciones del partido, que llegan al sincronizar.",
          )}
        </Empty>
      </Panel>
    );
  return (
    <Panel title={tx("Autopsia del partido")}>
      <div className="space-y-5 p-4">
        <div className="rounded-lg bg-[var(--surface-2)] px-3 py-2.5 text-sm">
          <span className="font-medium">{tx("Veredicto:")}</span>{" "}
          {[fraseDelVeredicto(a), ...frasesDelPeso(a)].join(" ")}
        </div>
        <QuePaso detalle={detalle.data} autopsia={a} />
        <LaPrediccion
          autopsia={a}
          detalle={detalle.data}
          marcadorReal={
            parte.isHome
              ? `${parte.homeGoals}-${parte.awayGoals}`
              : `${parte.awayGoals}-${parte.homeGoals}`
          }
        />
      </div>
    </Panel>
  );
}
