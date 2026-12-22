"""Lesiones: quién de la plantilla está de baja ahora (2026-12-21)."""

from dataclasses import asdict
from typing import Any, cast

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_team_owner
from app.api.v1.endpoints.arena import _camel
from app.application.queries.lesiones import LesionesQueryService
from app.infrastructure.db.session import get_session

router = APIRouter()


@router.get(
    "/teams/{team_id}/injuries",
    summary="Quién está de baja ahora, de las lecturas de la plantilla",
    dependencies=[Depends(require_team_owner)],
)
async def injuries(
    team_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Cada jugador de baja, con las semanas que prevé Hattrick en la última
    lectura y desde qué lectura está así. No se estima la vuelta.
    """
    data = await LesionesQueryService(session).get(team_id)
    return cast(dict[str, Any], _camel(asdict(data)))
