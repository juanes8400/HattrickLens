"""Caché en memoria que dura hasta el próximo sync (2026-09-14).

Casi todo lo que enseña la app sale de datos que sólo cambian al sincronizar,
y aun así cada visita lo recalculaba: el Dashboard tardaba cinco segundos la
primera vez y otros cinco la segunda. Aquí se guarda cada resultado con el
último sync TERMINADO del equipo en la clave, así que un sync nuevo lo invalida
solo y nunca se enseña nada viejo.

Tres detalles que importan:

  · Cuenta sólo syncs terminados (`completed` o `partial`). Un sync a medias
    ya tiene fila, y guardar un cálculo hecho con datos a medio escribir bajo
    esa clave dejaría la pantalla con datos incompletos hasta el siguiente.
  · Si llegan dos peticiones iguales a la vez --el Dashboard y las alertas
    piden la misma Liga--, se calcula UNA vez y la segunda espera.
  · La base de datos va en la clave. En producción hay una sola; en las
    pruebas cada una crea la suya con los mismos ids, y sin esto se pisarían.
  · Y el idioma de la petición (2026-09-19). Lo guardado lleva texto ya
    escrito, con sus números: «453.910» en español y «453,910» en inglés. Sin
    el idioma en la clave, el primero que pidiera una pantalla le dejaba sus
    números al otro.
  · Y DOS HILOS (2026-11-30). El precalentado corre en un hilo aparte, con su
    propio bucle y su propio motor de base (`precalentar.py`), para no dejar
    sin respuesta al servidor de 0,15 CPU. Ese motor se declara la MISMA base
    que el principal (`misma_base`) para que lo que guarde lo lean las
    pantallas; esperar el cálculo de otro sólo se hace dentro del mismo bucle;
    y los recorridos del diccionario van sobre una copia.
"""

import asyncio
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.value_objects.formatting import idioma_de_la_peticion
from app.infrastructure.db import models as m

#: Tope de vida aunque no llegue un sync nuevo: lo que dependa de la fecha de
#: hoy (una proyección, un plazo) no debe quedarse congelado para siempre.
TTL_MAXIMO = 6 * 3600

#: Tope para lo que además mira el reloj: «tus datos tienen más de un día» o el
#: clima de hoy y mañana. Quince minutos de retraso no cambian la decisión, y
#: guardarlo ahorra ocho segundos en cada visita (2026-09-14, medido en producción).
TTL_CON_RELOJ = 15 * 60

_memoria: dict[tuple[Any, ...], tuple[float, Any]] = {}
_en_curso: dict[tuple[Any, ...], asyncio.Future[Any]] = {}
#: Motores que son la misma base que otro: id del de un hilo → id del principal.
_alias: dict[int, int] = {}


def misma_base(otro: Any, principal: Any) -> None:
    """Lo que se guarde por `otro` cuenta como guardado por `principal`."""
    _alias[id(otro)] = id(principal)


def olvidar_base(otro: Any) -> None:
    """Quita el alias: un id de un objeto liberado puede reutilizarse."""
    _alias.pop(id(otro), None)


async def ultimo_sync_terminado(session: AsyncSession, team_id: int) -> int | None:
    return await session.scalar(
        select(func.max(m.Sync.id)).where(
            m.Sync.team_id == team_id,
            m.Sync.status.in_(("completed", "partial")),
        )
    )


