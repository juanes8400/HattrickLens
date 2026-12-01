"""Deja calculado lo que se va a ver, justo al terminar un sync (2026-09-14).

Con la caché por sync (`app/api/cache_por_sync.py`) la segunda visita es
instantánea, pero la primera después de sincronizar seguía pagando todos los
cálculos. Aquí se hacen en segundo plano en cuanto el sync termina, con las
mismas funciones y los mismos parámetros que piden las pantallas, así que
cuando el usuario abre el Dashboard ya está todo guardado.

NUNCA TUMBA NADA: corre aparte del sync, y si algo falla se anota y se sigue
con lo siguiente. Lo peor que puede pasar es que esa pantalla calcule al abrirla,
que es lo que pasaba siempre.

EN UN HILO APARTE (2026-11-30, visto en los registros de Render). El servidor
gratuito tiene 0,15 de CPU. Corriendo en el mismo bucle que atiende las
peticiones, estos veintitantos cálculos lo dejaban mudo 20-30 segundos tras
cada sync; Render no recibía respuesta a su comprobación de salud y reiniciaba
la instancia --cuatro veces la mañana del 30 de noviembre, siempre al terminar
una sincronización--. Ahora corren en UN hilo de trabajo, con su propio bucle y
su propio motor de base: el bucle principal sigue contestando aunque la CPU
vaya justa. Uno solo, en cola, para que dos syncs a la vez no dupliquen la
memoria en un servidor de 512 MB.

UNA SESIÓN POR PASO. Con una sola para todo, un paso que fallaba dejaba la
sesión inservible y los siguientes fallaban detrás (la comparativa de Liga y la
mejor alineación de la jornada, medido el 2026-11-29).
"""

import asyncio
import contextvars
import logging
import threading
import time
from collections.abc import Awaitable, Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

logger = logging.getLogger(__name__)

#: Un paso recibe la sesión y el dueño del equipo (o `None`).
_Paso = Callable[[Any, Any], Awaitable[Any]]

_hilo = ThreadPoolExecutor(max_workers=1, thread_name_prefix="precalentar")
#: Equipos en cola que aún no han empezado: un segundo sync del mismo equipo
#: mientras espera no añade otro turno.
_en_cola: set[int] = set()
_cerrojo = threading.Lock()


def lanzar_precalentado(team_id: int) -> None:
    """Encola el precalentado del equipo en el hilo aparte.

    Se lleva el contexto de la petición: el idioma va en la clave de la caché,
    y sin él todo se guardaría en español aunque el usuario lea en inglés.
    """
    with _cerrojo:
        if team_id in _en_cola:
            return
        _en_cola.add(team_id)
    contexto = contextvars.copy_context()
    _hilo.submit(contexto.run, _trabajo, team_id)


def _trabajo(team_id: int) -> None:
    with _cerrojo:
        _en_cola.discard(team_id)
    inicio = time.monotonic()
    try:
        asyncio.run(_en_su_bucle(team_id))
    except Exception as exc:  # noqa: BLE001, precalentar nunca tumba nada
        logger.info("precalentado del equipo %s: %s", team_id, exc)
    logger.info("precalentado del equipo %s: %.1f s", team_id, time.monotonic() - inicio)


async def _en_su_bucle(team_id: int) -> None:
    """Un motor propio, sin conexiones guardadas: las de un bucle no sirven en
    otro. Se declara la misma base que el principal para que lo guardado lo
    lean las pantallas, y se cierra al acabar."""
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool

    from app.api.cache_por_sync import misma_base, olvidar_base
    from app.core.config import settings
    from app.infrastructure.db.session import engine as principal

    motor = create_async_engine(settings.database_url, poolclass=NullPool)
    misma_base(motor, principal)
    try:
        await precalentar(
            team_id, async_sessionmaker(motor, class_=AsyncSession, expire_on_commit=False)
        )
    finally:
        olvidar_base(motor)
        await motor.dispose()


