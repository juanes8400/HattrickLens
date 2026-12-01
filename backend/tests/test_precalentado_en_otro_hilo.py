"""El precalentado, en un hilo aparte (2026-11-30, registros de Render).

Con 0,15 de CPU, precalentar en el mismo bucle dejaba al servidor sin contestar
la comprobación de salud 20-30 s tras cada sync, y Render lo reiniciaba. Lo que
se vigila:
  · corre en OTRO hilo y se lleva el idioma de la petición;
  · lo que guarda un motor declarado `misma_base` lo lee el principal;
  · un cálculo en curso de otro bucle no se espera: se calcula aparte.
"""

import asyncio
import threading

from app.api import cache_por_sync as cache
from app.api.v1.endpoints import precalentar as pre
from app.domain.value_objects.formatting import idioma_de_la_peticion
from tests.test_cache_por_sync import _sync
from tests.test_sync_flow import _setup


def test_corre_en_otro_hilo_con_el_idioma_de_la_peticion(monkeypatch) -> None:
    visto: dict[str, object] = {}

    async def falso(team_id: int) -> None:
        visto["hilo"] = threading.current_thread().name
        visto["idioma"] = idioma_de_la_peticion.get()
        visto["equipo"] = team_id

    monkeypatch.setattr(pre, "_en_su_bucle", falso)
    marca = idioma_de_la_peticion.set("en")
    try:
        pre.lanzar_precalentado(7)
    finally:
        idioma_de_la_peticion.reset(marca)
    pre._hilo.submit(lambda: None).result(timeout=10)  # espera a la cola

    assert visto["equipo"] == 7
    assert visto["idioma"] == "en"
    assert str(visto["hilo"]).startswith("precalentar")
    assert visto["hilo"] != threading.current_thread().name


def test_lo_guardado_por_el_motor_del_hilo_lo_lee_el_principal() -> None:
    async def run() -> None:
        uow, _unused, team_id = await _setup()
        await _sync(uow, team_id, "completed")
        calculos = 0

        async def calcular() -> int:
            nonlocal calculos
            calculos += 1
            return calculos

        async with uow as u:
            principal = u.session.bind

            class OtraSesion:
                """Otra base para la caché, que lee de la de verdad."""

                bind = object()

                def __getattr__(self, nombre: str):
                    return getattr(u.session, nombre)

            otra = OtraSesion()
            cache.misma_base(otra.bind, principal)
            try:
                assert await cache.por_sync(otra, team_id, "x", (), calcular) == 1
                assert await cache.por_sync(u.session, team_id, "x", (), calcular) == 1
            finally:
                cache.olvidar_base(otra.bind)
        assert calculos == 1

    asyncio.run(run())


def test_no_se_espera_un_calculo_de_otro_bucle() -> None:
    async def run() -> None:
        uow, _unused, team_id = await _setup()
        await _sync(uow, team_id, "completed")
        async with uow as u:
            # Un cálculo «en curso» que vive en otro bucle, como el del hilo.
            otro_bucle = asyncio.new_event_loop()
            try:
                ajeno = otro_bucle.create_future()
                base = id(u.session.bind)
                sync = await cache.ultimo_sync_terminado(u.session, team_id)
                clave = (base, "y", team_id, sync, (), idioma_de_la_peticion.get())
                cache._en_curso[clave] = ajeno

                async def calcular() -> str:
                    return "aparte"

                valor = await asyncio.wait_for(
                    cache.por_sync(u.session, team_id, "y", (), calcular), timeout=5
                )
            finally:
                otro_bucle.close()
        assert valor == "aparte"

    asyncio.run(run())