async def por_sync(
    session: AsyncSession,
    team_id: int,
    nombre: str,
    parametros: tuple[Any, ...],
    calcular: Callable[[], Awaitable[Any]],
    ttl: float = TTL_MAXIMO,
) -> Any:
    """Lo guardado para (equipo, último sync, `nombre`, `parametros`), o se calcula.

    Lo devuelto se comparte entre peticiones: quien lo reciba no debe
    modificarlo."""
    # Sin sesión --una prueba que llama al endpoint a pelo, con la plantilla
    # simulada-- no hay sync que mirar ni base con la que separar: se calcula.
    if session is None:
        return await calcular()
    base = id(getattr(session, "bind", None))
    base = _alias.get(base, base)
    clave = (
        base,
        nombre,
        team_id,
        await ultimo_sync_terminado(session, team_id),
        parametros,
        idioma_de_la_peticion.get(),
    )
    guardado = _memoria.get(clave)
    if guardado is not None and time.monotonic() - guardado[0] < ttl:
        return guardado[1]

    pendiente = _en_curso.get(clave)
    # Sólo se espera el cálculo de otro si vive en ESTE bucle: un futuro del
    # hilo del precalentado no se puede esperar desde el principal. Entonces
    # se calcula aparte, que es lo que pasaba antes de compartir.
    if pendiente is not None and pendiente.get_loop() is asyncio.get_running_loop():
        return await asyncio.shield(pendiente)

    futuro: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
    _en_curso[clave] = futuro
    try:
        valor = await calcular()
    except Exception as exc:
        futuro.set_exception(exc)
        futuro.exception()  # recogida: si nadie esperaba, no avisa de «nunca leída»
        raise
    except BaseException:
        futuro.cancel()
        raise
    finally:
        # Sólo el suyo: el otro hilo puede haber dejado el de su cálculo.
        if _en_curso.get(clave) is futuro:
            _en_curso.pop(clave, None)
    futuro.set_result(valor)

    ahora = time.monotonic()
    # Sin crecer para siempre: fuera lo caducado y lo de syncs anteriores de
    # este mismo cálculo.
    for k in [
        k
        for k, (t, _) in list(_memoria.items())
        if ahora - t >= TTL_MAXIMO or (k[:3] == clave[:3] and k[3] != clave[3])
    ]:
        _memoria.pop(k, None)
    _memoria[clave] = (ahora, valor)
    return valor


def olvidar(team_id: int, nombre: str) -> None:
    """Borra lo guardado de `nombre` para el equipo, en todos los idiomas.

    Para lo que el usuario puede cambiar SIN sincronizar --sus grupos y
    clasificaciones propias (2026-11-21)--: sin esto la pantalla seguiría
    enseñando lo de antes de su cambio hasta el próximo sync."""
    for k in [k for k in list(_memoria) if k[1] == nombre and k[2] == team_id]:
        _memoria.pop(k, None)


#: LO QUE EL USUARIO PUEDE CAMBIAR SIN SINCRONIZAR (2026-11-21): precios y
#: fechas a mano, etapas, intentos de venta, grupos y clasificaciones. Se
#: guarda igual --es lo que más se mira-- y cualquier edición del equipo que
#: salga bien lo olvida (`olvidar_al_editar`, montado en el router de la API).
#: Lo demás no se toca al editar: archivar una alerta no tiene por qué obligar
#: a recalcular el Dashboard.
EDITABLES = frozenset(
    {
        "clases-de-jugador",
        "cambios-de-la-sincronizacion",
        "plantilla",
        "balance",
        "ficha",
        "venta-vs-costo",
        "desarrollo",
    }
)

_EDITAN = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_RUTA_DE_EQUIPO = re.compile(r"^/api/v1/teams/(\d+)(?:/|$)")


def olvidar_lo_editable(team_id: int) -> None:
    for k in [k for k in list(_memoria) if k[1] in EDITABLES and k[2] == team_id]:
        _memoria.pop(k, None)


async def olvidar_al_editar(request: Request) -> AsyncIterator[None]:
    """Dependencia de TODA la API: tras una edición del equipo, olvida lo
    editable. Dos veces, antes y después: si a mitad de la edición alguien lee
    y guarda lo de antes, el segundo olvido lo borra. Si la edición falla con
    una excepción, no se llega al segundo, y lo guardado sigue valiendo."""
    coincide = _RUTA_DE_EQUIPO.match(request.url.path)
    editando = request.method in _EDITAN and coincide is not None
    if editando and coincide is not None:
        olvidar_lo_editable(int(coincide.group(1)))
    yield
    if editando and coincide is not None:
        olvidar_lo_editable(int(coincide.group(1)))


def limpiar() -> None:
    """Para las pruebas."""
    _memoria.clear()
    _en_curso.clear()
    _alias.clear()
