"""Una sincronización sigue sola y se puede volver a ella (2027-01-01).

Reporte del usuario: «mientras la aplicación sincroniza yo debo estar en la
ventana; asegurarse de que sea posible que yo vaya a otra ventana y nada se
pierda».
"""

import asyncio
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.api import rate_limit
from app.api.v1.endpoints.teams import sincronizacion, sync_en_curso
from app.infrastructure.security.jwt import create_session_token
from tests.test_sync_endpoint_auth import FakeCHPPClient, seeded  # noqa: F401

RESULTADO = SimpleNamespace(
    sync_id=7,
    status="completed",
    snapshots_written=3,
    unchanged=1,
    errors=[],
    changes=[{"category": "jugadores", "summary": "Ana: TSI 1 -> 2"}],
)


class Lenta:
    """Un `SyncTeamHandler` que espera a que el test le deje acabar."""

    lanzadas = 0
    soltar = False
    falla: Exception | None = None

    def __init__(self, *_a: Any) -> None:
        pass

    async def execute(self, _cmd: Any, on_progress: Any) -> Any:
        type(self).lanzadas += 1
        await on_progress("plantilla")
        await on_progress("economía")
        while not type(self).soltar:
            await asyncio.sleep(0.01)
        if type(self).falla is not None:
            raise type(self).falla
        return RESULTADO


async def _nada(*_a: Any, **_k: Any) -> None:
    return None


@pytest.fixture
def club(seeded: Any) -> Iterator[tuple[TestClient, str]]:  # noqa: F811
    client, user_id, team_id, factory = seeded
    client.cookies.set("htlens_session", create_session_token(user_id))
    Lenta.lanzadas, Lenta.soltar, Lenta.falla = 0, False, None
    sync_en_curso.reiniciar()
    rate_limit.reiniciar()
    with (
        patch.object(sincronizacion, "CHPPClient", FakeCHPPClient),
        patch.object(sincronizacion, "SessionLocal", factory),
        patch.object(sincronizacion, "SyncTeamHandler", Lenta),
        patch.object(sincronizacion, "_revisar_comisiones", _nada),
        patch.object(sincronizacion, "_ligas_de_los_compradores", _nada),
        patch.object(sincronizacion, "lanzar_precalentado", lambda _t: None),
        # Con el cliente abierto el bucle sigue vivo entre peticiones, como en
        # el servidor; sin esto cada petición tendría el suyo y la tarea moriría.
        client,
    ):
        yield client, f"/api/v1/teams/{team_id}/sync"
        Lenta.soltar = True
    sync_en_curso.reiniciar()
    rate_limit.reiniciar()


def _hasta(client: TestClient, ruta: str, cumple: Any) -> dict[str, Any]:
    for _ in range(300):
        parte = client.get(f"{ruta}/progress").json()
        if cumple(parte):
            return parte
        time.sleep(0.01)
    raise AssertionError(parte)


def test_contesta_enseguida_y_sigue_sola(club: tuple[TestClient, str]) -> None:
    client, ruta = club
    lanzada = client.post(f"{ruta}/start")
    assert lanzada.status_code == 202
    assert lanzada.json()["estado"] == "corriendo"

    # Quien vuelve encuentra el progreso entero, no sólo lo que pase desde ya.
    parte = _hasta(client, ruta, lambda p: len(p["lineas"]) == 2)
    assert parte["id"] == lanzada.json()["id"]
    assert parte["lineas"] == ["plantilla", "economía"]
    assert client.get(f"{ruta}/progress?desde=1").json()["lineas"] == ["economía"]

    Lenta.soltar = True
    final = _hasta(client, ruta, lambda p: p["estado"] != "corriendo")
    assert final["estado"] == "lista"
    assert final["resultado"]["syncId"] == 7
    assert final["terminadaHaceSegundos"] == 0


def test_pulsar_otra_vez_no_lanza_una_segunda(club: tuple[TestClient, str]) -> None:
    client, ruta = club
    primera = client.post(f"{ruta}/start").json()
    segunda = client.post(f"{ruta}/start").json()
    assert segunda["id"] == primera["id"]
    _hasta(client, ruta, lambda p: len(p["lineas"]) == 2)
    assert Lenta.lanzadas == 1


def test_un_fallo_queda_dicho_y_deja_volver_a_sincronizar(club: tuple[TestClient, str]) -> None:
    client, ruta = club
    Lenta.falla, Lenta.soltar = RuntimeError("boom"), True
    primera = client.post(f"{ruta}/start").json()
    fallo = _hasta(client, ruta, lambda p: p["estado"] != "corriendo")
    assert fallo["estado"] == "fallo"
    assert fallo["error"]
    assert fallo["resultado"] is None

    Lenta.falla = None
    assert client.post(f"{ruta}/start").json()["id"] != primera["id"]
    assert _hasta(client, ruta, lambda p: p["estado"] != "corriendo")["estado"] == "lista"


def test_sin_ninguna_lo_dice(club: tuple[TestClient, str]) -> None:
    client, ruta = club
    assert client.get(f"{ruta}/progress").json()["estado"] == "ninguna"


@pytest.mark.seguridad
def test_el_progreso_de_otro_no_se_ve(club: tuple[TestClient, str]) -> None:
    client, ruta = club
    client.cookies.clear()
    assert client.get(f"{ruta}/progress").status_code == 401
