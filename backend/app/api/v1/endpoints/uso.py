"""Qué funcionalidad usa la gente.

2026-08-26, pedido por el usuario. Dos rutas: una donde el navegador deja lo
que ha hecho, y otra que devuelve el resumen ya masticado.

Lo que se guarda y lo que NO:

- Sí: el módulo, la etiqueta del control pulsado, el instante exacto, la
  sesión y el tiempo con la pestaña visible.
- No: nada que el usuario escriba. Ni el contenido de un campo, ni una
  búsqueda, ni un nombre de jugador. La etiqueta llega recortada a 120
  caracteres y quien la elige es el frontend, no un volcado del DOM.

El identificador de sesión lo pone el navegador y no identifica a nadie por sí
solo; el usuario sale de la sesión de la propia aplicación, que ya existía.
"""

import csv
import io
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.domain.engines import uso_de_la_app as uso
from app.infrastructure.db import models as m
from app.infrastructure.db.session import get_session

_log = logging.getLogger(__name__)

router = APIRouter()

#: Cuántos días se conserva el detalle. Pasado ese plazo la fila se borra: es
#: dato de comportamiento y no hace falta guardarlo para siempre.
DIAS_QUE_SE_GUARDA = 90

#: Tope por envío. El navegador manda en tandas; sin tope, una pestaña con un
#: fallo podría mandar un millón de filas de una vez.
MAXIMO_POR_TANDA = 50


class EventoEntrante(BaseModel):
    # Los nombres van en camelCase porque son EXACTAMENTE los que manda el
    # navegador; renombrarlos a snake_case rompe el contrato con el recolector
    # sin ganar nada. De ahi los `noqa: N815`.
    sessionId: str = Field(max_length=36)  # noqa: N815
    kind: str = Field(pattern="^(page|click)$")
    module: str = Field(max_length=64)
    label: str | None = Field(default=None, max_length=120)
    at: datetime
    visibleMs: int = Field(  # noqa: N815
        default=0, ge=0, le=24 * 60 * 60 * 1000
    )


class Tanda(BaseModel):
    events: list[EventoEntrante] = Field(max_length=MAXIMO_POR_TANDA)


@router.post("/usage/events", status_code=204)
async def recoger(
    tanda: Tanda,
    session: AsyncSession = Depends(get_session),
    user: m.User = Depends(get_current_user),
) -> None:
    """Recoge una tanda de eventos del navegador.

    Devuelve 204 y nada más: el navegador manda esto en segundo plano --a veces
    con `sendBeacon`, que no espera respuesta-- así que cualquier cuerpo sería
    trabajo tirado.
    """
    ahora = datetime.now(UTC).replace(tzinfo=None)
    for e in tanda.events:
        cuando = e.at.replace(tzinfo=None) if e.at.tzinfo else e.at
        # El reloj del navegador no es de fiar --puede ir adelantado, o saltar
        # con un cambio de hora-- y una fecha futura ensuciaria todo lo que se
        # ordene o agrupe por tiempo.
        if cuando > ahora:
            cuando = ahora
        session.add(
            m.UiEvent(
                user_id=user.id,
                session_id=e.sessionId,
                kind=e.kind,
                module=e.module,
                label=e.label,
                at=cuando,
                visible_ms=e.visibleMs,
            )
        )
    # UN APUNTE DE USO NO TUMBA UNA PETICIÓN (2026-11-02, visto en vivo). Esto
    # devolvía 500 cuando la base estaba ocupada escribiendo --«database is
    # locked» durante una sincronización-- y el 500 salía por un contador de
    # «estuve 33 s en Liga». Lo que se mide es el uso de la aplicación, no la
    # aplicación: si el apunte se pierde, el peor caso es una visita que no
    # sale en el ranking, y eso no se le cuenta a nadie como un fallo. Se
    # contesta 204 igual, que es lo que el navegador espera y muchas veces ni
    # escucha (`sendBeacon`).
    try:
        await session.commit()
    except Exception as exc:  # noqa: BLE001
        _log.warning("no se pudo guardar la tanda de %s eventos: %r", len(tanda.events), exc)
        await session.rollback()
    await _podar_si_toca(session)


#: Cuándo podó este proceso por última vez. La poda existía desde el principio
#: pero nada la llamaba, y el detalle se guardaba para siempre (2026-11-28,
#: visto al buscar código muerto; el usuario eligió conectarla). Se engancha a
#: la recogida porque es lo único que corre seguro todos los días, y a lo sumo
#: una vez al día por proceso: borrar es caro y no corre prisa.
_ultima_poda: datetime | None = None


