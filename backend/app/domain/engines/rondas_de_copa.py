"""La ronda de cada partido de copa, con las que el equipo se salta.

En la copa principal se entra en la ronda 1 y se avanza de una en una, así que
contar los partidos de la llave da la ronda (verificado el 2026-08-13).

En las Desafío no (2026-12-09, lo vio el usuario en la Copa Tayrona Zafiro):
cada una recibe a los eliminados de dos rondas de la principal, y los de la
segunda tanda entran con la Desafío ya empezada. El que perdió en la ronda 4
de la principal juega su primer partido de la Zafiro en la ronda 2. Contar
decía «ronda 1» y faltaba la ronda que se saltó.

Por eso fuera de la principal la ronda sale de un ancla --una fecha con su
ronda conocida-- y de las semanas que separan cada partido de ella: la copa
juega una ronda por semana. Dos anclas, por orden de fiabilidad:

1. La ronda oficial de Hattrick, cuando es la copa en la que se sigue vivo y
   tiene el próximo partido programado: ese partido es esa ronda.
2. El calendario de la principal: la Desafío de índice i juega su ronda 1 la
   semana de la ronda i + 1 de la principal (Esmeralda recibe a los que
   pierden la 1, Rubí la 2, Zafiro la 3). Sale de la ronda de cualquier
   partido de la principal.

Si el ancla da algo imposible --una ronda menor que 1, dos partidos en la
misma ronda--, se vuelve a contar: mejor el número de siempre que uno roto.
"""

from __future__ import annotations

from datetime import date

SEMANA = 7


def _semanas(desde: date, hasta: date) -> int:
    """Semanas enteras entre dos fechas; la copa puede caer en días distintos
    de la semana, así que se redondea."""
    return round((hasta - desde).days / SEMANA)


def contadas(n: int) -> list[int]:
    return list(range(1, n + 1))


def rondas_desde_ancla(fechas: list[date], ancla: tuple[date, int] | None) -> list[int]:
    """La ronda de cada fecha (ordenadas) a partir de un ancla (fecha, ronda).

    Sin ancla, o si el ancla da una numeración imposible, se cuentan."""
    if not fechas or ancla is None:
        return contadas(len(fechas))
    fecha_ancla, ronda_ancla = ancla
    rondas = [ronda_ancla + _semanas(fecha_ancla, f) for f in fechas]
    if rondas[0] < 1 or any(b <= a for a, b in zip(rondas, rondas[1:], strict=False)):
        return contadas(len(fechas))
    return rondas


def ancla_por_la_principal(
    fecha_principal: date, ronda_principal: int, indice_desafio: int
) -> tuple[date, int]:
    """El ancla de una Desafío sacada de un partido de la principal.

    La Desafío de índice i juega su ronda r la semana de la ronda r + i de la
    principal, así que la fecha de la ronda R de la principal es la de la
    ronda R − i de la Desafío (que puede ser 0 o menos: el ancla sólo fija la
    escala, no tiene por qué ser un partido jugado)."""
    return fecha_principal, ronda_principal - indice_desafio


def es_campeon(
    ultima_ronda_jugada: int | None,
    ultimo_resultado: str | None,
    hay_proximo: bool,
    ronda_oficial: int,
    rondas_que_faltan: int,
) -> bool:
    """Si la copa se ganó (2026-12-10, el recuadro «Campeón de…»).

    La copa está en la final cuando Hattrick dice que no le faltan rondas
    (`MatchRoundsLeft = 0`), y su ronda oficial es entonces la final. Se es
    campeón si el último partido jugado es esa ronda, se ganó y no queda otro
    por jugar. Una ronda oficial negativa es el valor por defecto de las
    filas viejas: no dice nada, así que no se da a nadie por campeón.
    """
    return (
        ronda_oficial >= 1
        and rondas_que_faltan == 0
        and not hay_proximo
        and ultimo_resultado == "V"
        and ultima_ronda_jugada == ronda_oficial
    )
