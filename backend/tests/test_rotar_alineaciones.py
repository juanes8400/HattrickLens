"""Rotar alineaciones en «Preparar partido» (2027-01-02)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.application.queries.rotar_alineaciones import cambios_entre, punto_de_partida, rotaciones
from app.application.queries.squad import SquadQueryService, jugador_para_el_motor
from app.domain.engines.aporte_por_zona import (
    ZONAS,
    aporte_del_once,
    estimar_zonas,
    once_de_hattrick,
    once_del_optimizador,
)
from app.domain.engines.lineup_optimizer import Assignment, best_lineup
from app.infrastructure.db import models as m
from tests.conftest import HT_TEAM_ID, seeded_session

AHORA = datetime(2027, 1, 2, 12, tzinfo=UTC)
CASILLAS_442 = [100, 101, 102, 104, 105, 106, 107, 109, 110, 111, 113]
HABILIDADES = ("keeper", "defending", "playmaking", "winger", "passing", "scoring", "set_pieces")
PASES_DEFENSAS_Y_MEDIOS = 10


def _jugador(n: int, **habilidades: float) -> dict:
    return {
        "ht_player_id": n,
        "name": f"Jugador {n}",
        "form": 7,
        "stamina": 7,
        "experience": 5,
        "loyalty": 10,
        "injury_level": -1,
        "cards": 0,
        "specialty": 0,
        "skills": dict.fromkeys(HABILIDADES, 7.0) | habilidades,
    }


JUGADORES = {n: _jugador(n) for n in range(1, 15)}
ENVIADA = once_de_hattrick(
    [{"ht_player_id": n, "role_id": c} for n, c in enumerate(CASILLAS_442, start=1)]
)
ZONAS_ENVIADA = dict.fromkeys(ZONAS, 40.0)


def test_las_mismas_habilidades_en_los_dos_lados_aportan_lo_mismo() -> None:
    aporte = aporte_del_once(ENVIADA, JUGADORES)
    assert aporte["left_def"] == pytest.approx(aporte["right_def"])
    assert aporte["left_att"] == pytest.approx(aporte["right_att"])


def test_la_misma_alineacion_da_las_zonas_que_dio_hattrick() -> None:
    assert estimar_zonas(ZONAS_ENVIADA, ENVIADA, ENVIADA, JUGADORES) == ZONAS_ENVIADA


def test_un_extremo_ofensivo_sube_su_banda_y_baja_el_medio() -> None:
    nueva = {**ENVIADA, 110: (ENVIADA[110][0], "winger_offensive")}
    zonas = estimar_zonas(ZONAS_ENVIADA, ENVIADA, nueva, JUGADORES)
    assert zonas is not None
    assert zonas["left_att"] > 40 > zonas["midfield"]
    assert zonas["right_att"] == 40


def test_el_delantero_hacia_el_lateral_carga_su_banda() -> None:
    nueva = {**ENVIADA, 113: (ENVIADA[113][0], "forward_towards_wing")}
    zonas = estimar_zonas(ZONAS_ENVIADA, ENVIADA, nueva, JUGADORES)
    assert zonas is not None
    assert zonas["left_att"] > zonas["right_att"]
    assert zonas["central_att"] < 40


def test_lee_las_ordenes_de_hattrick_y_deja_fuera_a_los_suplentes() -> None:
    once = once_de_hattrick(
        [
            {"ht_player_id": 1, "role_id": 110, "behaviour": 3},
            {"ht_player_id": 2, "role_id": 107, "behaviour": -1},
            {"ht_player_id": 3, "role_id": 114, "behaviour": 0},
            {"ht_player_id": 0, "role_id": 111},
        ]
    )
    assert once == {110: (1, "winger_towards_middle"), 107: (2, "inner_midfield")}


def test_nadie_cambia_de_banda_por_nada() -> None:
    """El optimizador no sabe de lados: se respetan los de la enviada."""
    asignados = best_lineup(list(JUGADORES.values())[:11], "4-4-2").assignments
    una = once_del_optimizador(asignados, {})
    # La misma, con todas las bandas al revés.
    espejo = {101: 105, 105: 101, 102: 104, 104: 102, 106: 110, 110: 106}
    espejo |= {107: 109, 109: 107, 111: 113, 113: 111}
    al_reves = {espejo.get(c, c): v for c, v in una.items()}
    assert once_del_optimizador(asignados, al_reves) == al_reves


@pytest.mark.parametrize(
    ("puesto", "izquierda", "derecha"), [("wingback", 105, 101), ("winger", 110, 106)]
)
def test_un_solo_lateral_o_extremo_se_queda_en_su_banda(
    puesto: str, izquierda: int, derecha: int
) -> None:
    solo = [Assignment(0, puesto, "", JUGADORES[1], 7.0, "", puesto)]

    def casilla(conocido: dict) -> int:
        return next(iter(once_del_optimizador(solo, conocido)))

    for banda in (izquierda, derecha):
        assert casilla({banda: (1, puesto)}) == banda
        # Entra otro: ocupa la banda que ya se usaba.
        assert casilla({banda: (2, puesto)}) == banda
    # Venía jugando por la derecha en otro puesto.
    assert casilla({107: (1, "inner_midfield")}) == derecha
    assert casilla({}) == izquierda


def test_los_cambios_dicen_quien_entra_sale_se_mueve_y_deja_de_entrenar() -> None:
    nueva = dict(ENVIADA)
    defensa = ENVIADA[102][0]
    nueva[102] = (12, "central_defender")  # entra por un central
    nueva[113] = (ENVIADA[113][0], "forward_defensive")
    cambios = cambios_entre(ENVIADA, nueva, JUGADORES, PASES_DEFENSAS_Y_MEDIOS)
    assert cambios.enter == ["Jugador 12"]
    assert cambios.leave == [f"Jugador {defensa}"]
    assert cambios.lose_training == [f"Jugador {defensa}"]
    assert [(c.before, c.before_order, c.after_order) for c in cambios.move] == [
        ("Delantero izquierdo", "Normal", "Defensivo")
    ]


def _partido(n: int, cuando: datetime, **extra: object) -> m.Match:
    return m.Match(
        ht_match_id=n,
        played_at=cuando,
        **{
            "match_type": 1,
            "status": "UPCOMING",
            "home_team_ht_id": HT_TEAM_ID,
            "away_team_ht_id": 99,
            "home_team_name": "Pulgas Arrechas",
            "away_team_name": "Rival FC",
            **extra,
        },
    )


def _ordenes(ids: list[int], medio: int, **extra: object) -> dict:
    return {
        "submitted_lineup_json": json.dumps(
            [{"ht_player_id": i, "role_id": c} for i, c in zip(ids, CASILLAS_442, strict=True)]
        ),
        "submitted_tactic_type": 0,
        "submitted_rating_midfield": medio,
        **{f"submitted_rating_{z}": 40 for z in ZONAS if z != "midfield"},
        **extra,
    }


async def test_sin_alineacion_enviada_se_parte_de_la_ultima_que_si() -> None:
    factory, team_id = await seeded_session()
    async with factory() as s:
        jugadores = {
            j.ht_player_id: jugador_para_el_motor(snap, j)
            for snap, j in await SquadQueryService(s)._latest(team_id)
        }
        team = await s.get(m.Team, team_id)
        assert team is not None
        proximo = _partido(3, AHORA + timedelta(days=1))
        s.add(proximo)
        await s.commit()
        assert await punto_de_partida(s, team, proximo, jugadores) is None

        ids = list(jugadores)[:11]
        s.add_all(
            [
                # El más reciente lleva a alguien que ya no está: no sirve.
                _partido(
                    2, AHORA - timedelta(days=3), status="FINISHED", **_ordenes([1, *ids[1:]], 20)
                ),
                # Fuera de casa y jugado «Partido del siglo».
                _partido(
                    1,
                    AHORA - timedelta(days=7),
                    **{"home_team_ht_id": 99, "away_team_ht_id": HT_TEAM_ID},
                    status="FINISHED",
                    **_ordenes(ids, 113, submitted_attitude=1),
                ),
            ]
        )
        await s.commit()
        punto = await punto_de_partida(s, team, proximo, jugadores)
        assert punto is not None
        assert punto.partido.ht_match_id == 1
        # Sin la actitud (1,13) y llevado a jugar en casa (1,178).
        assert punto.zonas["midfield"] == pytest.approx(117.8)
        # Sin alineación enviada para éste no hay cambios que dar.
        assert all(r.cambios is None for r in rotaciones(punto, proximo, jugadores, None))

        for campo, valor in _ordenes(ids, 30).items():
            setattr(proximo, campo, valor)
        punto = await punto_de_partida(s, team, proximo, jugadores)
        assert punto is not None
        assert punto.partido is proximo
        assert punto.zonas["midfield"] == 30


async def test_un_sancionado_no_sale_en_las_alineaciones_de_un_oficial() -> None:
    factory, team_id = await seeded_session()
    async with factory() as s:
        jugadores = {
            j.ht_player_id: jugador_para_el_motor(snap, j) | {"injury_level": -1, "cards": 0}
            for snap, j in await SquadQueryService(s)._latest(team_id)
        }
        team = await s.get(m.Team, team_id)
        assert team is not None
        ids = list(jugadores)[:11]
        partido = _partido(3, AHORA, **_ordenes(ids, 30))
        punto = await punto_de_partida(s, team, partido, jugadores)
        assert punto is not None
        titular = next(iter(rotaciones(punto, partido, jugadores, None)[0].once.values()))[0]
        jugadores[titular]["cards"] = 3
        en_oficial = rotaciones(punto, partido, jugadores, None)
        assert all(titular not in {q for q, _ in r.once.values()} for r in en_oficial)
        partido.match_type = 4
        en_amistoso = rotaciones(punto, partido, jugadores, None)
        assert titular in {q for q, _ in en_amistoso[0].once.values()}
