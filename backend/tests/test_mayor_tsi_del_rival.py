"""La barra «Mayor TSI» de la comparación de plantilla (2026-12-07)."""

from app.api.v1.endpoints.rivals import _el_de_mas_tsi


def test_elige_al_de_mas_tsi_de_la_plantilla_propia() -> None:
    propios = [
        {"ht_player_id": 1, "name": "Uno", "tsi": 100_000, "age_years": 30},
        {"ht_player_id": 2, "name": "Casimiro Figueroa", "tsi": 512_400, "age_years": 27},
    ]
    assert _el_de_mas_tsi(propios, {}) == {
        "player_name": "Casimiro Figueroa",
        "tsi": 512_400,
        "age_years": 27,
        "last_position": None,
    }


def test_el_rival_trae_nombre_y_apellido_por_separado_y_su_puesto() -> None:
    rivales = [
        {
            "ht_player_id": 7,
            "first_name": "Seyhan",
            "last_name": "Öznur",
            "tsi": 298_000,
            "age_years": 24,
        },
        {
            "ht_player_id": 8,
            "first_name": "Otro",
            "last_name": "Más",
            "tsi": 1_000,
            "age_years": 19,
        },
    ]
    fila = _el_de_mas_tsi(rivales, {7: 100})
    assert fila is not None
    assert fila["player_name"] == "Seyhan Öznur"
    assert fila["tsi"] == 298_000
    assert fila["last_position"] is not None


def test_sin_plantilla_no_hay_barra() -> None:
    assert _el_de_mas_tsi([], {}) is None
