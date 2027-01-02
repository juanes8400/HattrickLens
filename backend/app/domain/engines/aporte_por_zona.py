"""Cuánto aporta un once a cada una de las siete zonas, y cómo cambiarían las
valoraciones de Hattrick si se alineara otro (2027-01-02, pedido del usuario:
«voy rotando entre alineación y miro si gano el mediocampo y otras zonas»).

LA FÓRMULA ES LA DEL MANUAL NO ESCRITO, la misma tabla de `team_rating_engine`
con los mismos ajustes de forma, resistencia, experiencia y fidelidad de
`position_engine`. Lo que se añade aquí es el LADO: quien juega en una banda
aporta a la suya; el del medio reparte por igual entre las dos.

NO SE CALCULA UNA VALORACIÓN DESDE CERO. Se parte de la que Hattrick dio a un
once conocido y cada zona se multiplica por lo que aporta el nuevo frente al
conocido. Así espíritu, confianza, actitud y campo van dentro del punto de
partida, y no hay ningún parámetro sacado de los datos del usuario. Es una
ESTIMACIÓN: cuanto más se parezca un once al conocido, más fiable.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from app.domain.engines.lineup_optimizer import (
    INDIVIDUAL_BEHAVIOUR_LABELS,
    Assignment,
    individual_behaviour,
)
from app.domain.engines.position_engine import habilidad_en_el_campo
from app.domain.engines.team_rating_engine import (
    OVERCROWDING_PENALTY,
    POSITION_SECTOR_CONTRIBUTION,
)

ZONAS = (
    "midfield",
    "left_att",
    "central_att",
    "right_att",
    "left_def",
    "central_def",
    "right_def",
)

#: Las casillas de Hattrick, de izquierda a derecha en cada línea, según
#: cuántos jueguen en ella.
CASILLAS: dict[str, dict[int, tuple[int, ...]]] = {
    "keeper": {1: (100,)},
    "wingback": {1: (105,), 2: (105, 101)},
    "central_defender": {1: (103,), 2: (104, 102), 3: (104, 103, 102)},
    "winger": {1: (110,), 2: (110, 106)},
    "inner_midfield": {1: (108,), 2: (109, 107), 3: (109, 108, 107)},
    "forward": {1: (112,), 2: (113, 111), 3: (113, 112, 111)},
}

PUESTO_DE_CASILLA: dict[int, str] = {
    casilla: puesto
    for puesto, repartos in CASILLAS.items()
    for casillas in repartos.values()
    for casilla in casillas
}
#: La otra banda de un lateral o un extremo cuando sólo juega uno: Hattrick deja
#: ponerlo en cualquiera de las dos. Un central, un medio o un delantero solos
#: van al centro.
_BANDA_CONTRARIA = {105: 101, 110: 106}
IZQUIERDAS = frozenset({104, 105, 109, 110, 113})
DERECHAS = frozenset({101, 102, 106, 107, 111})

#: `Behaviour` de Hattrick. 0 y -1 son «Normal».
_ORDENES = {1: "offensive", 2: "defensive", 3: "towards_middle", 4: "towards_wing"}

#: Lo que el delantero hacia el lateral aporta al lado CONTRARIO. La tabla del
#: sector trae los dos lados sumados; el resto es de su propia banda.
_DELANTERO_LADO_CONTRARIO = {"scoring": 0.19, "passing": 0.06, "winger": 0.21}

#: Una alineación: casilla → (jugador, puesto con su orden individual).
Once = dict[int, tuple[int, str]]


def once_de_hattrick(filas: Sequence[Mapping[str, Any]]) -> Once:
    """El once de unas órdenes enviadas. Los suplentes y los papeles sueltos
    (capitán, balón parado) no están en el campo y se ignoran."""
    once: Once = {}
    for fila in filas:
        casilla = int(fila["role_id"])
        base = PUESTO_DE_CASILLA.get(casilla)
        if base is None or not fila.get("ht_player_id"):
            continue
        orden = _ORDENES.get(int(fila.get("behaviour") or 0))
        puesto = f"{base}_{orden}" if orden else base
        # Una orden que la tabla no conoce se lee como Normal.
        if puesto not in POSITION_SECTOR_CONTRIBUTION:
            puesto = base
        once[casilla] = (int(fila["ht_player_id"]), puesto)
    return once


def once_del_optimizador(asignados: Sequence[Assignment], conocido: Once) -> Once:
    """El once del optimizador en las casillas de Hattrick.

    El optimizador no distingue izquierda de derecha. Entre las dos maneras de
    repartir los lados de una línea se queda con la que mueve a menos gente del
    once conocido: cambiar de banda a alguien por nada sería ruido. Si la línea
    la forman otros, manda la banda que ya ocupaba alguien."""
    once: Once = {}
    for puesto, repartos in CASILLAS.items():
        linea = [a for a in asignados if a.base_position == puesto]
        if not linea:
            continue
        casillas = repartos[len(linea)]
        repartidas: list[Once]
        quienes = [(int(a.player["ht_player_id"]), a.position) for a in linea]
        if len(linea) == 1:
            sola = casillas[0]
            repartidas = [{c: quienes[0]} for c in (sola, _BANDA_CONTRARIA.get(sola, sola))]
        else:
            vuelta = (casillas[-1], *casillas[1:-1], casillas[0])
            repartidas = [dict(zip(c, quienes, strict=True)) for c in (casillas, vuelta)]
        # A igualdad, `max` se queda con la primera: la de siempre.
        elegida: Once = max(repartidas, key=lambda reparto: _parecido(reparto, conocido))
        once |= elegida
    return once


def _parecido(reparto: Once, conocido: Once) -> tuple[int, int, int]:
    """Cuánto respeta un reparto los lados del once conocido: gente en su misma
    casilla, gente en su misma banda y casillas que ya estaban ocupadas."""
    casilla_de = {quien: c for c, (quien, _) in conocido.items()}
    antes = [(c, casilla_de.get(quien)) for c, (quien, _) in reparto.items()]
    return (
        sum(c == era for c, era in antes),
        sum(
            (c in IZQUIERDAS and era in IZQUIERDAS) or (c in DERECHAS and era in DERECHAS)
            for c, era in antes
        ),
        sum(c in conocido for c, _ in antes),
    )


def aporte_del_once(once: Once, jugadores: Mapping[int, dict[str, Any]]) -> dict[str, float]:
    """Lo que suma cada zona, en unidades de la tabla del Manual."""
    total = dict.fromkeys(ZONAS, 0.0)
    por_linea = Counter(PUESTO_DE_CASILLA[c] for c in once)
    for casilla, (quien, puesto) in once.items():
        base = PUESTO_DE_CASILLA[casilla]
        amontonados = OVERCROWDING_PENALTY.get(base, {}).get(por_linea[base], 1.0)
        for zona, valor in _aporte(jugadores[quien], casilla, puesto).items():
            total[zona] += valor * amontonados
    return total


def _aporte(jugador: dict[str, Any], casilla: int, puesto: str) -> dict[str, float]:
    def suma(pesos: Mapping[str, float]) -> float:
        return sum(peso * habilidad_en_el_campo(jugador, h) for h, peso in pesos.items())

    sale = dict.fromkeys(ZONAS, 0.0)
    for sector, pesos in POSITION_SECTOR_CONTRIBUTION[puesto].items():
        valor = suma(pesos)
        if sector in sale:
            sale[sector] = valor
            continue
        mitad = "def" if sector == "lateral_def" else "att"
        if puesto in ("keeper", "forward", "forward_defensive"):
            izquierda = derecha = valor  # a las dos bandas por entero
        elif puesto == "forward_towards_wing":
            otro = suma(_DELANTERO_LADO_CONTRARIO)
            izquierda, derecha = (
                (valor - otro, otro) if casilla in IZQUIERDAS else (otro, valor - otro)
            )
        elif casilla in IZQUIERDAS:
            izquierda, derecha = valor, 0.0
        elif casilla in DERECHAS:
            izquierda, derecha = 0.0, valor
        else:
            izquierda = derecha = valor / 2
        sale[f"left_{mitad}"] = izquierda
        sale[f"right_{mitad}"] = derecha
    return sale


def estimar_zonas(
    conocidas: Mapping[str, float],
    once_conocido: Once,
    once_nuevo: Once,
    jugadores: Mapping[int, dict[str, Any]],
) -> dict[str, float] | None:
    """Las siete zonas de `once_nuevo`, desde las que Hattrick dio al conocido.

    `None` si alguna zona del conocido no recibe nada: sin punto de partida no
    hay proporción que aplicar."""
    antes = aporte_del_once(once_conocido, jugadores)
    if any(v <= 0 for v in antes.values()):
        return None
    ahora = aporte_del_once(once_nuevo, jugadores)
    return {z: round(conocidas[z] * ahora[z] / antes[z], 2) for z in ZONAS}


def orden_de(puesto: str) -> str:
    """El nombre de la orden individual que lleva un puesto."""
    return INDIVIDUAL_BEHAVIOUR_LABELS[individual_behaviour(puesto)[0]]
