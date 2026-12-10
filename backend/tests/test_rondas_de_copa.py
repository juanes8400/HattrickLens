"""La ronda de cada partido de copa, con las que se salta (2026-12-09)."""

from datetime import date

from app.domain.engines.rondas_de_copa import (
    ancla_por_la_principal,
    contadas,
    es_campeon,
    rondas_desde_ancla,
)


def test_sin_ancla_se_cuentan() -> None:
    assert rondas_desde_ancla([date(2026, 12, 9), date(2026, 12, 16)], None) == [1, 2]


def test_la_zafiro_con_la_ronda_oficial_salta_la_primera() -> None:
    """El caso del usuario: perdió la R4 de la principal el 02/12, ganó en la
    Zafiro el 09/12 y Hattrick dice ronda 3 para el partido del 16/12."""
    fechas = [date(2026, 12, 9), date(2026, 12, 16)]
    assert rondas_desde_ancla(fechas, (date(2026, 12, 16), 3)) == [2, 3]


def test_la_zafiro_con_el_calendario_de_la_principal_da_lo_mismo() -> None:
    """Ya eliminado de la Zafiro no hay ronda oficial: la última de la
    principal (R4 el 02/12) y el índice 3 de la Zafiro bastan."""
    fechas = [date(2026, 12, 9), date(2026, 12, 16)]
    ancla = ancla_por_la_principal(date(2026, 12, 2), 4, 3)
    assert rondas_desde_ancla(fechas, ancla) == [2, 3]


def test_la_rubi_desde_la_ronda_2_empieza_en_la_1() -> None:
    """Lo verificado el 2026-08-13: pierde la R2, la Rubí empieza en la 1."""
    ancla = ancla_por_la_principal(date(2026, 8, 4), 2, 2)
    assert rondas_desde_ancla([date(2026, 8, 11), date(2026, 8, 18)], ancla) == [1, 2]


def test_un_ancla_imposible_vuelve_a_contar() -> None:
    assert rondas_desde_ancla([date(2026, 12, 9)], (date(2026, 12, 9), 0)) == [1]
    mismo_dia = [date(2026, 12, 9), date(2026, 12, 10)]
    assert rondas_desde_ancla(mismo_dia, (date(2026, 12, 10), 3)) == contadas(2)


def test_un_dia_de_diferencia_no_cambia_de_semana() -> None:
    fechas = [date(2026, 12, 8), date(2026, 12, 16)]
    assert rondas_desde_ancla(fechas, (date(2026, 12, 16), 3)) == [2, 3]


def test_campeon_al_ganar_la_final() -> None:
    assert es_campeon(3, "V", False, 3, 0)


def test_no_es_campeon_si_pierde_la_final_o_aun_no_la_juega() -> None:
    assert not es_campeon(3, "D", False, 3, 0)
    assert not es_campeon(2, "V", True, 3, 0)
    assert not es_campeon(2, "V", False, 3, 0)


def test_no_es_campeon_si_a_la_copa_le_faltan_rondas_o_no_hay_dato() -> None:
    assert not es_campeon(3, "V", False, 3, 2)
    assert not es_campeon(3, "V", False, -1, 0)


def test_ganar_la_semifinal_sin_la_final_publicada_no_es_ser_campeon() -> None:
    """Hattrick tarda en publicar el siguiente cruce: entre tanto no hay
    partido próximo, pero eso no basta para dar a nadie por campeón."""
    # La copa aún figura en la semifinal: le falta una ronda.
    assert not es_campeon(5, "V", False, 5, 1)
    # La copa ya pasó a la final: la última ganada fue la semifinal.
    assert not es_campeon(5, "V", False, 6, 0)
