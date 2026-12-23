"""Las bajas de cada jugador, sacadas de las lecturas de su `InjuryLevel`.

2026-12-21, pedido del usuario: un módulo de lesiones. CHPP sólo da, en cada
lectura, las semanas de baja que Hattrick PREVÉ (`InjuryLevel`): −1 sano, 0
magullado --puede jugar-- y de 1 en adelante semanas fuera. No hay un registro
de lesiones; el historial se reconstruye juntando lecturas seguidas.

Aquí no se estima nada: ni cuándo vuelve un jugador ni cuánto acorta la baja el
médico. Las semanas son las de Hattrick y las fechas son las de las lecturas,
así que una baja se sabe «entre» dos lecturas y no en un día exacto.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

SANO = -1
MAGULLADO = 0


@dataclass(frozen=True)
class Lectura:
    captured_at: datetime
    injury_level: int


@dataclass(frozen=True)
class Baja:
    """Una baja: lecturas seguidas con el jugador lesionado o magullado."""

    #: La primera lectura en que se le vio tocado.
    visto_desde: datetime
    #: La última lectura en que se le vio sano antes. `None` = ya estaba
    #: tocado la primera vez que se le leyó, y el comienzo no se sabe.
    sano_antes: datetime | None
    #: La última lectura en que seguía tocado.
    visto_hasta: datetime
    #: La primera lectura en que ya estaba sano. `None` = sigue de baja.
    sano_desde: datetime | None
    semanas_al_empezar: int
    semanas_maximas: int
    semanas_ahora: int

    @property
    def abierta(self) -> bool:
        return self.sano_desde is None

    @property
    def magulladura(self) -> bool:
        """Nunca pasó de magullado: no se perdió ningún partido por ella."""
        return self.semanas_maximas == MAGULLADO


@dataclass
class _EnCurso:
    visto_desde: datetime
    sano_antes: datetime | None
    semanas_al_empezar: int
    visto_hasta: datetime
    semanas_maximas: int
    semanas_ahora: int

    def cerrar(self, sano_desde: datetime | None) -> Baja:
        return Baja(
            visto_desde=self.visto_desde,
            sano_antes=self.sano_antes,
            visto_hasta=self.visto_hasta,
            sano_desde=sano_desde,
            semanas_al_empezar=self.semanas_al_empezar,
            semanas_maximas=self.semanas_maximas,
            semanas_ahora=self.semanas_ahora,
        )


def bajas(lecturas: Iterable[Lectura]) -> list[Baja]:
    """Las bajas de un jugador, en orden. Las lecturas pueden venir desordenadas.

    Una baja que empeora sin pasar por sano (una segunda lesión encima de la
    primera, o un magullado que acaba lesionado) es la misma baja: entre dos
    lecturas no hay forma de saber que fueron dos, y partirla inventaría una
    curación que nadie vio.
    """
    resultado: list[Baja] = []
    ultima_sana: datetime | None = None
    en_curso: _EnCurso | None = None

    for lectura in sorted(lecturas, key=lambda le: le.captured_at):
        nivel = lectura.injury_level
        if nivel <= SANO:
            if en_curso is not None:
                resultado.append(en_curso.cerrar(sano_desde=lectura.captured_at))
                en_curso = None
            ultima_sana = lectura.captured_at
        elif en_curso is None:
            en_curso = _EnCurso(
                visto_desde=lectura.captured_at,
                sano_antes=ultima_sana,
                semanas_al_empezar=nivel,
                visto_hasta=lectura.captured_at,
                semanas_maximas=nivel,
                semanas_ahora=nivel,
            )
        else:
            en_curso.visto_hasta = lectura.captured_at
            en_curso.semanas_maximas = max(en_curso.semanas_maximas, nivel)
            en_curso.semanas_ahora = nivel

    if en_curso is not None:
        resultado.append(en_curso.cerrar(sano_desde=None))
    return resultado


# ── Tarjetas (2026-12-22, pedido del usuario) ─────────────────────────────
#
# `Cards` de players.xml: las amarillas acumuladas, y 3 si está sancionado,
# sea por tres amarillas o por una roja. Tampoco aquí se estima nada.

SANCIONADO = 3
A_UNA_AMARILLA = 2


@dataclass(frozen=True)
class LecturaDeTarjetas:
    captured_at: datetime
    #: `None` = esa lectura no trajo tarjetas (antes de guardarlas).
    cards: int | None


def sancionado_desde(lecturas: Iterable[LecturaDeTarjetas]) -> datetime | None:
    """Si en la última lectura está sancionado, la primera de la racha en
    que ya lo estaba; si no, `None`. Una lectura sin tarjetas corta la racha:
    no se sabe qué había."""
    desde: datetime | None = None
    for lectura in sorted(lecturas, key=lambda le: le.captured_at):
        if lectura.cards is not None and lectura.cards >= SANCIONADO:
            desde = desde or lectura.captured_at
        else:
            desde = None
    return desde