async def _podar_si_toca(session: AsyncSession) -> None:
    global _ultima_poda
    ahora = datetime.now(UTC).replace(tzinfo=None)
    if _ultima_poda is not None and ahora - _ultima_poda < timedelta(days=1):
        return
    _ultima_poda = ahora
    # Igual que el apunte: si la poda falla (base ocupada), se intenta mañana y
    # la petición del navegador no se entera.
    try:
        borrados = await podar_eventos_viejos(session)
        if borrados:
            _log.info("podados %s eventos de uso de más de %s días", borrados, DIAS_QUE_SE_GUARDA)
    except Exception as exc:  # noqa: BLE001
        _log.warning("no se pudo podar el uso viejo: %r", exc)
        await session.rollback()


#: Los nombres de pantalla que el frontend puede mandar. Sirve para saber cuáles
#: NO ha abierto nadie -- lo que ningún ranking enseña. Se escribe aquí y no se
#: deriva de los eventos por el mismo motivo: si se derivara, una pantalla sin
#: visitas no existiría y es justo la que hay que ver.
MODULOS_CONOCIDOS: frozenset[str] = frozenset(
    {
        "Dashboard",
        "Club y cuerpo técnico",
        "Habilidades",
        "Jugadores",
        "Clasificación de jugadores",
        "Equipo",
        "Posiciones",
        "Alineación",
        "Entrenamiento",
        "Juveniles",
        "Transferencias",
        "Partidos",
        "Liga",
        "Copa",
        "Rivales",
        "Economía",
        "Estadio",
        "Sincronización",
        "Cambios",
        "Alertas",
        "Transparencia",
        "Wiki",
        "Uso",
        "Autor",
        "Libro de visitas",
        "Apoyar el proyecto",
        "Alta: bienvenida",
        "Alta: conectado",
        "Alta: importación",
    }
)


#: Nombres viejos de módulos que ya hay guardados en la base.
#:
#: 2026-09-13. Las páginas Autor, Libro de visitas y Apoyar no estaban en el mapa
#: del frontend y sus visitas se guardaron como «Otros (/ruta)». Y «Club y
#: staff» siguió llegando después de la migración 0075, de pestañas con el
#: frontend viejo en caché. Se traducen al leer: los eventos no se reescriben.
RENOMBRADOS: dict[str, str] = {
    "Otros (/autor)": "Autor",
    "Otros (/libro)": "Libro de visitas",
    "Otros (/apoyar)": "Apoyar el proyecto",
    "Otros (/liga)": "Liga",
    "Club y staff": "Club y cuerpo técnico",
}


async def _nombres_de_usuario(session: AsyncSession) -> dict[int, str]:
    """El nombre de Hattrick de cada usuario, por su id de fila.

    Una tabla de números no se lee. El nombre de acceso ya es publico dentro
    del juego, y esta pantalla solo la ve el dueño de la instalacion.
    """
    filas = await session.execute(select(m.User.id, m.User.login_name))
    return {fila.id: (fila.login_name or f"usuario {fila.id}") for fila in filas}


async def _paises_de_usuario(session: AsyncSession) -> dict[int, tuple[str, str]]:
    """De qué país es cada persona: código ISO de dos letras y nombre.

    2026-09-28, pedido del usuario para el mapa. No se pregunta ni se mira de
    dónde viene la conexión: sale de la liga del club, que Hattrick ya dice.

    Con varios clubes manda EL PRINCIPAL, el que marca Hattrick, por el mismo
    motivo que la moneda (ver `_resolver_moneda`): un manager colombiano con un
    club en una liga internacional es colombiano, y la fecha de fundación no
    sirve para desempatar porque los clubes nacen sin ella y sólo la reciben al
    sincronizarse uno a uno.
    """
    filas = await session.execute(
        select(
            m.Team.owner_user_id,
            m.WorldContext.country_code,
            m.WorldContext.country_name,
        )
        .join(m.WorldContext, m.WorldContext.ht_league_id == m.Team.ht_league_id)
        .where(m.Team.owner_user_id.is_not(None))
        # La misma regla que usa la moneda, y por eso vive en `models`: es la
        # misma pregunta («¿cuál de estos clubes es el suyo?») y escribirla dos
        # veces acabó con una copia arreglada y la otra no (PR #7).
        .order_by(*m.orden_del_club_principal())
    )
    de: dict[int, tuple[str, str]] = {}
    for fila in filas:
        if fila.owner_user_id in de or not fila.country_code:
            continue
        de[fila.owner_user_id] = (fila.country_code.lower(), fila.country_name or "")
    return de


