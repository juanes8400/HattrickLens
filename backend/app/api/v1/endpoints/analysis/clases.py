"""Clasificación de jugadores: la plantilla partida por las clasificaciones de
la app y por las propias del usuario (2026-11-18), cada una con sus grupos.
Crear, renombrar y borrar clasificaciones y grupos, y poner a cada jugador en
uno por clasificación.

Las reglas viven en `domain/engines/clases_de_jugador.py`.
"""

from datetime import UTC, datetime
from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.cache_por_sync import olvidar, por_sync
from app.api.deps import require_team_owner
from app.application.queries.cambios_de_clase import cambios_de_clase
from app.application.queries.clases_de_jugador import (
    ClasesDeJugadorQueryService,
    clasificaciones_del_equipo,
    grupos_del_equipo,
)
from app.domain.engines.career_stage_engine import (
    PEAK_MAX_AGE,
    ROTATION_BELOW_PERCENTILE,
    YOUNG_MAX_AGE,
)
from app.domain.engines.clases_de_jugador import CORTE_DE_CERCA, TOPE_DE_UNA_ETAPA, Once
from app.domain.engines.lineup_optimizer import _positions
from app.infrastructure.db import models as m
from app.infrastructure.db.session import get_session

router = APIRouter()

#: La clave de las clases en la caché por sync: la leen la ruta y las que la
#: olvidan al editar grupos o clasificaciones.
CLAVE_DE_CLASES = "clases-de-jugador"

#: Los colores que se pueden elegir para un grupo propio. La pantalla tiene
#: la misma lista; cualquier otro valor se rechaza.
COLORES = ("blue", "red", "green", "orange", "purple", "teal", "gray")
#: Más grupos que esto no caben en la pantalla de un vistazo (por
#: clasificación).
MAX_GRUPOS = 12
#: Cada clasificación propia es una columna más en Jugadores.
MAX_CLASIFICACIONES = 8


def _once(o: Once) -> dict[str, Any]:
    etiquetas = _positions()
    return {
        "formation": o.formation,
        "slots": [
            {
                "slot": c.slot,
                "base": c.base,
                "position": c.position,
                "label": etiquetas.get(c.position, "") if c.position else None,
                "htPlayerId": c.ht_player_id,
                "rating": c.rating,
            }
            for c in o.casillas
        ],
    }


