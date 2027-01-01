"""Tu próximo partido: contra quién, con qué clima y qué once mandaste.

Es la mitad PROPIA de «Preparar partido» (2027-01-02, pedido del usuario). La
del rival --los duelos por zona, sus lados, su táctica-- ya la calcula la
ficha de rival, y la pantalla se la pide a ella: aquí no se repite nada.

Todo sale de lo ya sincronizado, sin llamar a Hattrick.
"""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.queries.squad import SquadQueryService
from app.domain.engines.lesiones import SANCIONADO
from app.domain.engines.prediccion import TIPOS_DE_AMISTOSOS, TIPOS_OFICIALES
from app.domain.value_objects.ht_constants import (
    MATCH_ROLE_CENTRAL_DEFENDER,
    MATCH_ROLE_FORWARD,
    MATCH_ROLE_INNER_MIDFIELDER,
    MATCH_ROLE_WINGBACK,
    MATCH_ROLE_WINGER,
)
from app.domain.value_objects.ht_time import ht_day
from app.infrastructure.db import models as m

#: Un partido que empezó hace menos de esto todavía puede estar jugándose: con
#: la última sincronización de antes del pitido sigue apuntado como próximo.
LO_QUE_DURA_UN_PARTIDO = timedelta(hours=2)

_LINEAS = (
    MATCH_ROLE_WINGBACK | MATCH_ROLE_CENTRAL_DEFENDER,
    MATCH_ROLE_WINGER | MATCH_ROLE_INNER_MIDFIELDER,
    MATCH_ROLE_FORWARD,
)


@dataclass(frozen=True)
class Clima:
    region: str
    weather_id: int
    #: `True` si el partido es al día siguiente del pronóstico.
    manana: bool


@dataclass(frozen=True)
class BajaDelOnce:
    ht_player_id: int
    name: str
    #: "suspended" | "injured" | "bruised"
    kind: str
    weeks: int


@dataclass(frozen=True)
class OnceMandado:
    formation: str | None
    tactic_type: int | None
    absences: list[BajaDelOnce] = field(default_factory=list)


@dataclass(frozen=True)
class ProximoPartido:
    match: m.Match
    is_home: bool
    weather: Clima | None
    lineup: OnceMandado | None

    @property
    def rival_ht_team_id(self) -> int:
        return self.match.away_team_ht_id if self.is_home else self.match.home_team_ht_id

    @property
    def is_friendly(self) -> bool:
        return self.match.match_type in TIPOS_DE_AMISTOSOS


async def clima_del_partido(session: AsyncSession, match: m.Match) -> Clima | None:
    """El clima de ese partido, si el pronóstico guardado sigue vigente.

    Hattrick sólo publica hoy y mañana, así que esto vive de que el último sync
    sea reciente: el pronóstico dice de qué día era su «hoy» y desde ahí se
    sitúa el partido. Fuera de esos dos días no se dice nada: enseñar el clima
    de anteayer como si fuera el de esta tarde sería peor que callar.
    """
    row = await session.scalar(
        select(m.MatchWeather).where(m.MatchWeather.ht_match_id == match.ht_match_id)
    )
    if row is None:
        return None
    dia_partido = ht_day(match.played_at)
    dia_pronostico = ht_day(row.forecast_taken_at)
    if dia_partido is None or dia_pronostico is None:
        return None
    faltan = (dia_partido - dia_pronostico).days
    if faltan == 0:
        return Clima(row.region_name, row.weather_today, manana=False)
    if faltan == 1:
        return Clima(row.region_name, row.weather_tomorrow, manana=True)
    return None


def formacion_de(puestos: list[int]) -> str | None:
    """«4-4-2», contando cuántos hay en cada línea. `None` sin ninguno."""
    lineas = [sum(1 for p in puestos if p in linea) for linea in _LINEAS]
    return "-".join(str(n) for n in lineas) if any(lineas) else None


def bajas_del_once(
    once: list[int],
    plantilla: dict[int, tuple[m.PlayerSnapshot, m.Player]],
    *,
    oficial: bool,
) -> list[BajaDelOnce]:
    """Quién de ese once no puede jugar, o juega tocado.

    La sanción sólo cuenta en los oficiales: en un amistoso puede jugar."""
    bajas = []
    for ht_id in once:
        if ht_id not in plantilla:
            continue
        snap, jugador = plantilla[ht_id]
        nombre = f"{jugador.first_name} {jugador.last_name}".strip()
        if oficial and (snap.cards or 0) >= SANCIONADO:
            bajas.append(BajaDelOnce(ht_id, nombre, "suspended", 0))
        if snap.injury_level >= 1:
            bajas.append(BajaDelOnce(ht_id, nombre, "injured", snap.injury_level))
        elif snap.injury_level == 0:
            bajas.append(BajaDelOnce(ht_id, nombre, "bruised", 0))
    # Primero lo que obliga a cambiar el once.
    return sorted(bajas, key=lambda b: b.kind == "bruised")


class ProximoPartidoQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, team_id: int, ahora: datetime | None = None) -> ProximoPartido | None:
        team = await self._s.get(m.Team, team_id)
        if team is None:
            return None
        desde = (ahora or datetime.now(UTC)) - LO_QUE_DURA_UN_PARTIDO
        match: m.Match | None = await self._s.scalar(
            select(m.Match)
            .where(
                or_(
                    m.Match.home_team_ht_id == team.ht_team_id,
                    m.Match.away_team_ht_id == team.ht_team_id,
                ),
                # Los mismos tipos que sabe analizar la ficha de rival: duelos,
                # escaleras y torneos no son «el próximo partido» en esta app.
                m.Match.match_type.in_(TIPOS_OFICIALES + TIPOS_DE_AMISTOSOS),
                ~m.Match.status.ilike("finished"),
                m.Match.played_at >= desde,
            )
            .order_by(m.Match.played_at)
            .limit(1)
        )
        if match is None:
            return None
        return ProximoPartido(
            match=match,
            is_home=match.home_team_ht_id == team.ht_team_id,
            weather=await clima_del_partido(self._s, match),
            lineup=await self._once(team_id, match),
        )

    async def _once(self, team_id: int, match: m.Match) -> OnceMandado | None:
        if not match.submitted_lineup_json:
            return None
        try:
            filas = [
                (int(f["role_id"]), int(f["ht_player_id"]))
                for f in json.loads(match.submitted_lineup_json)
                if f.get("ht_player_id")
            ]
        except (TypeError, ValueError, KeyError, AttributeError):
            return None
        plantilla = {
            jugador.ht_player_id: (snap, jugador)
            for snap, jugador in await SquadQueryService(self._s)._latest(team_id)
        }
        return OnceMandado(
            formation=formacion_de([puesto for puesto, _ in filas]),
            tactic_type=match.submitted_tactic_type,
            absences=bajas_del_once(
                [ht_id for _, ht_id in filas],
                plantilla,
                oficial=match.match_type in TIPOS_OFICIALES,
            ),
        )
