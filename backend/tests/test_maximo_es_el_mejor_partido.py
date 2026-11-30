"""«Máximo» es el mejor partido entero, no el techo de cada zona.

2026-11-30, regla del usuario: se puntúa cada partido con medio campo × 3 + las
tres defensas + los tres ataques, y del mejor se copian sus nueve valoraciones,
balón parado incluido. A igualdad, el más reciente. «Máximo por carril» sigue
como estaba: el techo de cada zona y, en cada mitad, el carril más alto para
los tres.
"""

import math

from app.domain.engines.prediccion import CAMPOS, RAZON_MEDIO_CASA_FUERA, corregir_sede
from app.domain.engines.rival_scouting import (
    PitchZoneMethod,
    indice_del_mejor_partido,
    pitch_zone_values,
    puntuacion_del_partido,
    resumir_ratings,
)

CASA = math.sqrt(RAZON_MEDIO_CASA_FUERA)


def _partido(medio: int, defensa: int, ataque: int, bp_def: int, bp_at: int) -> dict[str, int]:
    return {
        "midfield": medio,
        "left_def": defensa,
        "central_def": defensa + 1,
        "right_def": defensa,
        "left_att": ataque,
        "central_att": ataque + 1,
        "right_att": ataque,
        "sp_def": bp_def,
        "sp_att": bp_at,
    }


# Del más viejo al más nuevo. Puntuaciones: 3·10+31+19 = 80, 3·6+40+19 = 77,
# 3·8+31+25 = 80.
VIEJO = _partido(medio=10, defensa=10, ataque=6, bp_def=5, bp_at=5)
DEFENSIVO = _partido(medio=6, defensa=13, ataque=6, bp_def=15, bp_at=15)
NUEVO = _partido(medio=8, defensa=10, ataque=8, bp_def=9, bp_at=9)


def test_la_puntuacion_es_medio_por_tres_mas_defensas_y_ataques() -> None:
    assert puntuacion_del_partido(VIEJO) == 3 * 10 + (10 + 11 + 10) + (6 + 7 + 6)
    # El balón parado no puntúa.
    assert puntuacion_del_partido(VIEJO | {"sp_def": 20, "sp_att": 20}) == 80


def test_se_copia_el_mejor_partido_entero_balon_parado_incluido() -> None:
    lecturas = [DEFENSIVO, _partido(medio=14, defensa=9, ataque=5, bp_def=3, bp_at=4)]
    r = resumir_ratings(lecturas, CAMPOS, PitchZoneMethod.MAX)
    # 3·14+28+16 = 86 gana a 77: se copia ese partido tal cual, aunque el otro
    # tenga mejores defensas y mejor balón parado.
    assert r == {k: float(v) for k, v in lecturas[1].items()}


def test_a_igualdad_gana_el_mas_reciente() -> None:
    lecturas = [VIEJO, DEFENSIVO, NUEVO]
    assert indice_del_mejor_partido(lecturas) == 2
    assert resumir_ratings(lecturas, CAMPOS, PitchZoneMethod.MAX)["sp_att"] == 9.0


def test_el_mapa_de_cancha_tambien_toma_el_mejor_partido() -> None:
    zonas = pitch_zone_values([VIEJO, DEFENSIVO, NUEVO], PitchZoneMethod.MAX)
    assert zonas is not None
    assert (zonas.midfield, zonas.central_def, zonas.central_att) == (8, 11, 9)


def test_maximo_por_carril_sigue_siendo_el_techo_de_cada_zona() -> None:
    r = resumir_ratings([VIEJO, DEFENSIVO, NUEVO], CAMPOS, PitchZoneMethod.MAX_PARALLEL)
    assert r["midfield"] == 10  # del viejo
    assert r["left_def"] == r["central_def"] == r["right_def"] == 14  # del defensivo
    assert r["left_att"] == r["central_att"] == r["right_att"] == 9  # del nuevo
    assert r["sp_def"] == 15


def test_la_sede_es_la_del_mejor_partido() -> None:
    """El mejor se jugó fuera; el resto, en casa. Para jugar en casa se lleva
    de fuera a casa: × razón, como con «Último partido»."""
    lecturas = [
        dict(VIEJO, en_casa=1.0),
        dict(_partido(medio=14, defensa=9, ataque=5, bp_def=3, bp_at=4), en_casa=0.0),
        dict(NUEVO, en_casa=1.0),
    ]
    resumen = resumir_ratings(lecturas, CAMPOS, PitchZoneMethod.MAX)
    out = corregir_sede(resumen, lecturas, True, PitchZoneMethod.MAX)
    assert out["midfield"] == resumen["midfield"] * CASA / (1 / CASA)