@router.get(
    "/teams/{team_id}/player-classes",
    summary="Clases de Jugador: titularidad, rentabilidad deportiva, etapa y grupos propios",
    dependencies=[Depends(require_team_owner)],
)
async def player_classes(
    team_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    if await session.get(m.Team, team_id) is None:
        raise HTTPException(404, f"team {team_id} not found")

    # GUARDADO HASTA EL PRÓXIMO SYNC (2026-11-21, pedido del usuario: que la
    # ficha de un jugador cargue más rápido). Las clases sólo cambian al
    # sincronizar, salvo los grupos y clasificaciones propios, y cada ruta que
    # los edita la olvida (`olvidar`). Antes cada ficha, cada filtro de clases
    # y cada pantalla que las enseña volvían a analizar la plantilla entera.
    async def calcular() -> dict[str, Any]:
        return await _clases_de_jugador(session, team_id)

    return cast(dict[str, Any], await por_sync(session, team_id, CLAVE_DE_CLASES, (), calcular))


async def _clases_de_jugador(session: AsyncSession, team_id: int) -> dict[str, Any]:
    c = await ClasesDeJugadorQueryService(session).get(team_id)
    return {
        "formations": list(c.formations),
        "experience": c.experience,
        "starters": [_once(o) for o in c.onces_titular],
        "substitutes": [_once(o) for o in c.onces_suplencia],
        "medians": (
            {"htms28": c.corte.mediana_htms28, "salary": c.corte.mediana_sueldo}
            if c.corte
            else None
        ),
        "currency": c.currency,
        # `classificationName` y `groupName`, y no `name`: el servidor traduce
        # los campos `name`, y lo que escribe el usuario no se traduce.
        "classifications": [
            {
                "id": cl.id,
                "classificationName": cl.name,
                "groups": [{"id": g.id, "groupName": g.name, "color": g.color} for g in cl.groups],
            }
            for cl in c.classifications
        ],
        # Los cortes de la Etapa de carrera, para que la pantalla los explique
        # con los números del motor y no con una copia que se quede vieja.
        "stageRules": {
            "youngMaxAge": YOUNG_MAX_AGE,
            "peakMaxAge": PEAK_MAX_AGE,
            "rotationBelowPercentile": ROTATION_BELOW_PERCENTILE,
            "splitAbove": TOPE_DE_UNA_ETAPA,
        },
        # Dimensión económica: recuperar al menos esto es «cerca del equilibrio».
        "economicNearShare": CORTE_DE_CERCA,
        "players": [
            {
                "htPlayerId": j.ht_player_id,
                "name": j.name,
                "shortName": j.short_name,
                "ageYears": j.age_years,
                "ageDays": j.age_days,
                "htms": j.htms,
                "htms28": j.htms28,
                "salary": j.salary,
                "tsi": j.tsi,
                "titularidad": j.titularidad,
                "rentabilidad": j.rentabilidad,
                "economica": j.economica,
                "economia": {
                    "cost": j.economia.costo,
                    "netMin": j.economia.minimo,
                    "netMean": j.economia.media,
                    "netMax": j.economia.maximo,
                    "sales": j.economia.ventas,
                },
                "etapa": {
                    "stage": j.etapa.stage,
                    "confirmed": j.etapa.confirmed,
                    "percentile": j.etapa.percentile,
                    "rising": j.etapa.rising,
                    "falling": j.etapa.falling,
                    "hasSufficientHistory": j.etapa.has_sufficient_history,
                    "side": j.etapa.lado,
                },
                # Claves de texto: así llegan en JSON de todas formas.
                "groupIds": {str(k): v for k, v in j.group_ids.items()},
            }
            for j in c.players
        ],
    }


class ClasificacionBody(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class GrupoBody(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    color: str
    classification_id: int = Field(alias="classificationId")


class GrupoCambio(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=40)
    color: str | None = None


class MiembroBody(BaseModel):
    classification_id: int = Field(alias="classificationId")
    #: None devuelve al jugador a «Sin grupo» en esa clasificación. En la
    #: petición se llama `groupId`, como el resto de campos que lee la pantalla.
    group_id: int | None = Field(alias="groupId")


def _color_valido(color: str) -> None:
    if color not in COLORES:
        raise HTTPException(400, f"color desconocido: {color}, válidos: {', '.join(COLORES)}")


async def _clasificacion(
    session: AsyncSession, team_id: int, classification_id: int
) -> m.PlayerClassification:
    c = await session.get(m.PlayerClassification, classification_id)
    if c is None or c.team_id != team_id:
        raise HTTPException(404, f"clasificación {classification_id} no existe en este equipo")
    return c


async def _grupo(session: AsyncSession, team_id: int, group_id: int) -> m.PlayerGroup:
    grupo = await session.get(m.PlayerGroup, group_id)
    if grupo is None or grupo.team_id != team_id:
        raise HTTPException(404, f"grupo {group_id} no existe en este equipo")
    return grupo


def _clasificacion_json(c: m.PlayerClassification) -> dict[str, Any]:
    return {"id": c.id, "classificationName": c.name}


@router.post(
    "/teams/{team_id}/player-classifications",
    summary="Crear una clasificación propia",
    dependencies=[Depends(require_team_owner)],
)
async def crear_clasificacion(
    team_id: int, body: ClasificacionBody, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    if len(await clasificaciones_del_equipo(session, team_id)) >= MAX_CLASIFICACIONES:
        raise HTTPException(400, f"como mucho {MAX_CLASIFICACIONES} clasificaciones")
    c = m.PlayerClassification(
        team_id=team_id, name=body.name.strip(), created_at=datetime.now(UTC)
    )
    session.add(c)
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return _clasificacion_json(c)


@router.patch(
    "/teams/{team_id}/player-classifications/{classification_id}",
    summary="Renombrar una clasificación propia",
    dependencies=[Depends(require_team_owner)],
)
async def renombrar_clasificacion(
    team_id: int,
    classification_id: int,
    body: ClasificacionBody,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    c = await _clasificacion(session, team_id, classification_id)
    c.name = body.name.strip()
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return _clasificacion_json(c)


@router.delete(
    "/teams/{team_id}/player-classifications/{classification_id}",
    summary="Borrar una clasificación propia, con sus grupos",
    dependencies=[Depends(require_team_owner)],
)
async def borrar_clasificacion(
    team_id: int, classification_id: int, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    c = await _clasificacion(session, team_id, classification_id)
    # Explícito y no por la clave foránea: SQLite no las aplica sin pedírselo.
    await session.execute(
        delete(m.PlayerGroupMember).where(
            m.PlayerGroupMember.team_id == team_id,
            m.PlayerGroupMember.classification_id == classification_id,
        )
    )
    await session.execute(
        delete(m.PlayerGroup).where(
            m.PlayerGroup.team_id == team_id,
            m.PlayerGroup.classification_id == classification_id,
        )
    )
    await session.delete(c)
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return {"deleted": classification_id}


@router.post(
    "/teams/{team_id}/player-groups",
    summary="Crear un grupo en una clasificación propia",
    dependencies=[Depends(require_team_owner)],
)
async def crear_grupo(
    team_id: int, body: GrupoBody, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    _color_valido(body.color)
    await _clasificacion(session, team_id, body.classification_id)
    suyos = [
        g
        for g in await grupos_del_equipo(session, team_id)
        if g.classification_id == body.classification_id
    ]
    if len(suyos) >= MAX_GRUPOS:
        raise HTTPException(400, f"como mucho {MAX_GRUPOS} grupos por clasificación")
    grupo = m.PlayerGroup(
        team_id=team_id,
        classification_id=body.classification_id,
        name=body.name.strip(),
        color=body.color,
        created_at=datetime.now(UTC),
    )
    session.add(grupo)
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return {"id": grupo.id, "groupName": grupo.name, "color": grupo.color}


@router.patch(
    "/teams/{team_id}/player-groups/{group_id}",
    summary="Renombrar o cambiar el color de un grupo propio",
    dependencies=[Depends(require_team_owner)],
)
async def cambiar_grupo(
    team_id: int, group_id: int, body: GrupoCambio, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    grupo = await _grupo(session, team_id, group_id)
    if body.name is not None:
        grupo.name = body.name.strip()
    if body.color is not None:
        _color_valido(body.color)
        grupo.color = body.color
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return {"id": grupo.id, "groupName": grupo.name, "color": grupo.color}


@router.delete(
    "/teams/{team_id}/player-groups/{group_id}",
    summary="Borrar un grupo propio; sus jugadores vuelven a «Sin grupo»",
    dependencies=[Depends(require_team_owner)],
)
async def borrar_grupo(
    team_id: int, group_id: int, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    grupo = await _grupo(session, team_id, group_id)
    await session.execute(
        delete(m.PlayerGroupMember).where(
            m.PlayerGroupMember.team_id == team_id, m.PlayerGroupMember.group_id == group_id
        )
    )
    await session.delete(grupo)
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return {"deleted": group_id}


@router.put(
    "/teams/{team_id}/player-groups/members/{ht_player_id}",
    summary="Poner a un jugador en un grupo de una clasificación propia, o sacarlo",
    dependencies=[Depends(require_team_owner)],
)
async def poner_en_grupo(
    team_id: int,
    ht_player_id: int,
    body: MiembroBody,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    await _clasificacion(session, team_id, body.classification_id)
    if body.group_id is not None:
        grupo = await _grupo(session, team_id, body.group_id)
        if grupo.classification_id != body.classification_id:
            raise HTTPException(400, "ese grupo es de otra clasificación")
    jugador = await session.scalar(
        select(m.Player).where(m.Player.ht_player_id == ht_player_id, m.Player.team_id == team_id)
    )
    if jugador is None:
        raise HTTPException(404, f"player {ht_player_id} not found in team {team_id}")
    actual = await session.scalar(
        select(m.PlayerGroupMember).where(
            m.PlayerGroupMember.team_id == team_id,
            m.PlayerGroupMember.ht_player_id == ht_player_id,
            m.PlayerGroupMember.classification_id == body.classification_id,
        )
    )
    if body.group_id is None:
        if actual is not None:
            await session.delete(actual)
    elif actual is None:
        session.add(
            m.PlayerGroupMember(
                team_id=team_id,
                ht_player_id=ht_player_id,
                classification_id=body.classification_id,
                group_id=body.group_id,
            )
        )
    else:
        actual.group_id = body.group_id
    await session.commit()
    olvidar(team_id, CLAVE_DE_CLASES)
    return {
        "htPlayerId": ht_player_id,
        "classificationId": body.classification_id,
        "groupId": body.group_id,
    }


@router.get(
    "/teams/{team_id}/player-classes/changes",
    summary="Quién cambió de clase desde la sincronización anterior",
    dependencies=[Depends(require_team_owner)],
)
async def player_class_changes(
    team_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Para Cambios (2026-11-18). La primera llamada tras una sincronización
    guarda la lectura de esa sincronización; ver `cambios_de_clase`."""
    if await session.get(m.Team, team_id) is None:
        raise HTTPException(404, f"team {team_id} not found")

    # Sólo cuenta las tres clases de la app, que no se editan a mano: se
    # guarda hasta el próximo sync sin nada que olvidar (2026-11-21). La
    # primera llamada tras un sync sigue escribiendo su lectura.
    async def calcular() -> dict[str, Any]:
        return await _cambios_de_clase(session, team_id)

    return cast(dict[str, Any], await por_sync(session, team_id, "cambios-de-clase", (), calcular))


async def _cambios_de_clase(session: AsyncSession, team_id: int) -> dict[str, Any]:
    c = await cambios_de_clase(session, team_id)
    return {
        "syncId": c.sync_id,
        "previousSyncId": c.previous_sync_id,
        "changes": [
            {
                "htPlayerId": x.ht_player_id,
                # `playerName` y no `name`: el servidor traduce los `name`.
                "playerName": x.name,
                "classification": x.clasificacion,
                "before": x.antes,
                "after": x.ahora,
            }
            for x in c.changes
        ],
    }