async def _estreno_de_usuario(session: AsyncSession) -> dict[int, datetime]:
    """Cuándo apareció cada persona POR PRIMERA VEZ, sin corte por fecha.

    Va aparte de la consulta principal a propósito. Es lo que hace que la
    columna «primera vez» de la serie signifique lo mismo mirando siete días
    que mirando todo: calculada sobre los eventos ya filtrados, un plazo de
    treinta días estrenaría de golpe a los doce de siempre y el gráfico diría
    que la aplicación acaba de nacer cada vez que se acorta el plazo.

    Es un `min` agrupado sobre la tabla entera, no una lectura fila a fila.
    """
    filas = await session.execute(
        select(m.UiEvent.user_id, func.min(m.UiEvent.at)).group_by(m.UiEvent.user_id)
    )
    return {fila[0]: fila[1] for fila in filas if fila[0] and fila[1]}


#: Quitar al dueño de la instalación de sus propias estadísticas.
#:
#: Pedido el 2026-09-05. Mientras la aplicación tenga pocos usuarios, el que la
#: hizo es también el que más la usa: sus visitas ahogan las de todos los
#: demás y el resumen deja de contestar «qué usa la gente» para contestar «qué
#: uso yo». Con esto se puede mirar cualquiera de las dos cosas.
#:
#: Filtra por `user_id`, no por si es administrador: quita a QUIEN PREGUNTA. Si
#: mañana hay dos administradores, cada uno se quita a sí mismo y sigue viendo
#: al otro, que es lo que se quiere.
EXCLUIRME = Query(False, description="Dejar fuera los eventos de quien pregunta")

#: `dias=0` es «Siempre»: todo lo que haya guardado, sin corte por fecha.
#: Va como cero y no como un número enorme porque no es un plazo más largo
#: sino la ausencia de plazo, y restar 3.650 días daría una fecha de corte
#: que hay que comparar fila a fila para nada.
SIEMPRE = 0
PLAZO = Query(30, ge=SIEMPRE, le=3650, description="Días hacia atrás; 0 = todo")


def _corte(dias: int) -> list[Any]:
    """La condición de fecha, o ninguna si se pidió «Siempre»."""
    if dias <= SIEMPRE:
        return []
    return [m.UiEvent.at >= datetime.now(UTC).replace(tzinfo=None) - timedelta(days=dias)]