async def precalentar(team_id: int, fabrica: Callable[[], Any] | None = None) -> None:
    # Imports aquí dentro: estos módulos importan `teams`, que importa este.
    from app.api.v1.endpoints.academy import academia_guardada
    from app.api.v1.endpoints.analysis import _insights_guardadas, lineup
    from app.api.v1.endpoints.analysis.clases import player_class_changes, player_classes
    from app.api.v1.endpoints.cup import cup
    from app.api.v1.endpoints.economy import economy
    from app.api.v1.endpoints.league import (
        league_comparison,
        league_sectores_recientes,
        liga_calculada,
        team_of_the_week,
    )
    from app.api.v1.endpoints.matches import matches
    from app.api.v1.endpoints.player_balance import player_balance
    from app.api.v1.endpoints.precio_comparable import precios_comparables
    from app.api.v1.endpoints.teams import changes_history, dashboard_guardado
    from app.api.v1.endpoints.teams.cambios import last_sync_changes
    from app.api.v1.endpoints.teams.club import club
    from app.api.v1.endpoints.teams.plantilla import plantilla_guardada
    from app.domain.engines.rival_scouting import PitchZoneMethod
    from app.infrastructure.db import models as m
    from app.infrastructure.db.session import SessionLocal

    fabrica = fabrica or SessionLocal

    async with fabrica() as session:
        team = await session.get(m.Team, team_id)
        if team is None:
            return
        con_usuario = team.owner_user_id is not None

    # Lo del Dashboard primero, que es lo que se abre al volver; después lo de
    # las pantallas que se suelen mirar tras sincronizar.
    pasos: list[tuple[str, _Paso]] = [
        # Las dos más lentas medidas en producción (2026-09-14): el Dashboard
        # (5 s) y las alertas (8 s), que además usan la liga.
        ("dashboard", lambda s, u: dashboard_guardado(s, team_id)),
        ("alertas", lambda s, u: _insights_guardadas(s, team_id)),
        ("liga (2.000)", lambda s, u: liga_calculada(s, team_id, 2000)),
        ("sectores", lambda s, u: league_sectores_recientes(team_id, s)),
        ("economía del Dashboard", lambda s, u: economy(team_id, 52, False, s)),
        ("partidos", lambda s, u: matches(team_id, False, None, s)),
        ("subidas", lambda s, u: changes_history(team_id, None, 1, s)),
        (
            "mejor once",
            # POR NOMBRE (2026-11-21): en orden se quedó atrás cuando `lineup`
            # ganó `entrenando`, y la sesión caía en `exclude`: este paso
            # fallaba en silencio y el once nunca se precalentaba. Los valores
            # son los que pide la pantalla sin mandos tocados.
            lambda s, u: lineup(
                team_id,
                formation=None,
                entrenando=False,
                central_defenders=None,
                inner_midfielders=None,
                orders=None,
                exclude=None,
                session=s,
            ),
        ),
        (
            "copa",
            lambda s, u: cup(team_id, PitchZoneMethod.SUBMITTED, PitchZoneMethod.AVERAGE, s),
        ),
        ("liga (10.000)", lambda s, u: liga_calculada(s, team_id, 10_000)),
        ("economía", lambda s, u: economy(team_id, 52, True, s)),
        # Juveniles y su «Formación siguiente partido» leen la misma.
        ("academia", lambda s, u: academia_guardada(s, team_id)),
        # Las que se guardan desde el 2026-11-21 (pedido del usuario: que las
        # páginas carguen más rápido). Cambios es lo primero que se mira tras
        # sincronizar; la plantilla y las clases las usan media aplicación y la
        # ficha de cada jugador.
        ("cambios", lambda s, u: last_sync_changes(team_id, None, s)),
        ("plantilla", lambda s, u: plantilla_guardada(s, team_id)),
        ("clases", lambda s, u: player_classes(team_id, s)),
        ("cambios de clase", lambda s, u: player_class_changes(team_id, s)),
        ("club", lambda s, u: club(team_id, s)),
        ("precios comparables", lambda s, u: precios_comparables(team_id, s)),
        ("balance", lambda s, u: player_balance(team_id, s, None)),
    ]
    if con_usuario:
        pasos.insert(
            2,
            (
                "comparativa de liga",
                # La que pide la flor del Dashboard, con el rival de Copa.
                lambda s, u: league_comparison(team_id, False, True, s, u, incluir_copa=True),
            ),
        )
        # Lo que pide la pestaña Comparativa de Liga al abrirse: la comparativa
        # en escala logarítmica y la mejor alineación de la última jornada en
        # 4-4-2 (2026-09-14).
        pasos += [
            (
                "comparativa de Liga",
                lambda s, u: league_comparison(team_id, True, True, s, u),
            ),
            (
                "mejor alineación de la jornada",
                lambda s, u: team_of_the_week(team_id, "week", "4-4-2", None, None, None, s, u),
            ),
        ]

    for nombre, paso in pasos:
        try:
            async with fabrica() as session:
                equipo = await session.get(m.Team, team_id)
                usuario = (
                    await session.get(m.User, equipo.owner_user_id)
                    if equipo is not None and equipo.owner_user_id
                    else None
                )
                await paso(session, usuario)
        except Exception as exc:  # noqa: BLE001, precalentar nunca tumba nada
            logger.info("precalentado de %s para el equipo %s: %s", nombre, team_id, exc)
