"""Bajas: quién de la plantilla está lesionado, magullado o sancionado ahora.

Sale de las lecturas de la plantilla (`InjuryLevel` y `Cards` de players.xml),
sin pedir nada nuevo a CHPP. Desde cuándo lo decide `domain.engines.lesiones`;
aquí sólo se leen los datos y se les pone nombre. Sólo lo actual: el usuario
no quiere historial (2026-12-21). Las tarjetas, desde el 2026-12-22.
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
class Sancion:
    ht_player_id: int
    name: str
    #: La primera lectura de la racha en que ya estaba sancionado.
    since: str


@dataclass
class Amonestado:
    """Lleva dos amarillas: una más y se pierde el siguiente partido."""

    ht_player_id: int
    name: str
    cards: int


@dataclass
class Lesiones:
    readings: int
    last_reading_at: str | None
    injuries: list[BajaActual]
    suspended: list[Sancion]
    one_yellow_away: list[Amonestado]
    #: Falso hasta la primera lectura que trae tarjetas: hasta entonces no se
    #: puede decir que nadie esté sancionado.
    cards_read: bool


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
                    m.PlayerSnapshot.cards,
                )
                .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
                .where(m.Player.team_id == team_id, m.Player.left_team_at.is_(None))
            )
        ).all()

        por_jugador: dict[int, list[motor.Lectura]] = defaultdict(list)
        tarjetas: dict[int, list[motor.LecturaDeTarjetas]] = defaultdict(list)
        datos: dict[int, tuple[int, str]] = {}
        momentos: set[datetime] = set()
        for pid, ht_id, nombre, apellido, cuando, nivel, cards in lecturas:
            por_jugador[pid].append(motor.Lectura(cuando, nivel))
            tarjetas[pid].append(motor.LecturaDeTarjetas(cuando, cards))
            datos[pid] = (ht_id, f"{nombre} {apellido}".strip())
            momentos.add(cuando)

        ultima = max(momentos) if momentos else None
        resultado: list[BajaActual] = []
        sancionados: list[Sancion] = []
        a_una: list[Amonestado] = []
        tarjetas_leidas = False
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

            suyas = tarjetas[pid]
            ahora = max(suyas, key=lambda le: le.captured_at).cards
            if ahora is None:
                continue
            tarjetas_leidas = True
            desde = motor.sancionado_desde(suyas)
            if desde is not None:
                sancionados.append(Sancion(ht_id, nombre, desde.isoformat()))
            elif ahora == motor.A_UNA_AMARILLA:
                a_una.append(Amonestado(ht_id, nombre, ahora))

        # Lo más largo arriba: es lo que más pesa al alinear.
        resultado.sort(key=lambda b: (-b.weeks, b.name))
        sancionados.sort(key=lambda s: s.name)
        a_una.sort(key=lambda a: a.name)

        return Lesiones(
            readings=len(momentos),
            last_reading_at=None if ultima is None else ultima.isoformat(),
            injuries=resultado,
            suspended=sancionados,
            one_yellow_away=a_una,
            cards_read=tarjetas_leidas,
        )