@router.get("/usage")
async def resumen(
    dias: int = PLAZO,
    excluirme: bool = EXCLUIRME,
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> dict[str, Any]:
    """El resumen de uso de los últimos `dias`, o de todo si es cero."""
    condiciones = _corte(dias)
    if excluirme:
        condiciones.append(m.UiEvent.user_id != admin.id)
    filas = (
        (await session.execute(select(m.UiEvent).where(*condiciones).order_by(m.UiEvent.at)))
        .scalars()
        .all()
    )
    nombres = await _nombres_de_usuario(session)
    paises = await _paises_de_usuario(session)
    estrenos = await _estreno_de_usuario(session)
    eventos = [
        uso.Evento(
            sesion=f.session_id,
            tipo=f.kind,
            modulo=RENOMBRADOS.get(f.module, f.module),
            etiqueta=f.label,
            cuando=f.at,
            visible_ms=f.visible_ms or 0,
            usuario=f.user_id,
            nombre=nombres.get(f.user_id, f"usuario {f.user_id}"),
        )
        for f in filas
    ]
    t = uso.totales(eventos)
    ss = uso.sesiones(eventos)
    gente = uso.por_usuario(eventos)
    activos = len(gente)
    return {
        "days": dias,
        "totals": {
            "sessions": t.sesiones,
            "pages": t.paginas,
            "clicks": t.clics,
            "minutes": t.minutos,
            "medianSessionSeconds": t.duracion_media_s,
            "clicksPerSession": t.clics_por_sesion,
        },
        "modules": [
            {
                "module": u.modulo,
                "visits": u.visitas,
                "clicks": u.clics,
                "minutes": u.minutos,
                "avgSecondsPerVisit": u.media_por_visita_s,
                "lastSeen": u.ultima_vez.isoformat() if u.ultima_vez else None,
            }
            for u in uso.modulos(eventos)
        ],
        "topControls": [
            {"label": etiqueta, "clicks": n} for etiqueta, n in uso.mas_pulsado(eventos)
        ],
        "byHour": uso.por_hora(eventos),
        # Cuánta gente distinta hubo en cada tramo. Los tres granos viajan
        # juntos porque LA GENTE NO SE SUMA: quien entra lunes y martes son dos
        # días y UNA persona en la semana, así que la pantalla no puede agrupar
        # por su cuenta sin inflar el número. Son tres pasadas sobre la misma
        # lista y unas pocas decenas de filas; traerlas de una evita que mover
        # el selector vaya otra vez al servidor.
        "overTime": {
            grano: [
                {
                    "from": t.desde,
                    "users": t.usuarios,
                    "newUsers": t.nuevos,
                    "sessions": t.sesiones,
                    "pages": t.paginas,
                    "clicks": t.clics,
                    "minutes": t.minutos,
                }
                for t in uso.en_el_tiempo(eventos, grano, estrenos)
            ]
            for grano in uso.GRANOS
        },
        "recentSessions": [
            {
                "id": s.sesion,
                "startedAt": s.empezo.isoformat(),
                "seconds": s.duracion_s,
                "pages": s.paginas,
                "clicks": s.clics,
                "modules": sorted(s.modulos),
            }
            for s in ss[:25]
        ],
        # ── Quién usa qué ────────────────────────────────────────────────────
        # Todo lo de arriba agrega a TODA la gente en un número. Con doce
        # registrados eso esconde lo que hay que saber: si una pantalla la usan
        # nueve personas o una sola muchas veces (2026-09-01).
        "byUser": [
            {
                "userId": u.usuario,
                "name": u.nombre,
                # 2026-10-23, pedido del usuario: la bandera al lado del
                # nombre. Sale del MISMO sitio que la del mapa --la liga del
                # club-- y no de la conexión; vacío es «no consta», que es lo
                # que le pasa a quien no ha sincronizado todavía.
                "countryCode": paises.get(u.usuario, ("", ""))[0],
                "countryName": paises.get(u.usuario, ("", ""))[1],
                "sessions": u.sesiones,
                "pages": u.paginas,
                "clicks": u.clics,
                "minutes": u.minutos,
                "activeDays": u.dias_activos,
                "clicksPerPage": u.clics_por_pagina,
                "favouriteModule": u.modulo_favorito,
                "firstSeen": u.primera_vez.isoformat() if u.primera_vez else None,
                "lastSeen": u.ultima_vez.isoformat() if u.ultima_vez else None,
                # El desglose va anidado y no en una ruta aparte: son doce
                # personas por veintitantas pantallas, unos cientos de líneas,
                # y así la fila se despliega sin ir otra vez al servidor.
                "modules": [
                    {
                        "module": d.modulo,
                        "visits": d.visitas,
                        "clicks": d.clics,
                        "minutes": d.minutos,
                        "avgSecondsPerVisit": d.media_por_visita_s,
                        "lastSeen": d.ultima_vez.isoformat() if d.ultima_vez else None,
                    }
                    for d in uso.modulos_de(eventos, u.usuario)
                ],
            }
            for u in gente
        ],
        # Volumen y cariño no son lo mismo: se publican los dos por separado
        # para que la pantalla no tenga que elegir por su cuenta.
        "adoption": [
            {
                "module": a.modulo,
                "users": a.usuarios,
                "reach": a.alcance(activos),
                "days": a.dias,
                "visits": a.visitas,
                "clicks": a.clics,
                "minutes": a.minutos,
                "visitsPerUser": a.visitas_por_usuario,
                "clicksPerVisit": a.clics_por_visita,
            }
            for a in uso.adopcion(eventos)
        ],
        "insideEach": [
            {"module": mod, "controls": [{"label": e, "clicks": n} for e, n in top]}
            for mod, top in uso.dentro_de(eventos).items()
        ],
        # De dónde es la gente, para el mapa. El código vacío es «no consta»:
        # quien no tenga club sincronizado sale ahí y no desaparece de la suma.
        "byCountry": [
            {
                "code": p.codigo,
                "name": p.nombre,
                "users": p.usuarios,
                "sessions": p.sesiones,
                "pages": p.paginas,
                "clicks": p.clics,
                "minutes": p.minutos,
            }
            for p in uso.por_pais(eventos, paises)
        ],
        "activeUsers": activos,
        # Tampoco cuenta como registrado quien se excluyó: «3 de 12» con uno
        # mismo dentro del 12 y fuera del 3 no cuadra.
        "registeredUsers": len(nombres) - (1 if excluirme and admin.id in nombres else 0),
        # Lo que NADIE abrió. Un ranking por uso deja el cero fuera del final,
        # donde no se ve, y una pantalla que nadie abre es una decisión
        # pendiente.
        "untouched": uso.nunca_tocado(eventos, sorted(MODULOS_CONOCIDOS)),
    }


async def podar_eventos_viejos(session: AsyncSession) -> int:
    """Borra el detalle que ya pasó del plazo.

    Sin esto la tabla crece sin fin: con cien usuarios activos son millones de
    filas al año, y el plan gratuito de la base ronda 1 GB.
    """
    corte = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=DIAS_QUE_SE_GUARDA)
    resultado = await session.execute(delete(m.UiEvent).where(m.UiEvent.at < corte))
    await session.commit()
    return resultado.rowcount or 0


