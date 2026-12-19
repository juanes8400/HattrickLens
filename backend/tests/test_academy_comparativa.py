"""Qué se movió en la academia, y contra qué se compara.

2026-09-04, pedido del usuario: que el puntaje de «qué entrenar» no sea una
cifra quieta, sino que diga cuánto se movió y por qué. La ventana la elige él
con un selector --último cambio, 1, 2 u 8 semanas-- y manda sobre TODO lo que
se compara: dos ventanas dentro de la misma pantalla es lo que hace imposible
explicar de dónde sale un número.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.application.queries.academy import AcademyQueryService
from app.infrastructure.db import models as m


def run(coro):
    return asyncio.run(coro)


async def _academia(sesion, team_id: int, fotos):
    """Crea un canterano por entrada y sus fotos en el tiempo.

    `fotos` es {nombre: [(cuándo, winger, winger_max), ...]}, que es lo justo
    para mover un puntaje: la habilidad y su techo.
    """
    for i, (nombre, tomas) in enumerate(fotos.items(), start=1):
        jugador = m.YouthPlayer(
            ht_youth_player_id=1000 + i,
            team_id=team_id,
            first_name=nombre,
            last_name="Prueba",
        )
        sesion.add(jugador)
        await sesion.flush()
        for j, (cuando, nivel, techo) in enumerate(tomas):
            sesion.add(
                m.YouthSnapshot(
                    sync_id=1,
                    youth_player_id=jugador.id,
                    captured_at=cuando,
                    age_years=16,
                    age_days=10,
                    winger=nivel,
                    winger_max=techo,
                    content_hash=bytes([i, j]) * 16,
                )
            )
    await sesion.commit()


async def _montar(fotos):
    engine = create_async_engine(
        "sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(m.Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    sesion = factory()
    equipo = m.Team(ht_team_id=1, name="Test FC", currency_rate=1.0)
    sesion.add(equipo)
    await sesion.commit()
    await _academia(sesion, equipo.id, fotos)
    return AcademyQueryService(sesion), equipo.id


#: El «ahora» de este fichero. Las fotos se siembran a partir de él Y se le
#: pasa a `comparativa`, porque la ventana de semanas se cuenta desde ahí: si
#: el servicio mirara el reloj de verdad, un mismo caso caería dentro o fuera
#: de la ventana según el día en que se corriera la suite.
HOY = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)


def test_el_techo_recien_revelado_se_marca() -> None:
    """No mueve el nivel pero sí el puntaje.

    Sin marcarlo, la cifra de «qué entrenar» subía y no había en la pantalla
    ni una flecha que lo explicara. Va en negrilla en la tabla.
    """

    async def go():
        svc, team_id = await _montar(
            {"Ireneo": [(HOY - timedelta(days=10), 4, None), (HOY, 4, 7)]}
        )
        return await svc.comparativa(team_id, "cambio", now=HOY)

    d = run(go())
    assert d is not None
    habilidad = d["players"][0]["skills"]["winger"]
    assert habilidad["maxNewlyKnown"] is True
    assert habilidad["before"] is None  # el nivel no se movió
    assert d["summary"]["ceilingsRevealed"] == 1
    assert d["summary"]["skillsUp"] == 0


def test_una_subida_de_nivel_recuerda_de_donde_venia() -> None:
    """El «4 ▲ 5 / 7» que pidió el usuario necesita el 4."""

    async def go():
        svc, team_id = await _montar({"Ireneo": [(HOY - timedelta(days=10), 4, 7), (HOY, 5, 7)]})
        return await svc.comparativa(team_id, "cambio", now=HOY)

    d = run(go())
    assert d is not None
    habilidad = d["players"][0]["skills"]["winger"]
    assert habilidad["before"] == 4
    assert habilidad["current"] == 5
    assert d["summary"]["skillsUp"] == 1


def test_la_ventana_decide_cuanto_se_ve() -> None:
    """«Hace N semanas» es el ESTADO de entonces, no los cambios de entonces.

    La subida ocurrió hace diez días. A una semana el nivel ya era 5, así que
    no hay nada que enseñar; a dos semanas todavía era 4 y la subida aparece.
    Esa es la razón de que el selector exista.
    """

    async def go():
        svc, team_id = await _montar(
            {
                "Ireneo": [
                    (HOY - timedelta(days=20), 4, 7),
                    (HOY - timedelta(days=10), 5, 7),
                    (HOY, 5, 7),
                ]
            }
        )
        return (
            await svc.comparativa(team_id, "1", now=HOY),
            await svc.comparativa(team_id, "2", now=HOY),
        )

    una, dos = run(go())
    assert una is not None and dos is not None
    assert una["players"][0]["skills"]["winger"]["before"] is None
    assert dos["players"][0]["skills"]["winger"]["before"] == 4


def test_sin_historico_tan_atras_no_se_inventan_llegadas() -> None:
    """Fallo real encontrado al probarlo (2026-09-04).

    Con la ventana en 8 semanas y tres semanas de datos, ningún canterano
    tenía foto vieja y los dieciocho salían marcados como recién llegados.
    Sin base con la que comparar, no se compara nada.
    """

    async def go():
        svc, team_id = await _montar({"Ireneo": [(HOY, 4, 7)], "Aitor": [(HOY, 3, None)]})
        return await svc.comparativa(team_id, "8", now=HOY)

    d = run(go())
    assert d is not None
    assert d["hasBaseline"] is False
    assert d["summary"]["arrivals"] == 0
    assert all(j["isNew"] is False for j in d["players"])
    assert all(x["delta"] is None for x in d["scores"])


def test_un_fichaje_tambien_produce_su_mas_uno() -> None:
    """El delta es BRUTO, y la fila suma altas menos bajas.

    2026-09-04. Se probó calcularlo sólo sobre los canteranos que estaban en
    las dos fotos, para que todo +1 tuviera su -1; el usuario lo revocó: si
    ficha a alguien quiere ver el +1 igual. La pantalla lo aclara con una
    nota, porque entonces la fila NO suma cero.

    Aquí conviven los dos orígenes de un +1: a Ireneo le revelan un techo bajo
    --sale de «desconocido» y entra en «insuficiente»-- y además llega uno de
    fuera que ya viene con el techo bajo.
    """

    async def go():
        svc, team_id = await _montar(
            {
                "Ireneo": [(HOY - timedelta(days=10), None, None), (HOY, 2, 4)],
                "Recien": [(HOY, 2, 4)],
            }
        )
        return await svc.comparativa(team_id, "cambio", now=HOY)

    d = run(go())
    assert d is not None
    fila = next(x for x in d["scores"] if x["skill"] == "winger")
    # El movimiento de Ireneo y el fichaje, los dos dentro.
    assert fila["countDeltas"]["insuficiente"] == 2
    assert fila["countDeltas"]["desconocido_pronto"] == -1
    # Y la fila suma exactamente lo que dice la nota: una alta, ninguna baja.
    assert sum(fila["countDeltas"].values()) == 1
    assert d["summary"]["rowDelta"] == 1
    assert d["summary"]["arrivals"] == 1
    assert d["summary"]["departures"] == 0


def test_la_fila_suma_la_plantilla_entera() -> None:
    """7 habilidades x N canteranos: la tabla tiene que cuadrar.

    Es la propiedad que compraron los dos cubos de peso cero. Antes, un techo
    revelado por debajo de aceptable no caía en ninguna casilla y la cuenta no
    daba.
    """

    async def go():
        svc, team_id = await _montar(
            {
                "Alto": [(HOY, 4, 8)],
                "Justo": [(HOY, 3, 6)],
                "Bajo": [(HOY, 2, 4)],
                "Tapado": [(HOY, 5, 5)],
                "Sin ojear": [(HOY, None, None)],
            }
        )
        return await svc.comparativa(team_id, "cambio", now=HOY)

    d = run(go())
    assert d is not None
    for fila in d["scores"]:
        assert sum(fila["counts"].values()) == 5, fila["skill"]


def test_un_nivel_revelado_y_un_maximo_alcanzado_son_noticia() -> None:
    """2026-12-19, Gonzalo Satizábal: no salía en «Último entrenamiento».

    Se sabía de él cuando el número crecía, y nada más. Comparando las dos
    fotos hay otras dos noticias: un nivel que no se conocía, y llegar al
    máximo, que puede pasar sin que el número se mueva.
    """

    async def go():
        svc, team_id = await _montar(
            {
                "Gonzalo": [(HOY - timedelta(days=10), 5, 5), (HOY, 5, 5)],
                "Otro": [(HOY - timedelta(days=10), None, 6), (HOY, 4, 6)],
            }
        )
        # En la foto nueva, y sólo en ella, Hattrick dice que de ahí no pasa.
        foto = await svc._s.scalar(
            select(m.YouthSnapshot)
            .where(m.YouthSnapshot.winger == 5)
            .order_by(m.YouthSnapshot.captured_at.desc())
            .limit(1)
        )
        foto.winger_max_reached = True
        await svc._s.commit()
        equipo = await svc._s.get(m.Team, team_id)
        equipo.youth_last_match_at = HOY - timedelta(days=2)
        await svc._s.commit()
        return await svc.comparativa(team_id, "entrenamiento", now=HOY)

    d = run(go())
    assert d is not None
    por_nombre = {j["name"].split()[0]: j["skills"]["winger"] for j in d["players"]}
    assert por_nombre["Gonzalo"]["maxJustReached"] is True
    assert por_nombre["Gonzalo"]["before"] is None
    assert por_nombre["Otro"]["currentNewlyKnown"] is True
    assert por_nombre["Otro"]["before"] is None, "conocerlo no es que haya subido"
    assert d["summary"]["maxReached"] == 1
    assert d["summary"]["levelsRevealed"] == 1
    assert d["summary"]["skillsUp"] == 0


def test_sin_foto_anterior_se_sabe_al_menos_cuando_entrenaron() -> None:
    async def go():
        svc, team_id = await _montar({"Gonzalo": [(HOY, 5, 5)]})
        equipo = await svc._s.get(m.Team, team_id)
        equipo.youth_last_match_at = HOY - timedelta(days=2)
        await svc._s.commit()
        return await svc.comparativa(team_id, "entrenamiento", now=HOY)

    d = run(go())
    assert d is not None
    assert d["since"] is None
    assert d["windowStart"] is not None
    assert d["summary"]["maxReached"] == 0
