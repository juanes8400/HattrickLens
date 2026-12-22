"""Lesiones: quién de la plantilla está de baja ahora.

Sale del `InjuryLevel` de cada lectura de la plantilla, sin pedir nada nuevo
a CHPP. Desde cuándo está de baja lo decide `domain.engines.lesiones`; aquí
sólo se leen los datos y se les pone nombre. Sólo lo actual: el usuario no
quiere historial (2026-12-21).
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.engines import lesiones as motor
from app.infrastructure.db import models as m


@dataclass
class BajaActual:
    ht_player_id: int
    name: str
    #: Las semanas que prevé Hattrick en la última lectura; 0 es magullado y
    #: puede jugar.
    weeks: int
    #: La primera lectura en que se le vio de baja.
    since: str
    #: Falso si ya estaba de baja la primera vez que se le leyó: entonces no
    #: se sabe desde cuándo, sólo que desde antes de `since`.
    start_known: bool


@dataclass
class Lesiones:
    readings: int
    last_reading_at: str | None
    injuries: list[BajaActual]


class LesionesQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, team_id: int) -> Lesiones:
        lecturas = (
            await self._s.execute(
                select(
                    m.Player.id,
                    m.Player.ht_player_id,
                    m.Player.first_name,
                    m.Player.last_name,
                    m.PlayerSnapshot.captured_at,
                    m.PlayerSnapshot.injury_level,
                )
                .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
                .where(m.Player.team_id == team_id, m.Player.left_team_at.is_(None))
            )
        ).all()

        por_jugador: dict[int, list[motor.Lectura]] = defaultdict(list)
        datos: dict[int, tuple[int, str]] = {}
        momentos: set[datetime] = set()
        for pid, ht_id, nombre, apellido, cuando, nivel in lecturas:
            por_jugador[pid].append(motor.Lectura(cuando, nivel))
            datos[pid] = (ht_id, f"{nombre} {apellido}".strip())
            momentos.add(cuando)

        ultima = max(momentos) if momentos else None
        resultado: list[BajaActual] = []
        for pid, serie in por_jugador.items():
            ht_id, nombre = datos[pid]
            for baja in motor.bajas(serie):
                # Sigue tocado en su última lectura, que para uno de la
                # plantilla es la de la última sincronización.
                if not baja.abierta:
                    continue
                resultado.append(
                    BajaActual(
                        ht_player_id=ht_id,
                        name=nombre,
                        weeks=baja.semanas_ahora,
                        since=baja.visto_desde.isoformat(),
                        start_known=baja.sano_antes is not None,
                    )
                )
        # Lo más largo arriba: es lo que más pesa al alinear.
        resultado.sort(key=lambda b: (-b.weeks, b.name))

        return Lesiones(
            readings=len(momentos),
            last_reading_at=None if ultima is None else ultima.isoformat(),
            injuries=resultado,
        )
