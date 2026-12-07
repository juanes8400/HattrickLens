"""La consulta de la cuenta de ojeadores: de quién es cada canterano.

Reporte del usuario, 2026-12-07: salía «Sin enlazar con su ficha de mayores,
así que su dinero no está en esta cuenta: …» con siete nombres, y no se
entendía qué advertía. Seis eran juveniles despedidos (no dejaron dinero) y
uno, Ireneo Rodríguez, un recién ascendido que sigue en la plantilla.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.application.queries.ojeadores import OjeadoresQueryService
from app.infrastructure.db import models as m

AHORA = datetime.now(UTC).replace(tzinfo=None)


async def _cuenta() -> dict:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(m.Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        team = m.Team(ht_team_id=537758, name="Pulgas Arrechas", currency_rate=10.0)
        s.add(team)
        await s.flush()
        s.add(
            m.YouthScout(
                team_id=team.id,
                ht_scout_id=5,
                name="Ojeador",
                hired_at=AHORA - timedelta(days=120),
                last_seen_at=AHORA,
            )
        )
        juveniles = []
        for i, (nombre, apellido) in enumerate(
            [("Ireneo", "Rodríguez"), ("Alirio", "Asprilla")], start=1
        ):
            j = m.YouthPlayer(
                ht_youth_player_id=1000 + i,
                team_id=team.id,
                first_name=nombre,
                last_name=apellido,
                arrived_at=AHORA - timedelta(days=100),
                left_at=AHORA - timedelta(days=1),
            )
            s.add(j)
            juveniles.append(j)
        await s.flush()
        for j in juveniles:
            s.add(m.YouthScoutReport(youth_player_id=j.id, scout_id=5, fetched_at=AHORA))
        # Ireneo ascendió y sigue: está en la plantilla con un id NUEVO.
        # Alirio no está en ningún sitio: lo despidieron de juvenil.
        s.add(
            m.Player(
                ht_player_id=518514085,
                team_id=team.id,
                first_name="Ireneo",
                last_name="Rodríguez",
                mother_club_team_id=537758,
            )
        )
        await s.commit()
        return await OjeadoresQueryService(s).get(team.id)


def test_no_hay_lista_de_sin_enlazar() -> None:
    data = asyncio.run(_cuenta())
    assert "unlinked" not in data


def test_el_despedido_y_el_ascendido_cuentan_como_traidos_sin_dinero() -> None:
    data = asyncio.run(_cuenta())
    (fila,) = data["scouts"]
    assert fila["found"] == 2
    por_nombre = {p["name"]: p for p in fila["players"]}
    assert set(por_nombre) == {"Ireneo Rodríguez", "Alirio Asprilla"}
    assert all(p["net"] == 0 for p in por_nombre.values())
    assert data["totals"]["income"] == 0
