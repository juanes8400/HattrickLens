"""Los Parámetros de Juveniles viven en la cuenta (2026-12-19).

Pedido del usuario: que no dependan del navegador. Lo que se protege es que
vuelvan tal cual se guardaron, que cada cuenta tenga los suyos y que no se
pueda guardar un valor que la pantalla no sabría pintar.
"""

import asyncio
from typing import Any, get_args

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints.academy import HabilidadJuvenil
from app.domain.engines import youth_skill_score as yss
from app.infrastructure.db import models as m
from app.infrastructure.db.session import get_session
from app.infrastructure.security.jwt import COOKIE_NAME, create_session_token
from app.main import app

RUTA = "/api/v1/academy/params"
MIOS = {
    "soonMaxDays": 60,
    "weightBase": 2.5,
    "trainableMethod": "edit",
    "trainable": {"defending": 7, "set_pieces": 0},
    "trainableWeight": 0.2,
}


@pytest.fixture
def montaje() -> Any:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup() -> list[int]:
        async with engine.begin() as conn:
            await conn.run_sync(m.Base.metadata.create_all)
        async with factory() as s:
            s.add_all([m.User(ht_user_id=1), m.User(ht_user_id=2)])
            await s.commit()
            return list((await s.scalars(select(m.User.id).order_by(m.User.id))).all())

    ids = asyncio.run(setup())

    async def override_session() -> Any:
        async with factory() as s:
            yield s

    app.dependency_overrides[get_session] = override_session

    def cliente(user_id: int) -> TestClient:
        return TestClient(app, cookies={COOKIE_NAME: create_session_token(user_id)})

    yield [cliente(i) for i in ids], factory
    app.dependency_overrides.clear()


def test_sin_guardar_nada_dice_que_no_hay_y_cuales_son_los_originales(montaje: Any) -> None:
    (yo, _), _f = montaje
    d = yo.get(RUTA).json()
    assert d["params"] is None
    assert d["slotCounts"] == yss.slot_trainable()
    assert d["suggestedTrainableWeight"] == yss.trainable_weight_for()


def test_vuelven_como_se_guardaron_y_cada_cuenta_tiene_los_suyos(montaje: Any) -> None:
    (yo, otro), _f = montaje
    r = yo.put(RUTA, json=MIOS)
    assert r.status_code == 200
    assert yo.get(RUTA).json()["params"] == MIOS
    assert otro.get(RUTA).json()["params"] is None


def test_null_significa_el_original_y_sobrevive(montaje: Any) -> None:
    (yo, _), _f = montaje
    sueltos = {**MIOS, "trainable": None, "trainableWeight": None}
    assert yo.put(RUTA, json=sueltos).status_code == 200
    assert yo.get(RUTA).json()["params"] == sueltos


@pytest.mark.parametrize(
    "malo",
    [
        {"soonMaxDays": 113},
        {"weightBase": 9},
        {"trainableMethod": "inventado"},
        {"trainable": {"cocina": 3}},
        {"trainable": {"defending": -1}},
        {"trainableWeight": -0.1},
    ],
)
def test_lo_que_no_cabe_en_los_mandos_no_se_guarda(montaje: Any, malo: dict[str, Any]) -> None:
    (yo, _), _f = montaje
    assert yo.put(RUTA, json={**MIOS, **malo}).status_code == 422
    assert yo.get(RUTA).json()["params"] is None


def test_algo_ilegible_en_la_base_cuenta_como_no_tener(montaje: Any) -> None:
    (yo, _), factory = montaje

    async def romper() -> None:
        async with factory() as s:
            await s.execute(update(m.User).values(youth_params="{esto no"))
            await s.commit()

    asyncio.run(romper())
    r = yo.get(RUTA)
    assert r.status_code == 200
    assert r.json()["params"] is None


def test_las_habilidades_son_las_del_motor() -> None:
    assert get_args(HabilidadJuvenil) == yss.SKILLS


def test_sin_sesion_no_hay_parametros(montaje: Any) -> None:
    assert TestClient(app).get(RUTA).status_code == 401
    assert TestClient(app).put(RUTA, json=MIOS).status_code == 401