@router.get("/usage/export.csv")
async def exportar(
    dias: int = Query(365, ge=1, le=3650),
    session: AsyncSession = Depends(get_session),
    _: m.User = Depends(require_admin),
) -> StreamingResponse:
    """El detalle en crudo, para guardarlo fuera.

    2026-08-26, y no es un adorno: la base del plan gratuito no tiene copias y
    en varios proveedores caduca. Todo lo demás de Hattrick Lens se reconstruye
    sincronizando otra vez; esto no, porque no existe en Hattrick. Si se pierde
    la base sin haber exportado, el historial de uso se perdió.

    Se arma en memoria a propósito: con la poda a noventa días son unas pocas
    decenas de miles de filas, y montar un volcado por trozos para eso sería
    complicar el código sin ganar nada.
    """
    desde = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=dias)
    filas = (
        (
            await session.execute(
                select(m.UiEvent).where(m.UiEvent.at >= desde).order_by(m.UiEvent.at)
            )
        )
        .scalars()
        .all()
    )

    buffer = io.StringIO()
    escritor = csv.writer(buffer, delimiter=";")
    # Punto y coma y BOM: con coma y sin BOM, Excel en español mete la fila
    # entera en una sola columna y destroza los acentos.
    escritor.writerow(["cuando", "sesion", "usuario", "tipo", "modulo", "etiqueta", "visible_ms"])
    for f in filas:
        escritor.writerow(
            [
                f.at.isoformat(sep=" ", timespec="seconds"),
                f.session_id,
                f.user_id,
                f.kind,
                f.module,
                f.label or "",
                f.visible_ms or 0,
            ]
        )

    contenido = "﻿" + buffer.getvalue()
    hoy = datetime.now(UTC).strftime("%Y%m%d")
    return StreamingResponse(
        iter([contenido.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="uso-htlens-{hoy}.csv"'},
    )


@router.get("/usage/log")
async def registro(
    dias: int = PLAZO,
    usuario: int | None = Query(None, description="id de fila del usuario"),
    modulo: str | None = Query(None),
    tipo: str | None = Query(None, pattern="^(page|click)$"),
    buscar: str | None = Query(None, max_length=120),
    desde_fila: int = Query(0, ge=0),
    cuantas: int = Query(200, ge=1, le=1000),
    excluirme: bool = EXCLUIRME,
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> dict[str, Any]:
    """El registro crudo, uno por uno y del más reciente al más viejo.

    Los resúmenes contestan «qué se usa». Esto contesta la otra mitad: qué hizo
    UNA persona, en qué orden. Un promedio no enseña que alguien entró a
    Alineación, tocó cuatro cosas y se fue a Jugadores; la secuencia sí.

    Se pagina en el servidor porque noventa días de una instalación viva son
    decenas de miles de filas y el navegador no tiene por qué recibirlas todas
    para enseñar doscientas.
    """
    condiciones = _corte(dias)
    if excluirme:
        condiciones.append(m.UiEvent.user_id != admin.id)
    if usuario is not None:
        condiciones.append(m.UiEvent.user_id == usuario)
    if modulo:
        # Filtrar por el nombre de HOY tiene que alcanzar también a las filas
        # guardadas con el nombre de ayer: si no, elegir «Liga» en el
        # desplegable escondía justo las visitas anteriores al cambio.
        viejos = [v for v, nuevo in RENOMBRADOS.items() if nuevo == modulo]
        condiciones.append(m.UiEvent.module.in_([modulo, *viejos]))
    if tipo:
        condiciones.append(m.UiEvent.kind == tipo)
    if buscar:
        # Sobre la etiqueta del control, que es lo único con texto. Nunca sobre
        # lo que el usuario escribe, porque eso no se guarda.
        condiciones.append(m.UiEvent.label.ilike(f"%{buscar}%"))

    total = (
        await session.execute(select(func.count()).select_from(m.UiEvent).where(*condiciones))
    ).scalar_one()
    filas = (
        (
            await session.execute(
                select(m.UiEvent)
                .where(*condiciones)
                # El desempate por `id` no es adorno: varias filas comparten
                # el mismo instante --una vista y sus clics llegan juntos-- y
                # sin un segundo criterio el reparto entre páginas queda al
                # azar, así que una fila puede salir dos veces o ninguna.
                .order_by(m.UiEvent.at.desc(), m.UiEvent.id.desc())
                .offset(desde_fila)
                .limit(cuantas)
            )
        )
        .scalars()
        .all()
    )
    nombres = await _nombres_de_usuario(session)
    paises = await _paises_de_usuario(session)

    return {
        "total": total,
        "from": desde_fila,
        "rows": [
            {
                "id": f.id,
                "at": f.at.isoformat(),
                "userId": f.user_id,
                "name": nombres.get(f.user_id, f"usuario {f.user_id}"),
                "session": f.session_id,
                "kind": f.kind,
                # El mismo apaño que en el resumen: el histórico guarda el
                # nombre que la pantalla tenía aquel día, y se traduce al
                # leer. Sin esto el registro contradecía a los otros paneles.
                "module": RENOMBRADOS.get(f.module, f.module),
                "label": f.label,
                "visibleMs": f.visible_ms or 0,
            }
            for f in filas
        ],
        # Para llenar los desplegables del filtro sin una ruta más.
        # Sin quien pregunta si se excluyó: si no, podía elegirse a sí mismo en
        # el filtro y volver a ver lo que acababa de quitar.
        #
        # 2026-10-24: va también el PAÍS de cada uno, y no es para el
        # desplegable. Las filas del registro traen el id y el nombre, y un
        # nombre de Hattrick no dice de dónde es nadie; con esta lista la
        # pantalla puede poner la bandera en cada fila --como ya hace la tabla
        # de personas-- y situar los destellos del mapa en vivo, sin pedir los
        # países en una consulta aparte. Mismo origen que siempre: la liga del
        # club, nunca la conexión.
        "users": [
            {
                "userId": i,
                "name": n,
                "countryCode": paises.get(i, ("", ""))[0],
                "countryName": paises.get(i, ("", ""))[1],
            }
            for i, n in sorted(nombres.items(), key=lambda x: x[1])
            if not (excluirme and i == admin.id)
        ],
        "modules": sorted(MODULOS_CONOCIDOS),
    }


# ── Reportar un fallo ────────────────────────────────────────────────────────
#
# 2026-10-25, cerrando un reporte de usuario que terminaba asi: «By the way, I
# didn't see any "report bug" or such button on the site itself». No lo habia.
#
# Vive en este modulo y no en uno propio porque es la misma materia --lo que la
# gente hace con la aplicacion, medido en el propio servidor-- y comparte el
# `require_admin` para leerlos.

#: Tope del texto. Largo a proposito: un reporte util trae pasos para
#: reproducir, y recortarlo a dos lineas obliga a pedirlo otra vez.
MAXIMO_DEL_REPORTE = 4000

#: Cuantos se devuelven de una. No se pagina: son reportes de una aplicacion
#: con doce usuarios, no un gestor de incidencias.
REPORTES_POR_PAGINA = 100


class ReporteEntrante(BaseModel):
    """Lo que manda el formulario. Nada mas que esto."""

    text: str = Field(min_length=1, max_length=MAXIMO_DEL_REPORTE)
    #: La pantalla desde la que se escribe, que la rellena el navegador. Es el
    #: dato que mas veces falta en un reporte y el unico que no hay que pedir.
    module: str = Field(default="", max_length=64)


@router.post("/feedback", status_code=204)
async def reportar(
    reporte: ReporteEntrante,
    request: Request,
    session: AsyncSession = Depends(get_session),
    user: m.User = Depends(get_current_user),
) -> None:
    """Guarda un fallo contado por quien lo sufre.

    LO PUEDE MANDAR CUALQUIERA que haya entrado, no solo el administrador: es
    justo lo contrario del resto de este modulo. Un reporte que solo puede
    escribir el dueño no es un canal de reportes.

    El navegador se toma de la cabecera y recortado. No se guarda la IP ni
    nada de la sesion: solo lo que la persona escribio.
    """
    texto = reporte.text.strip()
    if not texto:
        raise HTTPException(status_code=422, detail="El reporte viene vacío")
    session.add(
        m.BugReport(
            user_id=user.id,
            at=datetime.now(UTC).replace(tzinfo=None),
            module=reporte.module.strip()[:64],
            text=texto[:MAXIMO_DEL_REPORTE],
            user_agent=(request.headers.get("user-agent") or "")[:300],
        )
    )
    await session.commit()


@router.get("/feedback")
async def reportes(
    pendientes: bool = Query(False, description="Solo los que falta atender"),
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> dict[str, Any]:
    """Los fallos reportados, del mas nuevo al mas viejo.

    Del mas nuevo porque un reporte recien llegado es el que todavia se puede
    reproducir; los viejos ya se arreglaron o ya no pasan.
    """
    nombres = await _nombres_de_usuario(session)
    condiciones: list[Any] = []
    if pendientes:
        condiciones.append(m.BugReport.atendido.is_(False))
    filas = (
        (
            await session.execute(
                select(m.BugReport)
                .where(*condiciones)
                .order_by(m.BugReport.at.desc(), m.BugReport.id.desc())
                .limit(REPORTES_POR_PAGINA)
            )
        )
        .scalars()
        .all()
    )
    sin_atender = (
        await session.execute(
            select(func.count()).select_from(m.BugReport).where(m.BugReport.atendido.is_(False))
        )
    ).scalar_one()
    return {
        "pending": sin_atender,
        "rows": [
            {
                "id": f.id,
                "at": f.at.isoformat(),
                "userId": f.user_id,
                "name": nombres.get(f.user_id, f"usuario {f.user_id}"),
                "module": f.module,
                "text": f.text,
                "userAgent": f.user_agent,
                "atendido": f.atendido,
            }
            for f in filas
        ],
    }


@router.post("/feedback/{reporte_id}/atendido", status_code=204)
async def atender(
    reporte_id: int,
    atendido: bool = Query(True),
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> None:
    """Marca un reporte como atendido, o lo desmarca.

    No se borra nunca: un reporte atendido sigue diciendo que eso paso, y es lo
    unico que queda para saber si vuelve a pasar.
    """
    fila = await session.get(m.BugReport, reporte_id)
    if fila is None:
        raise HTTPException(status_code=404, detail="Ese reporte no existe")
    fila.atendido = atendido
    await session.commit()


# ── Avisar a quien usa la herramienta ────────────────────────────────────────
#
# 2026-11-03, pedido por el usuario: «un módulo para comunicarle cosas a los
# usuarios de la herramienta: que yo escriba un mensaje que quiera que les
# llegue en forma de alerta y ellos lo vean».
#
# Es el reverso exacto del bloque de arriba, y por eso vive pegado a él: allí
# escribe cualquiera y lee el autor; aquí escribe el autor y lee cualquiera.
#
# NO HAY ENDPOINT DE LECTURA PARA EL USUARIO. El aviso sale por las alertas que
# ya se miran --`/teams/{id}/insights`, regla `avisos_del_autor`-- de modo que
# llega ordenado por urgencia y archivable en el buzón sin escribir ni una
# línea de pantalla nueva. Lo de aquí es sólo el lado de quien escribe.

#: Tope del cuerpo. Un aviso no es un artículo: si no cabe aquí, lo que hay que
#: mandar es un enlace.
MAXIMO_DEL_AVISO = 2000

#: Cuántos se devuelven al listarlos. Sin paginar, igual que los reportes.
AVISOS_POR_PAGINA = 100

#: Las cuatro de siempre. Se valida aquí y no sólo al emitir para que un error
#: de dedo se vea al escribir, cuando todavía se puede corregir, y no en el
#: Panel de doce personas.
SEVERIDADES = ("info", "opportunity", "warning", "danger")


class AvisoEntrante(BaseModel):
    """Lo que manda el formulario del autor."""

    title: str = Field(min_length=1, max_length=160)
    detail: str = Field(min_length=1, max_length=MAXIMO_DEL_AVISO)
    #: Lo que se espera de quien lo lee. Puede ser nada: hay avisos que sólo
    #: informan.
    action: str = Field(default="", max_length=MAXIMO_DEL_AVISO)
    severity: str = Field(default="info")
    #: Hasta cuándo se emite. Nulo = hasta que se retire a mano.
    until: datetime | None = None


@router.post("/avisos", status_code=201)
async def publicar_aviso(
    aviso: AvisoEntrante,
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> dict[str, Any]:
    """Publica un aviso para todos los que usan la herramienta.

    Se ve en el Panel de cada uno en la siguiente carga de las alertas: no hace
    falta que nadie sincronice, porque esta regla va con las que miran el reloj
    y no con las que se guardan por sincronización.

    EL TEXTO VA TAL CUAL, sin pasar por el diccionario, y eso se avisa en la
    pantalla donde se escribe. El diccionario traduce el texto del producto,
    que se escribe una vez y se revisa; un mensaje suelto no puede traducirse
    antes de existir.
    """
    if aviso.severity not in SEVERIDADES:
        raise HTTPException(
            status_code=422,
            detail=f"Severidad desconocida: {aviso.severity}. Son {', '.join(SEVERIDADES)}",
        )
    hasta = aviso.until
    if hasta is not None:
        hasta = (hasta.astimezone(UTC) if hasta.tzinfo else hasta).replace(tzinfo=None)
    fila = m.AuthorNotice(
        author_user_id=admin.id,
        at=datetime.now(UTC).replace(tzinfo=None),
        title=aviso.title.strip(),
        detail=aviso.detail.strip(),
        action=aviso.action.strip(),
        severity=aviso.severity,
        until=hasta,
    )
    session.add(fila)
    await session.commit()
    return {"id": fila.id}


@router.get("/avisos")
async def avisos(
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> dict[str, Any]:
    """Todos los avisos, vivos y retirados, para poder gestionarlos.

    Los retirados siguen en la lista a propósito: es el único sitio donde
    queda qué se dijo y cuándo, y sin eso no se puede saber si un aviso ya se
    mandó.
    """
    ahora = datetime.now(UTC).replace(tzinfo=None)
    filas = (
        (
            await session.execute(
                select(m.AuthorNotice).order_by(m.AuthorNotice.at.desc()).limit(AVISOS_POR_PAGINA)
            )
        )
        .scalars()
        .all()
    )
    nombres = await _nombres_de_usuario(session)
    return {
        "avisos": [
            {
                "id": f.id,
                "at": f.at.isoformat(),
                "author": nombres.get(f.author_user_id, f"usuario {f.author_user_id}"),
                "title": f.title,
                "detail": f.detail,
                "action": f.action,
                "severity": f.severity,
                "until": f.until.isoformat() if f.until else None,
                "retiredAt": f.retired_at.isoformat() if f.retired_at else None,
                # Lo mismo que decide `_avisos_vivos` al emitir, resuelto aquí
                # para que la pantalla no tenga que repetir la regla.
                "vivo": f.retired_at is None and (f.until is None or f.until > ahora),
            }
            for f in filas
        ],
    }


@router.post("/avisos/{aviso_id}/retirar", status_code=204)
async def retirar_aviso(
    aviso_id: int,
    retirado: bool = Query(True),
    session: AsyncSession = Depends(get_session),
    admin: m.User = Depends(require_admin),
) -> None:
    """Deja de emitir un aviso, o lo vuelve a emitir.

    NO SE BORRA NUNCA. Quien ya lo archivó tiene una fila en su buzón que
    apunta a la clave de este aviso; si la fila de aquí desapareciera, ese
    archivado quedaría huérfano para siempre. Retirar deja de emitirlo y
    conserva el rastro.
    """
    fila = await session.get(m.AuthorNotice, aviso_id)
    if fila is None:
        raise HTTPException(status_code=404, detail="Ese aviso no existe")
    fila.retired_at = datetime.now(UTC).replace(tzinfo=None) if retirado else None
    await session.commit()
