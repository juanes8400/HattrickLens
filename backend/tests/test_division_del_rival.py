"""La serie del rival en el Historial de Copa (2026-12-10, opción A).

Se pide una vez por rival, sólo para la Copa de la temporada en curso, y se
guarda en el partido: es la división que tenía al jugarlo.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.application.commands.sync_team import SyncResult, SyncTeamHandler
from app.infrastructure.db import models as m
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

EQUIPO = 537758
LIGA_DEL_PAIS = 19
AHORA = datetime(2026, 9, 20, 21, 40, tzinfo=UTC)
HACE_UNA_TEMPORADA = AHORA - timedelta(weeks=20)
RIVAL, RIVAL_VIEJO = 600_001, 600_002


async def _base():
    engine = create_async_engine(
        "sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(m.Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        s.add(
            m.Team(
                ht_team_id=EQUIPO,
                name="Pulgas Arrechas",
                ht_league_id=LIGA_DEL_PAIS,
                series_name="IV.48",
            )
        )
        s.add(
            m.WorldContext(
                ht_league_id=LIGA_DEL_PAIS,
                league_name="Colombia",
                season=83,
                match_round=8,
                refreshed_at=AHORA,
            )
        )
        # Dos de esta temporada contra el mismo rival (en casa y fuera) y uno
        # de la pasada contra otro.
        for ht_id, cuando, local, visitante in (
            (1, AHORA - timedelta(weeks=1), EQUIPO, RIVAL),
            (2, AHORA, RIVAL, EQUIPO),
            (3, HACE_UNA_TEMPORADA, EQUIPO, RIVAL_VIEJO),
        ):
            s.add(
                m.Match(
                    ht_match_id=ht_id,
                    played_at=cuando,
                    match_type=3,
                    status="FINISHED",
                    home_team_ht_id=local,
                    away_team_ht_id=visitante,
                    home_team_name=str(local),
                    away_team_name=str(visitante),
                )
            )
        await s.commit()
    return factory


class _CHPP:
    def __init__(self) -> None:
        self.pedidos: list[int] = []

    async def fetch(self, file: str, version: str = "latest", **params):
        assert file == "teamdetails"
        self.pedidos.append(params["teamID"])
        return {"teams": [{"ht_team_id": params["teamID"], "series_name": "V.203"}]}


def test_la_serie_del_rival_se_pide_una_vez_y_solo_en_esta_temporada() -> None:
    async def caso():
        factory = await _base()
        chpp = _CHPP()
        handler = SyncTeamHandler(SqlAlchemyUnitOfWork(factory), chpp)
        for _ in range(2):  # la segunda sincronización ya no pregunta
            async with SqlAlchemyUnitOfWork(factory) as uow:
                await handler._sync_division_de_rivales_de_copa(
                    uow, EQUIPO, SyncResult(sync_id=0, status="ok")
                )
                await uow.commit()
        async with factory() as s:
            partidos = {
                mt.ht_match_id: (mt.home_series_name, mt.away_series_name)
                for mt in (await s.execute(select(m.Match))).scalars()
            }
        return chpp.pedidos, partidos

    pedidos, partidos = asyncio.run(caso())
    assert pedidos == [RIVAL]
    assert partidos[1] == ("IV.48", "V.203")
    assert partidos[2] == ("V.203", "IV.48")
    # El de la temporada pasada no: la serie de hoy no es la que tenía entonces.
    assert partidos[3] == (None, None)
