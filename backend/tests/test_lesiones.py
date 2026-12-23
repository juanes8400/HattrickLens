"""La pestaña Lesiones de Jugadores (2026-12-21, pedido del usuario).

Lo que se vigila es que las bajas salgan de las lecturas tal cual: ni una
curación que nadie vio ni una fecha más precisa que la de las lecturas. Sólo
sale quien sigue de baja y sigue en la plantilla.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.application.queries.lesiones import LesionesQueryService
from app.domain.engines.lesiones import (
    Lectura,
    LecturaDeTarjetas,
    bajas,
    sancionado_desde,
)
from app.infrastructure.db import models as m
from tests.conftest import seeded_session

D0 = datetime(2026, 10, 1, 12, tzinfo=UTC)


def _serie(*niveles: int) -> list[Lectura]:
    """Una lectura por semana con esos niveles."""
    return [Lectura(D0 + timedelta(days=7 * i), n) for i, n in enumerate(niveles)]


def _dia(semana: int) -> datetime:
    return D0 + timedelta(days=7 * semana)


def test_sano_siempre_no_tiene_bajas() -> None:
    assert bajas(_serie(-1, -1, -1)) == []
    assert bajas([]) == []


def test_una_lesion_que_se_cura_queda_entre_cuatro_lecturas() -> None:
    [b] = bajas(_serie(-1, 3, 2, -1, -1))
    assert (b.sano_antes, b.visto_desde) == (_dia(0), _dia(1))
    assert (b.visto_hasta, b.sano_desde) == (_dia(2), _dia(3))
    assert (b.semanas_al_empezar, b.semanas_maximas, b.semanas_ahora) == (3, 3, 2)
    assert not b.abierta
    assert not b.magulladura


def test_la_que_sigue_abierta_no_tiene_fecha_de_alta() -> None:
    [b] = bajas(_serie(-1, -1, 4, 3))
    assert b.abierta
    assert b.sano_desde is None
    assert b.semanas_ahora == 3


def test_tocado_desde_la_primera_lectura_no_tiene_comienzo() -> None:
    # La primera vez que se le leyó ya estaba lesionado: no se sabe desde
    # cuándo, y no se inventa.
    [b] = bajas(_serie(2, 1, -1))
    assert b.sano_antes is None
    assert b.visto_desde == _dia(0)


def test_magullado_que_acaba_lesionado_es_una_sola_baja() -> None:
    # Entre dos lecturas no hay forma de saber que fueron dos: partirla
    # inventaría una curación que nadie vio.
    [b] = bajas(_serie(-1, 0, 5, 4, -1))
    assert (b.semanas_al_empezar, b.semanas_maximas) == (0, 5)
    assert not b.magulladura


def test_una_magulladura_es_la_que_nunca_pasa_de_cero() -> None:
    [b] = bajas(_serie(-1, 0, 0, -1))
    assert b.magulladura


def test_dos_bajas_separadas_por_una_lectura_sano_son_dos() -> None:
    primera, segunda = bajas(_serie(-1, 2, -1, -1, 1, -1))
    assert primera.sano_desde == _dia(2)
    assert segunda.sano_antes == _dia(3)


def test_el_orden_de_las_lecturas_no_importa() -> None:
    serie = _serie(-1, 3, 2, -1)
    assert bajas(list(reversed(serie))) == bajas(serie)


# ── La consulta, contra la base ───────────────────────────────────────────


async def _con_historia(
    niveles: list[int], se_fue: bool = False, tarjetas: list[int | None] | None = None
):
    """El primer jugador del equipo sembrado, con una lectura por semana. Las
    lecturas de los demás no se tocan: siguen sanos o como vinieran."""
    factory, team_id = await seeded_session()
    async with factory() as s:
        player = (
            await s.execute(select(m.Player).where(m.Player.team_id == team_id).limit(1))
        ).scalar_one()
        base = (
            await s.execute(select(m.PlayerSnapshot).where(m.PlayerSnapshot.player_id == player.id))
        ).scalar_one()
        for i, nivel in enumerate(niveles):
            s.add(
                m.PlayerSnapshot(
                    sync_id=base.sync_id,
                    player_id=player.id,
                    captured_at=base.captured_at + timedelta(days=7 * (i + 1)),
                    age_years=base.age_years,
                    age_days=base.age_days,
                    tsi=base.tsi,
                    form=base.form,
                    stamina=base.stamina,
                    experience=base.experience,
                    salary=base.salary,
                    injury_level=nivel,
                    cards=tarjetas[i] if tarjetas else None,
                    content_hash=b"\x01" * 32,
                )
            )
        if se_fue:
            player.left_team_at = base.captured_at
        await s.commit()
        return factory, team_id, player.ht_player_id


def _suyas(out, ht_id: int):
    return [b for b in out.injuries if b.ht_player_id == ht_id]


def test_la_consulta_da_quien_sigue_de_baja_y_desde_cuando() -> None:
    async def run() -> None:
        # Sano la semana 1, lesionado desde la 2; en la 3 le quedan 2 semanas.
        factory, team_id, ht_id = await _con_historia([-1, 3, 2])
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        [b] = _suyas(out, ht_id)
        assert b.weeks == 2
        assert b.start_known
        # Desde la lectura en que se le vio de baja, no desde la última.
        assert out.last_reading_at is not None
        assert b.since < out.last_reading_at
        assert out.readings >= 4

    asyncio.run(run())


def test_el_que_ya_se_curo_no_sale() -> None:
    async def run() -> None:
        factory, team_id, ht_id = await _con_historia([-1, 3, -1])
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        assert _suyas(out, ht_id) == []

    asyncio.run(run())


def test_el_magullado_sale_con_cero_semanas() -> None:
    async def run() -> None:
        factory, team_id, ht_id = await _con_historia([-1, 0])
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        [b] = _suyas(out, ht_id)
        assert b.weeks == 0

    asyncio.run(run())


def test_el_que_ya_no_esta_en_la_plantilla_no_sale() -> None:
    async def run() -> None:
        factory, team_id, ht_id = await _con_historia([-1, 4], se_fue=True)
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        assert _suyas(out, ht_id) == []

    asyncio.run(run())


def test_sin_lecturas_no_revienta() -> None:
    async def run() -> None:
        factory, _, _ = await _con_historia([])
        async with factory() as s:
            out = await LesionesQueryService(s).get(999_999)
        assert (out.readings, out.injuries, out.last_reading_at) == (0, [], None)

    asyncio.run(run())


# ── Tarjetas (2026-12-22) ─────────────────────────────────────────────────


def _tarjetas(*cartas: int | None) -> list[LecturaDeTarjetas]:
    return [LecturaDeTarjetas(D0 + timedelta(days=7 * i), c) for i, c in enumerate(cartas)]


def test_sancionado_desde_la_primera_lectura_de_la_racha() -> None:
    assert sancionado_desde(_tarjetas(1, 3, 3)) == _dia(1)


def test_el_que_ya_cumplio_no_esta_sancionado() -> None:
    assert sancionado_desde(_tarjetas(3, 0)) is None
    assert sancionado_desde(_tarjetas(2)) is None


def test_una_lectura_sin_tarjetas_corta_la_racha() -> None:
    # No se sabe qué había en medio: la racha empieza otra vez.
    assert sancionado_desde(_tarjetas(3, None, 3)) == _dia(2)


def _de(lista, ht_id: int):
    return [x for x in lista if x.ht_player_id == ht_id]


def test_la_consulta_da_el_sancionado() -> None:
    async def run() -> None:
        factory, team_id, ht_id = await _con_historia([-1, -1, -1], tarjetas=[1, 3, 3])
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        [sancion] = _de(out.suspended, ht_id)
        assert sancion.since < (out.last_reading_at or "")
        assert out.cards_read
        assert _de(out.one_yellow_away, ht_id) == []

    asyncio.run(run())


def test_la_consulta_da_al_que_esta_a_una_amarilla() -> None:
    async def run() -> None:
        factory, team_id, ht_id = await _con_historia([-1, -1], tarjetas=[1, 2])
        async with factory() as s:
            out = await LesionesQueryService(s).get(team_id)
        [a] = _de(out.one_yellow_away, ht_id)
        assert a.cards == 2
        assert _de(out.suspended, ht_id) == []

    asyncio.run(run())


def test_sin_tarjetas_leidas_no_se_dice_que_nadie_este_sancionado() -> None:
    async def run() -> None:
        factory, team_id, _ = await _con_historia([-1])
        async with factory() as s:
            # Como las filas de antes de guardar tarjetas: ninguna las trae.
            await s.execute(update(m.PlayerSnapshot).values(cards=None))
            await s.commit()
            out = await LesionesQueryService(s).get(team_id)
        assert not out.cards_read
        assert out.suspended == []

    asyncio.run(run())


def test_el_lector_de_players_xml_saca_las_tarjetas() -> None:
    from pathlib import Path

    from app.infrastructure.chpp.parsers import parse_players

    xml = (Path(__file__).parent / "fixtures" / "players.xml").read_bytes()
    jugadores = parse_players(xml)["players"]
    assert jugadores
    assert all(j["cards"] == 0 for j in jugadores)