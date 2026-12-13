"""Un canterano que llega sale en Cambios (2026-12-12, pedido del usuario)."""

import asyncio
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.application.commands.sync_team import SyncResult, SyncTeamHandler
from app.i18n.traductor import traductor
from app.infrastructure.db import models as m
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork


def _juvenil(ht_id: int, edad: int = 15) -> dict:
    return {
        "ht_youth_player_id": ht_id,
        "first_name": "Juan",
        "last_name": f"Canterano{ht_id}",
        "age_years": edad,
        "age_days": 10,
        "arrival_date": "",
        "can_be_promoted_in": 0,
        "minutes_last_match": 0,
        "last_match_date": "",
        "specialty": 0,
    }


def _sincroniza_listas(*listas: list[dict]) -> list[list[dict]]:
    async def go():
        engine = create_async_engine(
            "sqlite+aiosqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        async with engine.begin() as conn:
            await conn.run_sync(m.Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as s:
            equipo = m.Team(ht_team_id=1, name="Test FC", currency_rate=1.0)
            s.add(equipo)
            await s.commit()
            team_id = equipo.id
        uow = SqlAlchemyUnitOfWork(factory)
        cambios = []
        for lista in listas:
            result = SyncResult(sync_id=1, status="running")
            async with uow:
                await SyncTeamHandler(uow, object())._persist_youth(
                    uow, 1, team_id, {"youth_players": lista}, datetime.now(UTC), result
                )
                await uow.commit()
            cambios.append(result.changes)
        return cambios

    return asyncio.run(go())


def test_el_canterano_nuevo_sale_en_cambios_con_su_edad() -> None:
    primera, segunda = _sincroniza_listas(
        [_juvenil(1), _juvenil(2)],
        [_juvenil(1), _juvenil(2), _juvenil(3, edad=16)],
    )
    assert primera == [], "la primera lectura de la academia no anuncia a nadie"
    assert len(segunda) == 1
    assert segunda[0]["category"] == "juveniles"
    assert segunda[0]["summary"] == "Juan Canterano3 llegó a la cantera con 16 años"


def test_quien_ya_estaba_no_vuelve_a_anunciarse() -> None:
    *_, tercera = _sincroniza_listas(
        [_juvenil(1)],
        [_juvenil(1), _juvenil(2)],
        [_juvenil(1), _juvenil(2)],
    )
    assert tercera == []


def test_la_llegada_se_traduce() -> None:
    t = traductor("en")
    assert t is not None
    assert t.texto("Juan Pérez llegó a la cantera con 16 años") == (
        "Juan Pérez joined the youth academy aged 16"
    )
