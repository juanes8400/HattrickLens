"""«Preparar partido» y las sanciones en el once (2027-01-02)."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.application.queries.proximo_partido import (
    ProximoPartidoQueryService,
    bajas_del_once,
    formacion_de,
)
from app.application.queries.squad import SquadQueryService
from app.infrastructure.db import models as m
from tests.conftest import HT_TEAM_ID, seeded_session
from tests.test_lineup_endpoint import ROSTER, _client_with_roster

AHORA = datetime(2027, 1, 2, 12, tzinfo=UTC)
LIGA, AMISTOSO, DUELO = 1, 4, 62
PUESTOS_442 = [100, 101, 102, 104, 105, 106, 107, 109, 110, 111, 113]


def _partido(n: int, cuando: datetime, tipo: int = LIGA, **extra: object) -> m.Match:
    return m.Match(
        ht_match_id=n,
        played_at=cuando,
        match_type=tipo,
        status="UPCOMING",
        home_team_ht_id=99,
        away_team_ht_id=HT_TEAM_ID,
        home_team_name="Rival FC",
        away_team_name="Pulgas Arrechas",
        **extra,
    )


def test_la_formacion_sale_de_contar_las_lineas() -> None:
    assert formacion_de(PUESTOS_442) == "4-4-2"
    assert formacion_de([100]) is None


async def test_el_proximo_es_el_primero_que_esta_app_sabe_preparar() -> None:
    factory, team_id = await seeded_session()
    async with factory() as s:
        s.add_all(
            [
                # Ya jugado, pero sin sincronizar desde entonces.
                _partido(1, AHORA - timedelta(days=3)),
                # Un duelo antes: la ficha de rival no los analiza.
                _partido(2, AHORA + timedelta(hours=3), DUELO),
                _partido(3, AHORA + timedelta(days=1)),
                _partido(4, AHORA + timedelta(days=5)),
            ]
        )
        await s.commit()
        proximo = await ProximoPartidoQueryService(s).get(team_id, AHORA)
    assert proximo is not None
    assert proximo.match.ht_match_id == 3
    assert proximo.is_home is False
    assert proximo.rival_ht_team_id == 99
    assert proximo.lineup is None


async def test_sin_partidos_pendientes_no_hay_nada_que_preparar() -> None:
    factory, team_id = await seeded_session()
    async with factory() as s:
        assert await ProximoPartidoQueryService(s).get(team_id, AHORA) is None


async def test_el_once_enviado_trae_sus_bajas_y_solo_las_suyas() -> None:
    factory, team_id = await seeded_session()
    async with factory() as s:
        filas = await SquadQueryService(s)._latest(team_id)
        for snap, _ in filas:
            snap.injury_level, snap.cards = -1, 0
        filas[0][0].cards = 3
        filas[1][0].injury_level = 2
        filas[2][0].injury_level = 0
        # Sancionado, pero no está en el once que mandaste.
        filas[11][0].cards = 3
        ids = [j.ht_player_id for _, j in filas]
        once = json.dumps(
            [{"ht_player_id": i, "role_id": r} for i, r in zip(ids[:11], PUESTOS_442, strict=True)]
        )
        s.add(
            _partido(
                3,
                AHORA + timedelta(days=1),
                submitted_lineup_json=once,
                submitted_tactic_type=2,
            )
        )
        await s.commit()
        proximo = await ProximoPartidoQueryService(s).get(team_id, AHORA)
        assert proximo is not None and proximo.lineup is not None
        assert proximo.lineup.formation == "4-4-2"
        assert proximo.lineup.tactic_type == 2
        assert [(b.ht_player_id, b.kind) for b in proximo.lineup.absences] == [
            (ids[0], "suspended"),
            (ids[1], "injured"),
            (ids[2], "bruised"),
        ]

        # En un amistoso la sanción no cuenta.
        plantilla = {j.ht_player_id: (snap, j) for snap, j in filas}
        amistoso = bajas_del_once(ids[:11], plantilla, oficial=False)
        assert [b.kind for b in amistoso] == ["injured", "bruised"]


async def test_el_endpoint_da_el_rival_y_el_clima_vigente(monkeypatch) -> None:
    from app.api.v1.endpoints.analysis.alineacion import next_match

    factory, team_id = await seeded_session()
    manana = datetime.now(UTC) + timedelta(days=1)
    async with factory() as s:
        assert await next_match(team_id, s) == {"match": None}
        s.add(_partido(3, manana))
        s.add(
            m.MatchWeather(
                ht_match_id=3,
                region_name="Caldas",
                venue_ht_team_id=99,
                ht_region_id=1,
                weather_today=3,
                weather_tomorrow=0,
                forecast_taken_at=datetime.now(UTC),
                captured_at=datetime.now(UTC),
            )
        )
        await s.commit()
        partido = (await next_match(team_id, s))["match"]
    assert partido["rivalName"] == "Rival FC"
    assert partido["isHome"] is False
    assert partido["isFriendly"] is False
    assert partido["weather"]["label"] == "Lluvia"
    assert partido["lineup"] is None


def test_el_sancionado_no_sale_en_el_once_salvo_en_amistosos(monkeypatch) -> None:
    jugadores = deepcopy(ROSTER)
    for j in jugadores:
        j["cards"] = 0
    with _client_with_roster(monkeypatch, jugadores) as client:
        once = client.get("/api/v1/teams/1/lineup?formation=4-4-2").json()
    castigado = once["lineup"][5]["htPlayerId"]
    for j in jugadores:
        if j["ht_player_id"] == castigado:
            j["cards"] = 3

    def ids(cuerpo: dict) -> set[int]:
        return {a["htPlayerId"] for a in cuerpo["lineup"]}

    with _client_with_roster(monkeypatch, jugadores) as client:
        oficial = client.get("/api/v1/teams/1/lineup?formation=4-4-2").json()
        amistoso = client.get("/api/v1/teams/1/lineup?formation=4-4-2&amistoso=true").json()
    assert castigado not in ids(oficial)
    assert oficial["availableCount"] == len(ROSTER) - 1
    assert castigado in ids(amistoso)


async def test_la_lectura_de_la_plantilla_lleva_las_tarjetas() -> None:
    """Sin `cards` en lo que come el optimizador, nadie estaría sancionado."""
    from app.api.v1.endpoints.analysis.plantilla import roster

    factory, team_id = await seeded_session()
    async with factory() as s:
        snap = await s.scalar(select(m.PlayerSnapshot))
        snap.cards = 3
        await s.commit()
        jugadores, _ = await roster(s, team_id)
    assert any(j["cards"] == 3 for j in jugadores)
