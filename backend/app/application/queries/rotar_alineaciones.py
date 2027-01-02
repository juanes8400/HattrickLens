"""Tus alineaciones, una al lado de otra, para un partido que viene
(2027-01-02, pedido del usuario).

Así prepara él un partido: va rotando alineaciones y mira, contra lo que saca
el rival, si gana el mediocampo, las otras zonas y los lados. Aquí salen las
suyas: la mejor en cada formación, con las zonas que tendría.

Hattrick sólo dice las zonas de la alineación que ya se envió. Las demás se
estiman desde ella (ver `aporte_por_zona`), y si para este partido todavía no
se envió ninguna, desde la última que sí: por eso viaja siempre de cuál salió.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.queries.alineacion_enviada import prediccion_guardada
from app.domain.engines.aporte_por_zona import (
    PUESTO_DE_CASILLA,
    Once,
    estimar_zonas,
    once_de_hattrick,
    once_del_optimizador,
    orden_de,
)
from app.domain.engines.lesiones import SANCIONADO
from app.domain.engines.lineup_optimizer import (
    FORMATIONS,
    TEAM_SPIRIT_ATTITUDE_MULTIPLIER,
    best_lineup,
)
from app.domain.engines.plazas_de_entrenamiento import entrenamiento_de_chpp, puestos_que_entrena
from app.domain.engines.prediccion import RAZON_MEDIO_CASA_FUERA, TIPOS_CON_SEDE, TIPOS_OFICIALES
from app.domain.value_objects.ht_constants import TRAINING_TYPES, match_role_name
from app.infrastructure.db import models as m

#: Hasta cuántos partidos atrás se busca una alineación enviada de la que partir.
PARTIDOS_ATRAS = 10

JUGADORES_DEL_ONCE = 11


@dataclass(frozen=True)
class Punto:
    """Una alineación de la que se saben las zonas, porque las dio Hattrick."""

    partido: m.Match
    once: Once
    zonas: dict[str, float]
    tactica: int | None


@dataclass(frozen=True)
class Mudanza:
    """Alguien que sigue en el once en otro puesto o con otra orden."""

    name: str
    before: str
    before_order: str
    after: str
    after_order: str


@dataclass(frozen=True)
class Cambios:
    """Lo que hay que tocar para pasar de la enviada a ésta."""

    enter: list[str] = field(default_factory=list)
    leave: list[str] = field(default_factory=list)
    move: list[Mudanza] = field(default_factory=list)
    #: Los que entrenaban con la enviada y con ésta no.
    lose_training: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Rotacion:
    formation: str
    zonas: dict[str, float]
    once: Once
    #: `None` si para este partido no hay alineación enviada con la que comparar.
    cambios: Cambios | None


def _once_enviado(partido: m.Match) -> Once | None:
    """Las once casillas de unas órdenes guardadas, o nada si no están todas."""
    try:
        once = once_de_hattrick(json.loads(partido.submitted_lineup_json or ""))
    except (TypeError, ValueError, KeyError, AttributeError):
        return None
    return once if len(once) == JUGADORES_DEL_ONCE else None


def _punto(partido: m.Match, jugadores: Mapping[int, dict[str, Any]]) -> Punto | None:
    zonas = prediccion_guardada(partido)
    once = _once_enviado(partido)
    # Con alguien que ya no está en la plantilla no se sabe cuánto aportaba.
    if zonas is None or once is None or any(q not in jugadores for q, _ in once.values()):
        return None
    return Punto(
        partido,
        once,
        {z: float(v) for z, v in zonas.items()},
        partido.submitted_tactic_type,
    )


def _a_este_partido(
    punto: Punto, partido: m.Match | None, en_casa: bool | None, ht_id: int
) -> Punto:
    """El medio campo de un partido anterior, llevado al que viene: sin su
    actitud y, si los dos tienen sede segura, con la de éste.

    La actitud es la del Manual no Escrito con el espíritu sin efecto (fila
    «Indiferentes»: PIC 0,87, Normal 1, PDT 1,13)."""
    _, pic, normal, mots = next(f for f in TEAM_SPIRIT_ATTITUDE_MULTIPLIER if f[2] == 1.00)
    medio = punto.zonas["midfield"] / {-1: pic, 1: mots}.get(
        punto.partido.submitted_attitude or 0, normal
    )
    if (
        en_casa is not None
        and partido is not None
        and partido.match_type in TIPOS_CON_SEDE
        and punto.partido.match_type in TIPOS_CON_SEDE
    ):
        estaba_en_casa = punto.partido.home_team_ht_id == ht_id
        if en_casa and not estaba_en_casa:
            medio *= RAZON_MEDIO_CASA_FUERA
        elif estaba_en_casa and not en_casa:
            medio /= RAZON_MEDIO_CASA_FUERA
    return Punto(punto.partido, punto.once, {**punto.zonas, "midfield": medio}, punto.tactica)


async def punto_de_partida(
    session: AsyncSession,
    team: m.Team,
    partido: m.Match | None,
    jugadores: Mapping[int, dict[str, Any]],
) -> Punto | None:
    """La alineación enviada para `partido`; si no hay, la última enviada."""
    if partido is not None and (punto := _punto(partido, jugadores)) is not None:
        return punto
    anteriores = await session.scalars(
        select(m.Match)
        .where(
            or_(
                m.Match.home_team_ht_id == team.ht_team_id,
                m.Match.away_team_ht_id == team.ht_team_id,
            ),
            m.Match.submitted_lineup_json.is_not(None),
            m.Match.submitted_rating_midfield.is_not(None),
        )
        .order_by(m.Match.played_at.desc())
        .limit(PARTIDOS_ATRAS)
    )
    en_casa = None if partido is None else partido.home_team_ht_id == team.ht_team_id
    for anterior in anteriores:
        if (punto := _punto(anterior, jugadores)) is not None:
            return _a_este_partido(punto, partido, en_casa, team.ht_team_id)
    return None


async def entrenamiento_actual(session: AsyncSession, team_id: int) -> int | None:
    return await session.scalar(
        select(m.TrainingSnapshot.training_type)
        .where(m.TrainingSnapshot.team_id == team_id)
        .order_by(m.TrainingSnapshot.captured_at.desc())
        .limit(1)
    )


def nombre_del_entrenamiento(tipo: int | None) -> str | None:
    return None if tipo is None else TRAINING_TYPES.get(tipo)


def cambios_entre(
    enviada: Once,
    nueva: Once,
    jugadores: Mapping[int, dict[str, Any]],
    entrenamiento: int | None,
) -> Cambios:
    antes = {quien: (casilla, puesto) for casilla, (quien, puesto) in enviada.items()}
    ahora = {quien: (casilla, puesto) for casilla, (quien, puesto) in nueva.items()}
    clave = entrenamiento_de_chpp(entrenamiento)
    entrenan = puestos_que_entrena(clave) if clave else frozenset()

    def nombre(quien: int) -> str:
        return str(jugadores[quien]["name"])

    def entrena(once: dict[int, tuple[int, str]], quien: int) -> bool:
        return quien in once and PUESTO_DE_CASILLA[once[quien][0]] in entrenan

    return Cambios(
        enter=[nombre(q) for q in ahora if q not in antes],
        leave=[nombre(q) for q in antes if q not in ahora],
        move=[
            Mudanza(
                nombre(q),
                match_role_name(antes[q][0]),
                orden_de(antes[q][1]),
                match_role_name(ahora[q][0]),
                orden_de(ahora[q][1]),
            )
            for q in ahora
            if q in antes and ahora[q] != antes[q]
        ],
        lose_training=[nombre(q) for q in antes if entrena(antes, q) and not entrena(ahora, q)],
    )


def rotaciones(
    punto: Punto,
    partido: m.Match | None,
    jugadores: Mapping[int, dict[str, Any]],
    entrenamiento: int | None,
) -> list[Rotacion]:
    """Tu mejor once en cada formación, el mismo de «Mejor once», con las
    zonas que tendría."""
    oficial = partido is None or partido.match_type in TIPOS_OFICIALES
    plantilla = [j for j in jugadores.values() if not oficial or (j.get("cards") or 0) < SANCIONADO]
    es_la_enviada = partido is not None and punto.partido.ht_match_id == partido.ht_match_id
    salida = []
    for formacion in FORMATIONS:
        try:
            asignados = best_lineup(plantilla, formacion).assignments
        except ValueError:
            continue  # no hay once disponibles
        once = once_del_optimizador(asignados, punto.once)
        zonas = estimar_zonas(punto.zonas, punto.once, once, jugadores)
        if zonas is None:
            continue
        salida.append(
            Rotacion(
                formacion,
                zonas,
                once,
                cambios_entre(punto.once, once, jugadores, entrenamiento)
                if es_la_enviada
                else None,
            )
        )
    return salida
