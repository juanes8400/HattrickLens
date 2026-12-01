"""2026-12-01, visto por el usuario: dos jugadores nuevos subieron de
experiencia; el +1 salía en «Último cambio» y desaparecía en «Siempre».

El cierre más antiguo es anterior a su llegada: no estaban en él y se
quedaban sin base. Ahora se comparan con su primera lectura en el club.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.application.queries.squad import SquadQueryService
from app.infrastructure.db import models as m

# Un miércoles: así cada lectura cae en su propia semana ISO.
HOY = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _lectura(sync: m.Sync, jugador: m.Player, cuando: datetime, experiencia: int):
    return m.PlayerSnapshot(
        sync_id=sync.id,
        player_id=jugador.id,
        captured_at=cuando,
        age_years=25,
        age_days=10,
        tsi=1000,
        form=5,
        stamina=5,
        experience=experiencia,
        salary=1000,
        specialty=0,
        injury_level=-1,
        is_transfer_listed=False,
        loyalty=5,
        leadership=3,
        agreeability=0,
        aggressiveness=0,
        honesty=0,
        keeper=1,
        defending=5,
        playmaking=5,
        winger=5,
        passing=5,
        scoring=5,
        set_pieces=5,
        content_hash=bytes([sync.id, jugador.id]) * 16,
    )


async def _sembrar(llegada_hace_semanas: int):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(m.Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        team = m.Team(ht_team_id=537758, name="Pulgas Arrechas")
        s.add(team)
        await s.flush()
        viejo = m.Player(ht_player_id=1, team_id=team.id, first_name="Viejo", last_name="Conocido")
        nuevo = m.Player(ht_player_id=2, team_id=team.id, first_name="Recién", last_name="Llegado")
        s.add_all([viejo, nuevo])
        await s.flush()
        # Cinco cierres semanales; el nuevo llega hace `llegada_hace_semanas`
        # con experiencia 4 y hoy tiene 5.
        for hace in (4, 3, 2, 1, 0):
            cuando = HOY - timedelta(weeks=hace)
            sync = m.Sync(
                user_id=1,
                team_id=team.id,
                kind="players",
                status="completed",
                started_at=cuando,
            )
            s.add(sync)
            await s.flush()
            s.add(_lectura(sync, viejo, cuando, 7))
            if hace <= llegada_hace_semanas:
                s.add(_lectura(sync, nuevo, cuando, 5 if hace == 0 else 4))
        await s.commit()
        return factory, team.id


def _experiencia(resp, ht_player_id: int) -> int | None:
    jugador = next(p for p in resp.players if p.ht_player_id == ht_player_id)
    return jugador.deltas.get("experience")


def test_siempre_compara_al_recien_llegado_con_su_llegada() -> None:
    async def run() -> None:
        factory, team_id = await _sembrar(llegada_hace_semanas=2)
        async with factory() as s:
            siempre = await SquadQueryService(s).get(team_id, comparison_window="all")
            cambio = await SquadQueryService(s).get(team_id, comparison_window="change")
        assert _experiencia(cambio, 2) == 1
        assert _experiencia(siempre, 2) == 1
        # El que ya estaba sigue comparándose con el cierre más antiguo.
        assert _experiencia(siempre, 1) is None

    asyncio.run(run())


def test_el_que_llego_esta_semana_sigue_sin_base() -> None:
    """Misma regla que «Último cambio»: lo de la semana en curso no es
    todavía una tendencia."""

    async def run() -> None:
        factory, team_id = await _sembrar(llegada_hace_semanas=0)
        async with factory() as s:
            siempre = await SquadQueryService(s).get(team_id, comparison_window="all")
        jugador = next(p for p in siempre.players if p.ht_player_id == 2)
        assert jugador.deltas == {}

    asyncio.run(run())
