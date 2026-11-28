"""Jugadores → Mapas (2026-11-28, pedido del usuario): cada jugador de la
plantilla actual trae la zona del mapa de su nacionalidad, con las mismas
reglas que el mapa de Transferencias."""

import asyncio

from sqlalchemy import select

from app.application.queries.squad import SquadQueryService
from app.infrastructure.db import models as m
from tests.conftest import seeded_session


def test_cada_jugador_trae_la_zona_de_su_nacionalidad() -> None:
    async def run() -> dict[int, str | None]:
        factory, team_id = await seeded_session()
        async with factory() as s:
            # Uno de ellos, escocés: en Hattrick es «GB» como los ingleses, y
            # en el mapa va aparte.
            primero = (
                await s.execute(
                    select(m.PlayerSnapshot)
                    .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
                    .where(m.Player.team_id == team_id)
                    .limit(1)
                )
            ).scalar_one()
            s.add(
                m.WorldContext(
                    ht_league_id=26, country_id=15, country_code="GB", country_name="Scotland"
                )
            )
            primero.country_id = 15
            await s.commit()
            plantilla = await SquadQueryService(s).get(team_id)
        assert plantilla is not None
        return {p.ht_player_id: p.map_region for p in plantilla.players}

    zonas = asyncio.run(run())
    assert "gb-sct" in zonas.values()
    # El resto, con su código en minúscula o sin dato, nunca un «GB» suelto.
    assert all(z is None or z == z.lower() for z in zonas.values())
