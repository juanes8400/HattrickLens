"""La tabla de criterios, fijada contra lo que contestó el propio Hattrick.

Cada caso de `OBSERVADO` es un sondeo real del 2026-10-10: un perfil que se le
metió al panel «Editar búsqueda» del Comparador de Transferencias y la lista de
criterios que devolvió, traducida a números con el glosario oficial.

Esto no comprueba que el motor sea coherente consigo mismo: lo comprueba contra
una fuente ajena. Si alguien toca una constante, estas pruebas lo cazan.

Los datos en bruto, con el método y las fronteras que se buscaron por bisección,
están en `docs/reference/sondeo-comparador/`.
"""

from __future__ import annotations

import pytest

from app.domain.engines.criterios_hattrick import (
    Criterios,
    _puestos,
    _tipo,
    _umbral_de_portero,
    criterios_de,
    es_holgado,
    liston_de,
    rareza,
)

ABREVIATURA = {
    "keeper": "Por",
    "defending": "Def",
    "playmaking": "Jug",
    "winger": "Lat",
    "passing": "Pas",
    "scoring": "Ano",
    "set_pieces": "BP",
}


def _pinta(criterios: Criterios) -> str:
    """Los criterios en el mismo formato compacto con que se anotó el sondeo."""
    if criterios.edad_minima == criterios.edad_maxima:
        trozos = [f"Ed={criterios.edad_minima}"]
    else:
        trozos = [f"Ed{criterios.edad_minima}-{criterios.edad_maxima}"]
    for c in criterios.habilidades:
        nombre = ABREVIATURA[c.habilidad]
        if c.operador == "=":
            trozos.append(f"{nombre}={c.minimo}")
        elif c.operador == "banda":
            trozos.append(f"{nombre} {c.minimo}-{c.maximo}")
        elif c.operador == ">=":
            trozos.append(f"{nombre}>={c.minimo}")
        else:
            trozos.append(f"{nombre}<={c.maximo}")
    return " ".join(trozos)


def perfil(
    *,
    keeper: int = 0,
    defending: int = 0,
    playmaking: int = 0,
    winger: int = 0,
    passing: int = 0,
    scoring: int = 0,
    set_pieces: int = 0,
) -> dict[str, int]:
    return {
        "keeper": keeper,
        "defending": defending,
        "playmaking": playmaking,
        "winger": winger,
        "passing": passing,
        "scoring": scoring,
        "set_pieces": set_pieces,
    }


#: (qué es, edad, perfil, lo que contestó Hattrick)
OBSERVADO: list[tuple[str, int, dict[str, int], str]] = [
    # --- Los dos jugadores reales con los que empezó todo ---
    (
        "Moises Llauge, defensa de 29",
        29,
        perfil(
            defending=14, passing=13, winger=11, playmaking=4, scoring=2, keeper=1, set_pieces=6
        ),
        "Ed28-30 Def=14 Pas 12-14 Lat>=11 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        "Anders Ebbesen, portero de 28",
        28,
        perfil(keeper=15, defending=8, scoring=3, playmaking=2, passing=2, winger=1, set_pieces=22),
        "Ed27-29 Por=15 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5",
    ),
    # --- Los tres operadores de la tercera, con el mismo perfil ---
    (
        "tercera baja, se cae",
        25,
        perfil(defending=16, playmaking=12, passing=4),
        "Ed24-26 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "tercera media, banda",
        25,
        perfil(defending=16, playmaking=12, passing=8),
        "Ed24-26 Def=16 Jug 11-13 Pas 7-10 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "tercera alta, suelo",
        25,
        perfil(defending=16, playmaking=12, passing=11),
        "Ed24-26 Def=16 Jug 11-13 Pas>=11 Lat<=5 Ano<=5 Por<=5",
    ),
    # --- La segunda: la abre su propio nivel, o la tercera ---
    (
        "segunda clavada",
        25,
        perfil(defending=13, playmaking=9, passing=6),
        "Ed=25 Def=13 Jug=9 Pas 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "la tercera en 7 abre la segunda",
        25,
        perfil(defending=13, playmaking=9, passing=7),
        "Ed=25 Def=13 Jug 8-10 Pas 6-8 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "segunda en 10, banda sin ayuda",
        25,
        perfil(defending=18, playmaking=10),
        "Ed24-26 Def=18 Jug 9-11 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "segunda en 8, clavada",
        25,
        perfil(defending=18, playmaking=8),
        "Ed24-26 Def=18 Jug=8 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    # --- El dial, en sus dos fronteras medidas ---
    (
        "justo por debajo del dial",
        25,
        perfil(defending=14, playmaking=10, passing=6),
        "Ed=25 Def=14 Jug 9-11 Pas 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "justo por encima del dial",
        25,
        perfil(defending=14, playmaking=10, passing=7),
        "Ed24-26 Def=14 Jug 9-11 Pas 6-9 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "la primera en 17 afloja sola",
        25,
        perfil(defending=17, playmaking=5),
        "Ed24-26 Def=17 Jug=5 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "la primera en 16 no",
        25,
        perfil(defending=16, playmaking=5),
        "Ed=25 Def=16 Jug=5 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    # --- El reparto de puestos ---
    (
        "el valor manda sobre la plantilla",
        25,
        perfil(defending=16, playmaking=8),
        "Ed=25 Def=16 Jug=8 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "empatadas, manda la plantilla",
        25,
        perfil(defending=16, playmaking=8, passing=8),
        "Ed24-26 Def=16 Pas 7-9 Jug 7-10 Lat<=5 Ano<=5 Por<=5",
    ),
    # --- El tipo Pases, que clava Lateral valga lo que valga ---
    (
        "pasador puro: Lateral primero, en cero",
        25,
        perfil(passing=16),
        "Ed=25 Lat=0 Pas 15-17 Jug<=4 Def<=4 Ano<=4 Por<=4",
    ),
    (
        "pasador con algo de Lateral",
        25,
        perfil(passing=16, winger=12),
        "Ed24-26 Lat=12 Pas 15-17 Jug<=5 Def<=5 Ano<=5 Por<=5",
    ),
    # --- Las plantillas desnudas de cada tipo ---
    (
        "plantilla del portero",
        25,
        perfil(keeper=16),
        "Ed=25 Por=16 Def<=1 BP<=4 Lat<=4 Ano<=4 Jug<=4",
    ),
    (
        "la segunda del portero, clavada en 6",
        25,
        perfil(keeper=15, defending=6),
        "Ed24-26 Por=15 Def=6 BP<=5 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "y con banda ya en 7",
        25,
        perfil(keeper=15, defending=7),
        "Ed24-26 Por=15 Def 6-8 BP<=5 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "el dial del portero salta justo en 21",
        25,
        perfil(keeper=15, defending=5),
        "Ed=25 Por=15 Def=5 BP<=4 Lat<=4 Ano<=4 Jug<=4",
    ),
    (
        "plantilla del defensa",
        25,
        perfil(defending=16),
        "Ed=25 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "plantilla del medio",
        25,
        perfil(playmaking=16),
        "Ed=25 Jug=16 Pas<=2 Def<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "plantilla del extremo",
        25,
        perfil(winger=16),
        "Ed=25 Lat=16 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4",
    ),
    (
        "plantilla del delantero",
        25,
        perfil(scoring=16),
        "Ed=25 Ano=16 Pas<=2 Lat<=4 Jug<=4 Def<=4 Por<=4",
    ),
    # --- El portero y su balon parado ---
    (
        "balon parado medio, banda ancha",
        25,
        perfil(keeper=15, defending=8, set_pieces=10),
        "Ed24-26 Por=15 Def 7-9 BP 7-13 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "balon parado al tope, suelo fijo",
        25,
        perfil(keeper=15, defending=8, set_pieces=20),
        "Ed24-26 Por=15 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "el balon parado del portero mueve el dial",
        25,
        perfil(keeper=12, defending=8),
        "Ed=25 Por=12 Def 7-9 BP<=4 Lat<=4 Ano<=4 Jug<=4",
    ),
    (
        "y con el alto, se abre",
        25,
        perfil(keeper=12, defending=8, set_pieces=15),
        "Ed24-26 Por=12 Def 7-9 BP 12-18 Lat<=5 Ano<=5 Jug<=5",
    ),
    # --- La edad, en sus tres zonas ---
    (
        "al joven le aprietan TODA la busqueda",
        20,
        perfil(defending=16, playmaking=12),
        "Ed=20 Def=16 Jug 11-13 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "y a los 22 ya no",
        22,
        perfil(defending=16, playmaking=12),
        "Ed21-23 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "de viejo se abre la edad pero no el resto",
        32,
        perfil(defending=12, playmaking=9, passing=5),
        "Ed31-33 Def=12 Jug=9 Pas 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "adelantar cuesta la distancia en la plantilla",
        25,
        perfil(defending=16, passing=7, winger=8),
        "Ed24-26 Def=16 Pas 6-8 Lat 7-10 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        "con un nivel mas, ya adelanta",
        25,
        perfil(defending=16, passing=7, winger=9),
        "Ed24-26 Def=16 Lat 8-10 Pas 6-9 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        "en medio: sigue al dial",
        25,
        perfil(defending=12, playmaking=9),
        "Ed=25 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "viejo: abierta aunque el dial este ajustado",
        32,
        perfil(defending=12, playmaking=9),
        "Ed31-33 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    # --- Los quince de la validacion ciega final: el modulo predijo los quince
    # --- antes de que Hattrick los contestara, y acerto los quince.
    (
        "ciego: lateral con cuarta habilidad",
        26,
        perfil(defending=15, playmaking=5, winger=11, passing=9),
        "Ed25-27 Def=15 Lat 10-12 Pas 8-11 Jug 4-7 Ano<=5 Por<=5",
    ),
    (
        "ciego: medio con empate arriba",
        24,
        perfil(defending=8, playmaking=11, passing=11),
        "Ed=24 Jug=11 Pas 10-12 Def 7-9 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "ciego: delantero joven",
        20,
        perfil(winger=11, passing=9, scoring=13),
        "Ed=20 Ano=13 Lat 10-12 Pas 8-10 Jug<=4 Def<=4 Por<=4",
    ),
    (
        "ciego: extremo viejo",
        32,
        perfil(playmaking=10, winger=14, passing=7),
        "Ed31-33 Lat=14 Jug 9-11 Pas 6-8 Def<=4 Ano<=4 Por<=4",
    ),
    (
        "ciego: portero con balon parado alto",
        27,
        perfil(keeper=16, defending=9, set_pieces=14),
        "Ed26-28 Por=16 Def 8-10 BP 11-17 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "ciego: cuatro habilidades iguales",
        23,
        perfil(defending=10, playmaking=10, winger=10, passing=10),
        "Ed22-24 Lat=10 Jug 9-11 Pas 9-12 Def 8-10 Ano<=5 Por<=5",
    ),
    (
        "ciego: pasador tratado como medio",
        29,
        perfil(playmaking=12, winger=9, passing=15),
        "Ed28-30 Jug=12 Pas 14-16 Lat 8-11 Def<=5 Ano<=5 Por<=5",
    ),
    (
        "ciego: delantero de 18",
        18,
        perfil(passing=7, scoring=11),
        "Ed=18 Ano=11 Pas=7 Lat<=4 Jug<=4 Def<=4 Por<=4",
    ),
    (
        "ciego: defensa con medio alto",
        25,
        perfil(defending=13, playmaking=12, passing=6),
        "Ed24-26 Def=13 Jug 11-13 Pas 5-8 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        "ciego: portero con balon parado bajo",
        30,
        perfil(keeper=13, defending=11, set_pieces=6),
        "Ed29-31 Por=13 Def 10-12 BP 3-9 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "ciego: extremo de 17 con poco mas",
        22,
        perfil(playmaking=3, winger=17, passing=8),
        "Ed21-23 Lat=17 Pas=8 Jug<=5 Def<=5 Ano<=5 Por<=5",
    ),
    (
        "ciego: cuatro a nueve",
        28,
        perfil(defending=9, playmaking=9, winger=9, passing=9),
        "Ed=28 Lat=9 Jug 8-10 Pas 8-10 Def 7-9 Ano<=4 Por<=4",
    ),
    (
        "ciego: goleador de elite",
        31,
        perfil(winger=10, passing=14, scoring=18),
        "Ed30-32 Ano=18 Pas 13-15 Lat 9-12 Jug<=5 Def<=5 Por<=5",
    ),
    (
        "ciego: defensa joven",
        19,
        perfil(defending=14, playmaking=8, passing=6),
        "Ed=19 Def=14 Jug=8 Pas 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "ciego: extremo y pases empatados",
        25,
        perfil(defending=5, playmaking=7, winger=11, passing=11),
        "Ed=25 Lat=11 Pas 10-12 Jug 6-8 Def 4-6 Ano<=4 Por<=4",
    ),
    # --- El cuarto puesto, barrido con Def 14, Jug 10 y Pases 8 de tercera
    (
        "4o por debajo del 3o",
        25,
        perfil(defending=14, playmaking=10, passing=8, winger=7),
        "Ed24-26 Def=14 Jug 9-11 Pas 7-10 Lat 6-9 Ano<=5 Por<=5",
    ),
    (
        "4o al alcanzar al 3o se abre",
        25,
        perfil(defending=14, playmaking=10, passing=8, winger=8),
        "Ed24-26 Def=14 Jug 9-11 Pas 7-10 Lat 6-11 Ano<=5 Por<=5",
    ),
    (
        "4o por encima del 3o",
        25,
        perfil(defending=14, playmaking=10, passing=8, winger=9),
        "Ed24-26 Def=14 Jug 9-11 Pas 7-10 Lat 7-12 Ano<=5 Por<=5",
    ),
    (
        "y con 10 el 4o ya adelanta al 3o",
        25,
        perfil(defending=14, playmaking=10, passing=8, winger=10),
        "Ed24-26 Def=14 Jug 9-11 Lat 9-12 Pas 6-11 Ano<=5 Por<=5",
    ),
    # --- El techo de los sobrantes, con valor propio
    (
        "sobrante con valor, holgado: v+2",
        25,
        perfil(defending=16, playmaking=12, passing=10, winger=8, scoring=7),
        "Ed24-26 Def=16 Jug 11-13 Pas 9-12 Lat 6-11 Ano<=9 Por<=5",
    ),
    (
        "sobrante con valor, ajustado: v+1",
        25,
        perfil(defending=9, playmaking=8, passing=7, winger=7, scoring=7),
        "Ed=25 Def=9 Jug 7-9 Pas 6-8 Lat 6-8 Ano<=8 Por<=4",
    ),
    # --- El clamp del joven aguanta hasta con un perfil de elite
    (
        "a los 20, ni con Defensa 19 se afloja",
        20,
        perfil(defending=19, playmaking=15),
        "Ed=20 Def=19 Jug 14-16 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "y a los 22 ya se afloja",
        22,
        perfil(defending=19, playmaking=15),
        "Ed21-23 Def=19 Jug 14-16 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    # --- Segunda validacion ciega, doce perfiles nuevos, doce aciertos
    (
        "ciego2: defensa con cuarta alta",
        26,
        perfil(defending=17, playmaking=13, passing=11, winger=9),
        "Ed25-27 Def=17 Jug 12-14 Pas>=11 Lat 7-12 Ano<=5 Por<=5",
    ),
    (
        "ciego2: medio con cuatro",
        24,
        perfil(playmaking=13, passing=10, defending=9, winger=8),
        "Ed23-25 Jug=13 Pas 9-11 Def 8-11 Lat 6-11 Ano<=5 Por<=5",
    ),
    (
        "ciego2: delantero de 21",
        21,
        perfil(scoring=15, passing=12, winger=10),
        "Ed=21 Ano=15 Pas 11-13 Lat 9-11 Jug<=4 Def<=4 Por<=4",
    ),
    (
        "ciego2: portero viejo",
        33,
        perfil(keeper=15, defending=10, set_pieces=11),
        "Ed32-34 Por=15 Def 9-11 BP 8-14 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        "ciego2: extremo con cinco habilidades",
        28,
        perfil(defending=8, playmaking=11, winger=12, passing=10, scoring=6),
        "Ed27-29 Lat=12 Jug 10-12 Pas 9-12 Def 6-11 Ano<=8 Por<=5",
    ),
    (
        "ciego2: defensa de 19",
        19,
        perfil(defending=11, playmaking=9, passing=8),
        "Ed=19 Def=11 Jug 8-10 Pas 7-9 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "ciego2: pasador de elite",
        30,
        perfil(defending=7, playmaking=13, winger=11, passing=16),
        "Ed29-31 Jug=13 Pas 15-17 Lat>=11 Def 6-9 Ano<=5 Por<=5",
    ),
    (
        "ciego2: empate arriba baja el umbral",
        25,
        perfil(winger=12, passing=8, scoring=12),
        "Ed24-26 Lat=12 Ano 11-13 Pas 7-10 Jug<=5 Def<=5 Por<=5",
    ),
    (
        "ciego2: portero modesto",
        22,
        perfil(keeper=10, defending=7, set_pieces=3),
        "Ed=22 Por=10 Def 6-8 BP<=4 Lat<=4 Ano<=4 Jug<=4",
    ),
    (
        "ciego2: tres a ocho detras de un 16",
        31,
        perfil(defending=16, playmaking=8, winger=8, passing=8),
        "Ed30-32 Def=16 Pas 7-9 Jug 7-10 Lat 6-11 Ano<=5 Por<=5",
    ),
    (
        "ciego2: medio de 18",
        18,
        perfil(defending=6, playmaking=12, passing=9),
        "Ed=18 Jug=12 Pas=9 Def 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "ciego2: extremo completo",
        27,
        perfil(defending=11, playmaking=12, winger=14, passing=13),
        "Ed26-28 Lat=14 Pas 12-14 Jug>=12 Def 9-14 Ano<=5 Por<=5",
    ),
    # --- El cuarto puesto se corta en la PRIMERA habilidad (2026-10-10)
    (
        "4o cortado por la primera, en 9",
        25,
        perfil(defending=9, playmaking=8, passing=8, winger=8),
        "Ed=25 Def=9 Pas 7-9 Jug 7-9 Lat 6-9 Ano<=4 Por<=4",
    ),
    (
        "y subiendo solo la primera a 10, el corte sube",
        25,
        perfil(defending=10, playmaking=8, passing=8, winger=8),
        "Ed=25 Def=10 Pas 7-9 Jug 7-9 Lat 6-10 Ano<=4 Por<=4",
    ),
    (
        "con la segunda en 9 el reparto cambia pero el corte sigue",
        25,
        perfil(defending=9, playmaking=9, passing=8, winger=8),
        "Ed=25 Def=9 Jug 8-10 Pas 7-9 Lat 6-9 Ano<=4 Por<=4",
    ),
    # --- Un cuarto criterio de identidad baja el liston del dial (2026-10-10)
    (
        "ciego3: delantero con cuatro habilidades",
        28,
        perfil(scoring=11, passing=10, winger=9, playmaking=8),
        "Ed27-29 Ano=11 Pas 9-11 Lat 8-11 Jug 6-11 Def<=5 Por<=5",
    ),
    (
        "ciego3: defensa con cuatro a nueve",
        25,
        perfil(defending=11, playmaking=9, passing=9, winger=9),
        "Ed24-26 Def=11 Pas 8-10 Jug 8-11 Lat 7-11 Ano<=5 Por<=5",
    ),
    (
        "ciego3: extremo completo",
        25,
        perfil(defending=8, playmaking=10, winger=12, passing=9),
        "Ed24-26 Lat=12 Jug 9-11 Pas 8-11 Def 6-11 Ano<=5 Por<=5",
    ),
    (
        "ciego3: medio con cuatro",
        24,
        perfil(defending=9, playmaking=13, winger=8, passing=11),
        "Ed23-25 Jug=13 Pas 10-12 Def 8-11 Lat 6-11 Ano<=5 Por<=5",
    ),
    (
        "ciego3: lateral con suelo en la tercera",
        26,
        perfil(defending=14, playmaking=8, winger=11, passing=12),
        "Ed25-27 Def=14 Pas 11-13 Lat>=11 Jug 6-11 Ano<=5 Por<=5",
    ),
    (
        "ciego3: chaval de 17",
        17,
        perfil(defending=10, playmaking=8),
        "Ed=17 Def=10 Jug=8 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    # --- La edad de los mayores: suelo abierto, no ventana (2026-10-11)
    (
        "a los 34 todavia es ventana",
        34,
        perfil(defending=12, playmaking=9),
        "Ed33-35 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "a los 35 se abre por arriba y no se cierra",
        35,
        perfil(defending=12, playmaking=9),
        "Ed35-99 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "y a los 40 sigue siendo el mismo suelo",
        40,
        perfil(defending=12, playmaking=9),
        "Ed35-99 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "pero con la busqueda holgada sigue siendo ventana",
        35,
        perfil(defending=16, playmaking=12),
        "Ed34-36 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    # --- Al pasador la edad no se le abre a los 32 (2026-10-11)
    (
        "el perfil que mando el usuario, clavado",
        23,
        perfil(keeper=1, defending=10, playmaking=3, winger=4, passing=10, scoring=3, set_pieces=6),
        "Ed=23 Def=10 Pas 9-11 Lat<=4 Jug<=4 Ano<=4 Por<=4",
    ),
    (
        "pasador de 33: edad clavada",
        33,
        perfil(passing=13, playmaking=7, defending=5),
        "Ed=33 Jug=7 Pas 12-14 Def 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "pasador de 34: todavia clavada",
        34,
        perfil(passing=13, playmaking=7, defending=5),
        "Ed=34 Jug=7 Pas 12-14 Def 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "pero al medio de 33 si se le abre",
        33,
        perfil(playmaking=13, passing=7, defending=5),
        "Ed32-34 Jug=13 Pas=7 Def 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "y al pasador a los 35 tambien se le abre el suelo",
        35,
        perfil(passing=13, playmaking=7, defending=5),
        "Ed35-99 Jug=7 Pas 12-14 Def 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    # --- Cada tipo tiene su juego de habilidades elegibles (2026-10-11)
    (
        "al defensa NO se le compara por Anotacion, ni con 9",
        25,
        perfil(defending=12, passing=10, scoring=9),
        "Ed=25 Def=12 Pas 9-11 Jug<=4 Lat<=4 Ano<=10 Por<=4",
    ),
    (
        "pero al extremo si, ya con 5",
        25,
        perfil(winger=10, passing=7, playmaking=5, scoring=5),
        "Ed=25 Lat=10 Pas=7 Jug 4-6 Ano 4-6 Def<=4 Por<=4",
    ),
    # --- La rejilla fina de la tercera contra la cuarta
    (
        "tercera y cuarta en 4: las dos a tope",
        25,
        perfil(defending=12, passing=10, playmaking=4, winger=4),
        "Ed=25 Def=12 Pas 9-11 Jug<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        "las dos en 5: las dos con banda",
        25,
        perfil(defending=12, passing=10, playmaking=5, winger=5),
        "Ed=25 Def=12 Pas 9-11 Jug 4-6 Lat 4-6 Ano<=4 Por<=4",
    ),
    (
        "la cuarta en 6 empuja el dial",
        25,
        perfil(defending=12, passing=10, playmaking=6, winger=7),
        "Ed24-26 Def=12 Pas 9-11 Lat 6-9 Jug 5-8 Ano<=5 Por<=5",
    ),
    (
        "sin cuarta no lo empuja",
        25,
        perfil(defending=12, passing=10, playmaking=6, winger=6),
        "Ed=25 Def=12 Pas 9-11 Jug 5-7 Lat 5-7 Ano<=4 Por<=4",
    ),
    (
        "lo que no puede ser criterio tampoco cuenta para la rareza",
        25,
        perfil(defending=12, passing=10, scoring=9),
        "Ed=25 Def=12 Pas 9-11 Jug<=4 Lat<=4 Ano<=10 Por<=4",
    ),
    # --- En el extremo, Defensa y Anotacion pesan lo mismo (2026-10-11)
    (
        "extremo real: Defensa adelanta a Jugadas por nivel",
        29,
        perfil(winger=15, defending=13, playmaking=11, passing=11),
        "Ed28-30 Lat=15 Def 12-14 Jug>=11 Pas 9-14 Ano<=5 Por<=5",
    ),
]


@pytest.mark.parametrize(
    ("que_es", "edad", "niveles", "esperado"),
    OBSERVADO,
    ids=[caso[0] for caso in OBSERVADO],
)
def test_reproduce_lo_que_contesto_hattrick(
    que_es: str, edad: int, niveles: dict[str, int], esperado: str
) -> None:
    assert _pinta(criterios_de(edad, niveles)) == esperado, que_es


def test_a_los_diecisiete_hay_tope_de_dias() -> None:
    """Y solo a los diecisiete. El panel no tiene campo de dias, asi que el 24
    esta observado pero no entendido."""
    assert criterios_de(17, perfil(defending=12, playmaking=9)).tope_de_dias == 24
    assert criterios_de(18, perfil(defending=12, playmaking=9)).tope_de_dias is None


@pytest.mark.parametrize(
    "dias,tope,suelo",
    [(-1, 24, None), (2, 24, None), (20, 24, None), (24, 24, None), (25, None, 25), (33, None, 25)],
)
def test_a_los_diecisiete_el_ano_se_parte_en_dos(
    dias: int, tope: int | None, suelo: int | None
) -> None:
    """2026-12-07: desde la ficha de uno de 17 años y 33 días Hattrick pone
    «Días >= 25», no «<= 24». Los de 2 y 20 días eran los medidos antes."""
    criterios = criterios_de(17, perfil(defending=12, playmaking=9), dias)
    assert (criterios.tope_de_dias, criterios.suelo_de_dias) == (tope, suelo)
    assert criterios_de(18, perfil(defending=12, playmaking=9), dias).suelo_de_dias is None


def test_el_balon_parado_no_toca_al_jugador_de_campo() -> None:
    """Medido: Defensa 14 y Jugadas 10 dan lo mismo con balon parado 0, 12 o 20."""
    sin = criterios_de(25, perfil(defending=14, playmaking=10))
    for nivel in (12, 20):
        con = criterios_de(25, perfil(defending=14, playmaking=10, set_pieces=nivel))
        assert _pinta(con) == _pinta(sin)


def test_la_rareza_solo_cuenta_cuatro_habilidades() -> None:
    """Con seis habilidades a 9 sigue ajustado, y con cuatro a 10 no.

    Es lo que corrigio la validacion ciega: la suma no acumula sin fin.
    """
    seis_a_nueve = perfil(defending=9, playmaking=9, winger=9, passing=9, scoring=9, keeper=9)
    assert not es_holgado(seis_a_nueve)
    assert rareza(seis_a_nueve) == 24
    cuatro_a_diez = perfil(defending=10, playmaking=10, winger=10, passing=10)
    assert es_holgado(cuatro_a_diez)


def test_el_portero_afloja_antes_que_el_jugador_de_campo() -> None:
    """Veintiuno contra veinticinco, medido por biseccion en los dos."""
    assert not es_holgado(perfil(keeper=12, defending=8))
    assert es_holgado(perfil(keeper=13, defending=8))
    assert not es_holgado(perfil(defending=16, playmaking=8))
    assert es_holgado(perfil(defending=16, playmaking=9))


# --- El orden cuando la tercera y la cuarta compiten de cerca ---------------

#: Rejilla de 4x4 sondeada el 2026-10-11 sobre un extremo con Lateral 10 y
#: Pases 7 fijos, moviendo Jugadas y Anotacion de 5 a 8. Es la que obligo a
#: darle al extremo un orden de desempate propio, con Anotacion por delante de
#: Defensa: los dieciseis salen con ella en la posicion 3 y ninguno con la 4.
REJILLA_DEL_ORDEN = {
    (5, 5): "Lat Pas Jug Ano Def. Por.",
    (5, 6): "Lat Pas Jug Ano Def. Por.",
    (5, 7): "Lat Pas Ano Jug Def. Por.",
    (5, 8): "Lat Ano Pas Jug Def. Por.",
    (6, 5): "Lat Pas Jug Ano Def. Por.",
    (6, 6): "Lat Pas Jug Ano Def. Por.",
    (6, 7): "Lat Pas Jug Ano Def. Por.",
    (6, 8): "Lat Ano Pas Jug Def. Por.",
    (7, 5): "Lat Jug Pas Ano Def. Por.",
    (7, 6): "Lat Jug Pas Ano Def. Por.",
    (7, 7): "Lat Jug Pas Ano Def. Por.",
    (7, 8): "Lat Jug Ano Pas Def. Por.",
    (8, 5): "Lat Jug Pas Ano Def. Por.",
    (8, 6): "Lat Jug Pas Ano Def. Por.",
    (8, 7): "Lat Jug Pas Ano Def. Por.",
    (8, 8): "Lat Jug Ano Pas Def. Por.",
}


@pytest.mark.parametrize(("par", "esperado"), sorted(REJILLA_DEL_ORDEN.items()))
def test_el_orden_de_la_tercera_y_la_cuarta(par: tuple[int, int], esperado: str) -> None:
    """IMPORTA PARA LA BUSQUEDA, no solo para la pantalla: `transfersearch`
    acepta tres filtros de habilidad, asi que el orden decide CUALES TRES le
    pedimos al mercado. Equivocarlo es pedir otra cosa."""
    jugadas, anotacion = par
    criterios = criterios_de(
        25, perfil(winger=10, passing=7, playmaking=jugadas, scoring=anotacion)
    )
    leido = " ".join(
        ABREVIATURA[c.habilidad] + ("." if c.operador == "<=" else "")
        for c in criterios.habilidades
    )
    assert leido == esperado


# --- La Porteria no compite de igual a igual --------------------------------

#: La frontera bisectada el 2026-10-11 para cada Defensa de 1 a 20, con el
#: resto del perfil a cero: la Porteria minima que convierte al jugador en
#: portero. Hasta Defensa 3 no hay ninguna que valga --hace falta un 4-- y de
#: Defensa 12 en adelante gana con cuatro niveles menos en vez de tres.
FRONTERA_DEL_PORTERO = {
    4: 4,
    5: 4,
    6: 4,
    7: 4,
    8: 5,
    9: 6,
    10: 7,
    11: 8,
    12: 8,
    13: 9,
    14: 10,
    15: 11,
    16: 12,
    17: 13,
    18: 14,
    19: 15,
    20: 16,
}


@pytest.mark.parametrize(("defensa", "porteria"), sorted(FRONTERA_DEL_PORTERO.items()))
def test_la_frontera_entre_portero_y_defensa(defensa: int, porteria: int) -> None:
    """Un nivel menos y es defensa; ese nivel y ya es portero."""
    assert _umbral_de_portero(defensa) == porteria
    assert _tipo(perfil(defending=defensa, keeper=porteria)) == "keeper"
    assert _tipo(perfil(defending=defensa, keeper=porteria - 1)) == "defending"


@pytest.mark.parametrize("defensa", [1, 2, 3])
def test_con_poca_defensa_no_basta_empatarla(defensa: int) -> None:
    """Con Defensa 3 y Porteria 3 sale defensa: el suelo de 4 manda sobre el
    sesgo. Fue el caso que delato que la Porteria tiene suelo propio."""
    assert _tipo(perfil(defending=defensa, keeper=defensa)) == "defending"
    assert _tipo(perfil(defending=defensa, keeper=4)) == "keeper"


#: El empate de la Porteria contra cada una de las otras, medido de uno en uno.
#: La Porteria PIERDE todos menos el de Pases. La primera medicion la puso
#: tercera en el desempate y era falso: lo que parecia desempate era el sesgo
#: contra la Defensa.
EMPATES_CON_LA_PORTERIA = {
    "winger": "winger",
    "scoring": "scoring",
    "playmaking": "playmaking",
    "passing": "keeper",
    "defending": "keeper",
}


@pytest.mark.parametrize(("rival", "gana"), sorted(EMPATES_CON_LA_PORTERIA.items()))
def test_quien_gana_el_empate_a_la_porteria(rival: str, gana: str) -> None:
    assert _tipo(perfil(keeper=10, **{rival: 10})) == gana


#: Las treinta parejas con una habilidad a 16 y otra a 13. Solo una se sale de
#: «manda la mas alta»: la Porteria 13 contra la Defensa 16.
def test_solo_la_porteria_gana_desde_abajo() -> None:
    hs = ["keeper", "defending", "playmaking", "winger", "passing", "scoring"]
    sorpresas = []
    for alta in hs:
        for baja in hs:
            if alta == baja:
                continue
            tipo = _tipo(perfil(**{alta: 16, baja: 13}))
            # Un Pases 16 no hace pasador: manda la mejor de las demas.
            esperado = baja if alta == "passing" else alta
            if tipo != esperado:
                sorpresas.append((alta, baja, tipo))
    assert sorpresas == [("defending", "keeper", "keeper")]


def test_el_sesgo_del_portero_no_lo_mueve_nada_mas() -> None:
    """Con Defensa 16 la frontera sigue en 12 llene lo demas como quiera:
    Pases, Lateral, Jugadas, Anotacion y balon parado no la tocan."""
    for extra in [
        {},
        {"passing": 10},
        {"winger": 14},
        {"playmaking": 15},
        {"scoring": 15},
        {"set_pieces": 20},
    ]:
        assert _tipo(perfil(defending=16, keeper=12, **extra)) == "keeper"
        assert _tipo(perfil(defending=16, keeper=11, **extra)) == "defending"


def test_el_sesgo_se_aplica_a_la_defensa_que_gano_por_reclasificacion() -> None:
    """Con Pases 16 y Defensa 14 el rey de campo es la Defensa, y la frontera
    de la Porteria es la de la Defensa: 10, no la de los Pases."""
    assert _tipo(perfil(passing=16, defending=14, keeper=10)) == "keeper"
    assert _tipo(perfil(passing=16, defending=14, keeper=9)) == "defending"


def test_una_porteria_mas_alta_no_siempre_gana() -> None:
    """Con Lateral 17 y Defensa 16, una Porteria 16 no hace portero: el sesgo
    es contra la Defensa, y la Defensa ya habia perdido el reinado."""
    assert _tipo(perfil(winger=17, defending=16, keeper=16)) == "winger"


# --- Lo que los perfiles plausibles del 2026-10-12 dejaron fijado -----------

#: Sesenta perfiles realistas, generados con semilla fija y preguntados a
#: Hattrick uno a uno. Estos son los que destaparon un fallo del motor; el
#: recuento completo --53/60 la cadena entera, 59/60 los tres filtros-- esta en
#: `CRITERIOS_DEL_COMPARADOR.md` y las medidas en fase-a.txt, FASE R.
PLAUSIBLES = [
    (
        "la cuarta NO abre la segunda: extremo con Jugadas y Defensa a 6",
        19,
        perfil(keeper=4, defending=6, playmaking=6, winger=8, passing=7, scoring=4, set_pieces=5),
        "Ed=19 Lat=8 Pas=7 Jug 5-7 Def 5-7 Ano<=4 Por<=4",
    ),
    (
        "ni con la cuarta a 6 en un delantero",
        21,
        perfil(keeper=4, defending=4, playmaking=6, winger=6, passing=6, scoring=13, set_pieces=12),
        "Ed=21 Ano=13 Pas=6 Lat 5-7 Jug 5-7 Def<=4 Por<=4",
    ),
    (
        "al portero no se le hace criterio del Lateral",
        33,
        perfil(keeper=18, defending=15, playmaking=4, winger=5, passing=1, scoring=1),
        "Ed32-34 Por=18 Def 14-16 BP<=5 Lat<=7 Ano<=5 Jug<=5",
    ),
    (
        "ni abriendo la banda de su Defensa de rebote",
        28,
        perfil(keeper=10, defending=4, playmaking=0, winger=6, passing=1, scoring=6, set_pieces=8),
        "Ed=28 Por=10 Def=4 BP 6-10 Lat<=7 Ano<=7 Jug<=4",
    ),
    (
        "en el extremo el empate de Defensa y Anotacion lo gana ella",
        32,
        perfil(
            keeper=1, defending=11, playmaking=12, winger=15, passing=6, scoring=11, set_pieces=1
        ),
        "Ed31-33 Lat=15 Jug 11-13 Ano>=11 Def 9-14 Pas<=8 Por<=5",
    ),
]


@pytest.mark.parametrize(
    ("descripcion", "edad", "niveles", "esperado"),
    PLAUSIBLES,
    ids=[c[0] for c in PLAUSIBLES],
)
def test_los_perfiles_plausibles(
    descripcion: str, edad: int, niveles: dict[str, int], esperado: str
) -> None:
    assert _pinta(criterios_de(edad, niveles)) == esperado


# --- Al extremo, la Defensa tiene que llegarle a la Anotacion ---------------

#: Bisectado el 2026-10-12 sobre un extremo: con la Anotacion por encima, la
#: Defensa no llega a ser criterio --solo le sube el techo-- hasta que la
#: iguala. Al reves no pasa: con la Defensa arriba, la Anotacion entra siempre.
#: Y no es general: ni el mediocentro ni el defensa lo hacen.
ANOTACION_TAPA_LA_DEFENSA = [
    (18, 12, 11, "Ed24-26 Lat=18 Ano 11-13 Jug<=5 Pas<=5 Def<=13 Por<=5"),
    (18, 12, 12, "Ed24-26 Lat=18 Ano 11-13 Def>=12 Jug<=5 Pas<=5 Por<=5"),
    (18, 9, 8, "Ed24-26 Lat=18 Ano=9 Jug<=5 Pas<=5 Def<=10 Por<=5"),
    (18, 9, 9, "Ed24-26 Lat=18 Ano 8-10 Def 8-11 Jug<=5 Pas<=5 Por<=5"),
    (16, 14, 8, "Ed24-26 Lat=16 Ano 13-15 Jug<=5 Pas<=5 Def<=10 Por<=5"),
]


@pytest.mark.parametrize(("lateral", "anotacion", "defensa", "esperado"), ANOTACION_TAPA_LA_DEFENSA)
def test_la_anotacion_tapa_la_defensa_del_extremo(
    lateral: int, anotacion: int, defensa: int, esperado: str
) -> None:
    criterios = criterios_de(25, perfil(winger=lateral, scoring=anotacion, defending=defensa))
    assert _pinta(criterios) == esperado


#: Con la Defensa arriba la Anotacion entra siempre: cuatro niveles seguidos.
AL_REVES_NO_TAPA = [
    (9, "Ed24-26 Lat=18 Def 11-13 Ano 8-11 Jug<=5 Pas<=5 Por<=5"),
    (10, "Ed24-26 Lat=18 Def 11-13 Ano 9-12 Jug<=5 Pas<=5 Por<=5"),
    (11, "Ed24-26 Lat=18 Def 11-13 Ano>=11 Jug<=5 Pas<=5 Por<=5"),
    (12, "Ed24-26 Lat=18 Ano 11-13 Def>=12 Jug<=5 Pas<=5 Por<=5"),
]


@pytest.mark.parametrize(("anotacion", "esperado"), AL_REVES_NO_TAPA)
def test_la_defensa_no_tapa_a_la_anotacion(anotacion: int, esperado: str) -> None:
    criterios = criterios_de(25, perfil(winger=18, defending=12, scoring=anotacion))
    assert _pinta(criterios) == esperado


def test_al_mediocentro_y_al_defensa_no_les_pasa() -> None:
    """La tapadera es del extremo. Con Jugadas 18 y Anotacion 12, una Defensa 9
    si es criterio; y al defensa su Lateral tambien, con los Pases por encima."""
    medio = criterios_de(25, perfil(playmaking=18, scoring=12, defending=9))
    assert _pinta(medio) == "Ed24-26 Jug=18 Ano 11-13 Def 8-11 Pas<=5 Lat<=5 Por<=5"
    defensa = criterios_de(25, perfil(defending=18, passing=12, winger=9))
    assert _pinta(defensa) == "Ed24-26 Def=18 Pas 11-13 Lat 8-11 Jug<=5 Ano<=5 Por<=5"


# --- A nadie de campo se le compara por Porteria ---------------------------

#: Barrido el 2026-10-12: la Porteria de un defensa nunca llega a ser criterio,
#: solo le sube el techo. La primera medicion la daba como elegible y era
#: falso; hacia que a un defensa con algo de Porteria se le clavara como
#: SEGUNDO criterio, que es el error mas gordo posible aqui porque ese criterio
#: si se le manda a `transfersearch`.
PORTERIA_DEL_DEFENSA = [
    (18, 5, "Ed24-26 Def=18 Pas<=2 Jug<=5 Lat<=5 Ano<=5 Por<=7"),
    (18, 9, "Ed24-26 Def=18 Pas<=2 Jug<=5 Lat<=5 Ano<=5 Por<=11"),
    (18, 13, "Ed24-26 Def=18 Pas<=2 Jug<=5 Lat<=5 Ano<=5 Por<=15"),
    (12, 5, "Ed=25 Def=12 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=6"),
    (12, 7, "Ed=25 Def=12 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=8"),
]


@pytest.mark.parametrize(("defensa", "porteria", "esperado"), PORTERIA_DEL_DEFENSA)
def test_al_defensa_no_se_le_compara_por_porteria(
    defensa: int, porteria: int, esperado: str
) -> None:
    criterios = criterios_de(25, perfil(defending=defensa, keeper=porteria))
    assert _pinta(criterios) == esperado


#: Y tampoco cuando tiene una segunda de verdad por delante: la Porteria 9 se
#: queda en el monton de los techos sea quien sea la segunda.
@pytest.mark.parametrize(
    ("segunda", "esperado"),
    [
        ("passing", "Ed24-26 Def=18 Pas 11-13 Jug<=5 Lat<=5 Ano<=5 Por<=11"),
        ("playmaking", "Ed24-26 Def=18 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=11"),
        ("winger", "Ed24-26 Def=18 Lat 11-13 Pas<=5 Jug<=5 Ano<=5 Por<=11"),
    ],
)
def test_la_porteria_del_defensa_se_queda_en_los_techos(segunda: str, esperado: str) -> None:
    criterios = criterios_de(25, perfil(defending=18, keeper=9, **{segunda: 12}))
    assert _pinta(criterios) == esperado


#: Y de rebote, la Porteria tampoco cuenta para el DIAL del defensa. Si
#: contara, un Defensa 14 con Pases 10 y Porteria 9 llegaria a rareza 27 y se
#: aflojaria; medido, sigue clavando la edad en 25.
DIAL_SIN_PORTERIA = [
    (14, 10, 0, "Ed=25 Def=14 Pas 9-11 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    (14, 10, 9, "Ed=25 Def=14 Pas 9-11 Jug<=4 Lat<=4 Ano<=4 Por<=10"),
    (16, 8, 0, "Ed=25 Def=16 Pas=8 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    (16, 8, 11, "Ed=25 Def=16 Pas=8 Jug<=4 Lat<=4 Ano<=4 Por<=12"),
    (14, 11, 0, "Ed24-26 Def=14 Pas 10-12 Jug<=5 Lat<=5 Ano<=5 Por<=5"),
    (14, 11, 9, "Ed24-26 Def=14 Pas 10-12 Jug<=5 Lat<=5 Ano<=5 Por<=11"),
]


@pytest.mark.parametrize(("defensa", "pases", "porteria", "esperado"), DIAL_SIN_PORTERIA)
def test_la_porteria_no_mueve_el_dial_del_defensa(
    defensa: int, pases: int, porteria: int, esperado: str
) -> None:
    criterios = criterios_de(25, perfil(defending=defensa, passing=pases, keeper=porteria))
    assert _pinta(criterios) == esperado


def test_con_bastante_porteria_el_defensa_pasa_a_portero() -> None:
    """Defensa 14 y Porteria 13: el umbral de la Defensa 14 es 10, asi que a
    los 13 ya es portero y le cambia la plantilla entera."""
    criterios = criterios_de(25, perfil(defending=14, passing=10, keeper=13))
    assert _pinta(criterios) == "Ed24-26 Por=13 Def 13-15 BP<=5 Lat<=5 Ano<=5 Jug<=5"


# --- El liston del dial es por PAREJA, no por tipo -------------------------

#: Las doce fronteras barridas el 2026-10-12 con la primera en 16: la rareza a
#: la que la pareja afloja. La primera medicion usaba una sola segunda por tipo
#: y de ahi salio un liston por tipo, que es falso en cuatro de las doce.
FRONTERAS_DEL_DIAL = {
    ("defending", "passing"): 25,
    ("defending", "playmaking"): 25,
    ("defending", "winger"): 25,
    ("playmaking", "passing"): 27,
    ("playmaking", "defending"): 26,
    ("playmaking", "winger"): 25,
    ("playmaking", "scoring"): 25,
    ("winger", "passing"): 27,
    ("scoring", "passing"): 27,
    ("scoring", "playmaking"): 27,
    ("scoring", "winger"): 25,
    ("keeper", "defending"): 21,
}


@pytest.mark.parametrize(
    ("pareja", "frontera"),
    sorted(FRONTERAS_DEL_DIAL.items()),
    ids=[f"{a}+{b}" for a, b in sorted(FRONTERAS_DEL_DIAL)],
)
def test_la_frontera_del_dial_por_pareja(pareja: tuple[str, str], frontera: int) -> None:
    """Justo en la frontera afloja, y un nivel por debajo no."""
    dominante, segunda = pareja
    segundo_nivel = frontera - 16
    assert es_holgado(perfil(**{dominante: 16, segunda: segundo_nivel}), None, 25) is True
    assert es_holgado(perfil(**{dominante: 16, segunda: segundo_nivel - 1}), None, 25) is False


#: Y una habilidad sola afloja desde 17, no desde 16. Barrido de 13 a 18 en
#: Anotacion, Defensa y Porteria: los tres saltan igual, en 17.
@pytest.mark.parametrize("habilidad", ["scoring", "defending", "keeper"])
def test_una_sola_habilidad_afloja_en_17(habilidad: str) -> None:
    assert es_holgado(perfil(**{habilidad: 16}), None, 25) is False
    assert es_holgado(perfil(**{habilidad: 17}), None, 25) is True


# --- El Lateral del mediocentro pide mas que los demas ---------------------


#: Unas noventa celdas del 2026-10-12. Entra con 7, o con 5 si la Anotacion
#: llega a 5 y la Defensa no pasa de 4 --que son justo las fronteras de SER
#: criterio--. Es la lectura de mediocentro OFENSIVO.
def _lateral_es_criterio(niveles: dict[str, int]) -> bool:
    for c in criterios_de(25, niveles).habilidades:
        if c.habilidad == "winger":
            return c.operador != "<="
    return False


@pytest.mark.parametrize("dominante", [12, 14, 16, 18, 20])
@pytest.mark.parametrize("lateral", [4, 5, 6, 7, 8, 9])
def test_el_lateral_del_medio_sin_ayuda_pide_siete(dominante: int, lateral: int) -> None:
    """Cinco filas identicas: el nivel de la dominante no lo mueve."""
    niveles = perfil(playmaking=dominante, passing=9, winger=lateral)
    assert _lateral_es_criterio(niveles) is (lateral >= 7)


@pytest.mark.parametrize("lateral", [4, 5, 6, 7, 8])
def test_con_defensa_al_lado_sigue_pidiendo_siete(lateral: int) -> None:
    niveles = perfil(playmaking=16, defending=10, winger=lateral)
    assert _lateral_es_criterio(niveles) is (lateral >= 7)


@pytest.mark.parametrize("lateral", [4, 5, 6, 7, 8])
def test_con_anotacion_al_lado_le_basta_cinco(lateral: int) -> None:
    niveles = perfil(playmaking=16, scoring=10, winger=lateral)
    assert _lateral_es_criterio(niveles) is (lateral >= 5)


@pytest.mark.parametrize("anotacion", [4, 5, 6, 7, 8, 9])
def test_la_frontera_de_la_anotacion_que_le_abre_el_lateral(anotacion: int) -> None:
    niveles = perfil(playmaking=16, winger=5, scoring=anotacion)
    assert _lateral_es_criterio(niveles) is (anotacion >= 5)


@pytest.mark.parametrize("defensa", [4, 5, 6, 7, 8, 9])
@pytest.mark.parametrize("anotacion", [10, 14])
def test_la_defensa_le_vuelve_a_cerrar_el_lateral(defensa: int, anotacion: int) -> None:
    niveles = perfil(playmaking=16, winger=5, scoring=anotacion, defending=defensa)
    assert _lateral_es_criterio(niveles) is (defensa <= 4)


#: Y las cadenas enteras de la rejilla, que es donde se ve que no es el dial:
#: los dos primeros son holgados --topes de 5, bandas de [v-1, v+2]-- y uno le
#: pone tope al Lateral y el otro criterio.
REJILLA_DEL_LATERAL = [
    (
        perfil(playmaking=16, defending=10, winger=5),
        "Ed24-26 Jug=16 Def 9-11 Pas<=5 Lat<=7 Ano<=5 Por<=5",
    ),
    (
        perfil(playmaking=16, defending=10, winger=7),
        "Ed24-26 Jug=16 Def 9-11 Lat 6-9 Pas<=5 Ano<=5 Por<=5",
    ),
    (
        perfil(playmaking=16, scoring=10, winger=5),
        "Ed24-26 Jug=16 Ano 9-11 Lat 4-7 Pas<=5 Def<=5 Por<=5",
    ),
    (
        perfil(playmaking=16, passing=10, winger=5),
        "Ed=25 Jug=16 Pas 9-11 Def<=4 Lat<=6 Ano<=4 Por<=4",
    ),
]


@pytest.mark.parametrize(("niveles", "esperado"), REJILLA_DEL_LATERAL)
def test_la_rejilla_del_lateral_entera(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, niveles)) == esperado


# --- La Anotacion necesita cinco; a las demas les basta tres ---------------

#: Medido el 2026-10-12 poniendole una sola companera a la dominante. Es de la
#: habilidad y no del tipo: pasa igual en el extremo y en el mediocentro.
ENTRA_CON_TRES = [
    (perfil(winger=16, defending=3), "Ed=25 Lat=16 Def=3 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (perfil(winger=16, defending=4), "Ed=25 Lat=16 Def=4 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (perfil(winger=16, playmaking=3), "Ed=25 Lat=16 Jug=3 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (perfil(winger=16, passing=3), "Ed=25 Lat=16 Pas=3 Jug<=4 Def<=4 Ano<=4 Por<=4"),
    (perfil(scoring=16, winger=4), "Ed=25 Ano=16 Lat=4 Pas<=4 Jug<=4 Def<=4 Por<=4"),
    (perfil(scoring=16, playmaking=4), "Ed=25 Ano=16 Jug=4 Pas<=4 Lat<=4 Def<=4 Por<=4"),
    (perfil(defending=16, passing=4), "Ed=25 Def=16 Pas=4 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    (perfil(defending=16, playmaking=4), "Ed=25 Def=16 Jug=4 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize(("niveles", "esperado"), ENTRA_CON_TRES)
def test_las_demas_entran_con_tres(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, niveles)) == esperado


ANOTACION_PIDE_CINCO = [
    (perfil(winger=16, scoring=3), "Ed=25 Lat=16 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (perfil(winger=16, scoring=4), "Ed=25 Lat=16 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (perfil(winger=16, scoring=5), "Ed=25 Lat=16 Ano=5 Jug<=4 Pas<=4 Def<=4 Por<=4"),
    (perfil(playmaking=16, scoring=4), "Ed=25 Jug=16 Pas<=2 Def<=4 Lat<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize(("niveles", "esperado"), ANOTACION_PIDE_CINCO)
def test_la_anotacion_pide_cinco(niveles: dict[str, int], esperado: str) -> None:
    """Con 3 y con 4 recibe tope, con 5 ya es criterio. Y cuando no entra, el
    segundo puesto se lo queda otra --de ahi el tope de 2 en Jugadas."""
    assert _pinta(criterios_de(25, niveles)) == esperado


def test_una_anotacion_que_no_entra_no_tapa_a_la_defensa() -> None:
    """La tapadera del extremo solo muerde si la Anotacion es criterio: con
    Lateral 16, Defensa 3 y Anotacion 4, la Defensa 3 si sale."""
    for anotacion in (2, 4):
        criterios = criterios_de(25, perfil(winger=16, defending=3, scoring=anotacion))
        assert _pinta(criterios) == "Ed=25 Lat=16 Def=3 Jug<=4 Pas<=4 Ano<=4 Por<=4"


# --- El mediocentro tambien le da a la Anotacion el peso de la Defensa -----

#: Estaba medido desde el 2026-10-11 y se habia quedado sin escribir. Estos son
#: los 23 ordenes medidos del mediocentro; el que lo destapo es el de Lateral 5
#: y Anotacion 5, que lista la Anotacion segunda.
ORDENES_DEL_MEDIOCENTRO = [
    (perfil(playmaking=12, passing=7, defending=6), "Jug,Pas,Def"),
    (perfil(playmaking=12, passing=7, defending=8), "Jug,Def,Pas"),
    (perfil(playmaking=12, defending=7, winger=7), "Jug,Def,Lat"),
    (perfil(playmaking=12, defending=7, winger=8), "Jug,Lat,Def"),
    (perfil(playmaking=12, winger=7, scoring=6), "Jug,Lat,Ano"),
    (perfil(playmaking=12, winger=7, scoring=7), "Jug,Ano,Lat"),
    (perfil(playmaking=12, defending=7, scoring=7), "Jug,Def,Ano"),
    (perfil(playmaking=12, defending=7, scoring=8), "Jug,Ano,Def"),
    (perfil(playmaking=12, passing=7, scoring=7), "Jug,Pas,Ano"),
    (perfil(playmaking=12, passing=7, scoring=8), "Jug,Ano,Pas"),
    (perfil(playmaking=16, passing=10, scoring=10), "Jug,Pas,Ano"),
    (perfil(playmaking=16, passing=10, scoring=11), "Jug,Ano,Pas"),
    (perfil(playmaking=16, passing=10, winger=11), "Jug,Pas,Lat"),
    (perfil(playmaking=16, passing=10, winger=12), "Jug,Lat,Pas"),
    (perfil(playmaking=16, defending=10, scoring=10), "Jug,Def,Ano"),
    (perfil(playmaking=16, defending=10, scoring=11), "Jug,Ano,Def"),
    (perfil(playmaking=16, passing=9, defending=8, scoring=7), "Jug,Pas,Def,Ano"),
    (perfil(playmaking=16, passing=7, defending=8, scoring=9), "Jug,Ano,Def,Pas"),
    (perfil(playmaking=16, passing=8, defending=9, scoring=7), "Jug,Def,Pas,Ano"),
    (perfil(playmaking=16, passing=9, defending=9, scoring=9), "Jug,Pas,Def,Ano"),
    (perfil(playmaking=16, winger=5, scoring=5, defending=4), "Jug,Ano,Lat"),
    (perfil(playmaking=18, scoring=12, defending=9), "Jug,Ano,Def"),
    (perfil(playmaking=18, defending=12, scoring=12), "Jug,Def,Ano"),
]


@pytest.mark.parametrize(("niveles", "esperado"), ORDENES_DEL_MEDIOCENTRO)
def test_el_orden_del_mediocentro(niveles: dict[str, int], esperado: str) -> None:
    criterios = criterios_de(25, niveles)
    leido = ",".join(ABREVIATURA[c.habilidad] for c in criterios.habilidades if c.operador != "<=")
    assert leido == esperado


#: Y el inventario de entradas queda CERRADO: al defensa y al delantero se les
#: barrio igual que al mediocentro y no tienen nada propio. 3 de segunda y 5 de
#: tercera, la regla general. Son confirmaciones, no reglas nuevas, y estan aqui
#: para que nadie vuelva a gastar las consultas.
SIN_ENTRADA_PROPIA = [
    ("defensa, Lateral de segunda", perfil(defending=16), "winger", 3),
    ("defensa, Lateral de tercera con Pases", perfil(defending=16, passing=10), "winger", 5),
    ("defensa, Lateral de tercera con Jugadas", perfil(defending=16, playmaking=10), "winger", 5),
    ("delantero, Jugadas de segunda", perfil(scoring=16), "playmaking", 3),
    ("delantero, Jugadas de tercera con Pases", perfil(scoring=16, passing=10), "playmaking", 5),
    ("delantero, Jugadas de tercera con Lateral", perfil(scoring=16, winger=10), "playmaking", 5),
]


@pytest.mark.parametrize(
    ("descripcion", "base", "habilidad", "entrada"),
    SIN_ENTRADA_PROPIA,
    ids=[c[0] for c in SIN_ENTRADA_PROPIA],
)
def test_el_defensa_y_el_delantero_no_tienen_entrada_propia(
    descripcion: str, base: dict[str, int], habilidad: str, entrada: int
) -> None:
    for nivel in range(3, 9):
        niveles = {**base, habilidad: nivel}
        criterios = criterios_de(25, niveles)
        es_criterio = any(
            c.habilidad == habilidad and c.operador != "<=" for c in criterios.habilidades
        )
        assert es_criterio is (nivel >= entrada), f"{descripcion} con {nivel}"


# --- Los dos que arreglo el banco, sin gastar una consulta -----------------


#: Encontrados el 2026-10-12 con `docs/reference/sondeo-comparador/banco.py`,
#: puntuando candidatos contra todo lo ya medido cuando Hattrick ya devolvia
#: paginas vacias. En los dos casos mi analisis a mano decia lo contrario de lo
#: que dijo el banco, asi que van fijados con su perfil entero.
def test_el_corte_del_orden_va_por_plantilla() -> None:
    """Mediocentro con Pases, Defensa, Lateral y Anotacion los cuatro a 11:
    Hattrick se queda con la Defensa y el LATERAL y deja fuera la Anotacion.
    Con los pesos medidos en el corte se quedaba la Anotacion."""
    criterios = criterios_de(
        17,
        perfil(
            playmaking=13,
            passing=11,
            defending=11,
            winger=11,
            scoring=11,
            set_pieces=11,
            keeper=3,
        ),
    )
    assert _pinta(criterios) == "Ed=17 Jug=13 Pas 10-12 Def>=11 Lat 9-13 Ano<=12 Por<=4"


def test_la_banda_se_corta_si_la_segunda_supera_a_la_primera() -> None:
    """Extremo de Lateral 6 con Pases 7: la banda de la tercera se corta en 6.
    Con la segunda IGUALANDO a la primera no se corta --Lat9 Jug9 Pas9 Def9 da
    «Pases 8-10»--, asi que la condicion no es de adorno."""
    criterios = criterios_de(
        17,
        perfil(
            winger=6,
            passing=7,
            playmaking=6,
            defending=6,
            scoring=6,
            set_pieces=6,
            keeper=3,
        ),
    )
    assert _pinta(criterios) == "Ed=17 Lat=6 Pas=7 Jug 5-6 Def 5-6 Ano<=7 Por<=4"


def test_la_regla_del_lateral_no_se_aplica_a_un_medio_plano() -> None:
    """La rejilla del Lateral se midio con la dominante entre 12 y 20. Con un
    mediocentro plano --Jugadas 7 y las demas a 6-- el Lateral no es periferico
    sino codominante, y SI es criterio. Descansa en un solo caso."""
    criterios = criterios_de(
        31,
        perfil(
            playmaking=7,
            passing=6,
            defending=6,
            winger=6,
            scoring=6,
            set_pieces=6,
            keeper=3,
        ),
    )
    assert _pinta(criterios) == "Ed=31 Jug=7 Pas=6 Def 5-7 Lat 5-7 Ano<=7 Por<=4"


def test_la_cola_va_en_el_orden_del_corte_y_no_de_la_plantilla() -> None:
    """Mediocentro de Jugadas 10 y Porteria 9: Hattrick lista el Lateral 4
    antes que la Defensa 2, y el orden de plantilla los daba al reves. La cola
    es lo que sobra de la misma ordenacion, no una lista aparte."""
    criterios = criterios_de(
        31,
        perfil(
            playmaking=10,
            keeper=9,
            passing=8,
            scoring=5,
            winger=4,
            defending=2,
            set_pieces=5,
        ),
    )
    assert _pinta(criterios) == "Ed=31 Jug=10 Pas=8 Ano 4-6 Lat<=4 Def<=4 Por<=10"


def test_con_la_primera_en_cinco_el_tercero_no_llega_a_criterio() -> None:
    """Pasador reclasificado de Lateral 5, Pases 13 y Defensa 5: la Defensa
    saca TECHO y no banda, y el techo sale 5 --el corte en la primera--.

    Descansa en un caso. Lo que lo separaria de verdad de la regla mas amplia
    es medir la misma forma con la primera en 6: Lat6 Pas13 Def6."""
    criterios = criterios_de(
        27, perfil(winger=5, passing=13, defending=5, keeper=3, set_pieces=3, scoring=1)
    )
    assert _pinta(criterios) == "Ed=27 Lat=5 Pas 12-14 Def<=5 Jug<=4 Ano<=4 Por<=4"


# --- La invariante mas fuerte: el jugador cumple sus propios criterios -----


#: POR QUE IMPORTA. Los criterios describen jugadores PARECIDOS al nuestro, asi
#: que el nuestro tiene que entrar en todos: si una banda no contiene su propio
#: nivel, o la ventana de edad no contiene su edad, en produccion sale como una
#: busqueda que no encontraria ni a su gemelo.
#:
#: Barrido el 2026-10-12 sobre 204.116 perfiles --aleatorios de 0 a 20 en las
#: siete habilidades, mas todos los planos y casi planos de cada nivel y cada
#: edad de borde-- sin una sola violacion. Aqui se deja una muestra que corre
#: rapido; el barrido entero esta en la nota de FASE AB de fase-a.txt.
def test_el_jugador_cumple_sus_propios_criterios() -> None:
    import random

    r = random.Random(7)
    habilidades = [
        "keeper",
        "defending",
        "playmaking",
        "winger",
        "passing",
        "scoring",
        "set_pieces",
    ]
    for _ in range(3000):
        edad = r.randint(17, 33)
        niveles = {h: r.randint(0, 20) for h in habilidades}
        criterios = criterios_de(edad, dict(niveles))
        assert criterios.edad_minima <= edad <= criterios.edad_maxima, (edad, niveles)
        for c in criterios.habilidades:
            nivel = max(0, niveles.get(c.habilidad, 0))
            assert c.admite(nivel), (edad, niveles, c)


@pytest.mark.parametrize("nivel", list(range(0, 21)))
@pytest.mark.parametrize("edad", [17, 21, 22, 31, 32, 33])
def test_los_perfiles_planos_tambien(nivel: int, edad: int) -> None:
    """Los planos son donde se juntan todos los empates, que es donde el orden
    y los operadores se pisan. Si la invariante aguanta ahi, aguanta."""
    habilidades = [
        "keeper",
        "defending",
        "playmaking",
        "winger",
        "passing",
        "scoring",
        "set_pieces",
    ]
    for quien in habilidades:
        for extra in range(0, 4):
            niveles = dict.fromkeys(habilidades, nivel)
            niveles[quien] = min(20, nivel + extra)
            criterios = criterios_de(edad, niveles)
            assert criterios.edad_minima <= edad <= criterios.edad_maxima
            for c in criterios.habilidades:
                assert c.admite(max(0, niveles.get(c.habilidad, 0))), (niveles, c)


#: LA PRIMERA DEBIL Y LA TERCERA, sondeo del 2026-10-12 con Pases 13 fijo como
#: segunda --siempre por encima de la primera-- y el Lateral y la Defensa
#: barridos. (lateral, defensa, lo que contestó Hattrick)
#:
#: Lo que enseña, de abajo arriba: hasta 4 la tercera no entra y cae al montón;
#: con la primera en 5 y la tercera igualándola, la tercera recibe TECHO; con
#: las dos en 6, BANDA cortada en la primera; y de 7 en adelante la banda ya no
#: se corta. Con la primera en 5 y la tercera en 6 se reordenan los puestos: la
#: Defensa pasa a ser primera y el Lateral tercero.
PRIMERA_QUE_COMPRIME_AL_TERCERO: list[tuple[int, int, str]] = [
    (3, 3, "Ed=25 Lat=3 Pas 12-14 Def<=4 Jug<=4 Ano<=4 Por<=4"),
    (4, 4, "Ed=25 Lat=4 Pas 12-14 Def<=4 Jug<=4 Ano<=4 Por<=4"),
    (5, 4, "Ed=25 Lat=5 Pas 12-14 Def<=4 Jug<=4 Ano<=4 Por<=4"),
    (5, 5, "Ed=25 Lat=5 Pas 12-14 Def<=5 Jug<=4 Ano<=4 Por<=4"),
    (5, 6, "Ed=25 Def=6 Pas 12-14 Lat 4-6 Jug<=4 Ano<=4 Por<=4"),
    (6, 5, "Ed=25 Lat=6 Pas 12-14 Def 4-6 Jug<=4 Ano<=4 Por<=4"),
    (6, 6, "Ed=25 Lat=6 Pas 12-14 Def 5-6 Jug<=4 Ano<=4 Por<=4"),
    (7, 7, "Ed=25 Lat=7 Pas 12-14 Def 6-8 Jug<=4 Ano<=4 Por<=4"),
    (8, 8, "Ed=25 Lat=8 Pas 12-14 Def 7-9 Jug<=4 Ano<=4 Por<=4"),
    (9, 9, "Ed=25 Lat=9 Pas 12-14 Def 8-10 Jug<=4 Ano<=4 Por<=4"),
    (10, 10, "Ed24-26 Lat=10 Pas 12-14 Def 9-12 Jug<=5 Ano<=5 Por<=5"),
]


@pytest.mark.parametrize("lateral,defensa,esperado", PRIMERA_QUE_COMPRIME_AL_TERCERO)
def test_la_primera_debil_comprime_al_tercero(lateral: int, defensa: int, esperado: str) -> None:
    niveles = perfil(winger=lateral, defending=defensa, passing=13)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: Y LA COMPRESION NO ES COSA DEL HUECO. Mismo Lateral 6 y Defensa 6, moviendo
#: la segunda: la Defensa sale «5-6» con la segunda en 8, en 13 y en 20, y con
#: la segunda POR DEBAJO (5) la Defensa asciende a segunda y se clava.
#: (pases, lo que contestó Hattrick)
LA_SEGUNDA_NO_MUEVE_LA_COMPRESION: list[tuple[int, str]] = [
    (5, "Ed=25 Lat=6 Def=6 Pas 4-6 Jug<=4 Ano<=4 Por<=4"),
    (8, "Ed=25 Lat=6 Pas=8 Def 5-6 Jug<=4 Ano<=4 Por<=4"),
    (20, "Ed=25 Lat=6 Pas 19-21 Def 5-6 Jug<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("pases,esperado", LA_SEGUNDA_NO_MUEVE_LA_COMPRESION)
def test_la_segunda_no_mueve_la_compresion(pases: int, esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(winger=6, defending=6, passing=pases))) == esperado


#: EL EMPATE DE LA SEGUNDA CON LA PRIMERA, barrido el 2026-10-12 sin tercera
#: que estorbe --Lateral y Defensa al mismo nivel y nada más--. Clavada en 6 y
#: en 7, banda en 8 y en 9: la frontera son los OCHO, y el caso que sostenía
#: antes la regla --el (8,8,6)-- cae justo encima y por eso no la enseñaba.
#: (nivel de las dos, lo que contestó Hattrick)
EMPATE_DE_LA_SEGUNDA: list[tuple[int, str]] = [
    (6, "Ed=25 Lat=6 Def=6 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (7, "Ed=25 Lat=7 Def=7 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (8, "Ed=25 Lat=8 Def 7-9 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (9, "Ed=25 Lat=9 Def 8-10 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("nivel,esperado", EMPATE_DE_LA_SEGUNDA)
def test_el_empate_abre_la_segunda_desde_ocho(nivel: int, esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(winger=nivel, defending=nivel))) == esperado


#: UN 17 QUE NO ES LA PRIMERA NO AFLOJA NADA. Los tres primeros llevan un 17 o
#: más y salen AJUSTADOS --edad clavada, techos en 4--; el cuarto y el quinto
#: son el contraste que sí afloja, y lo hace por rareza, no por el 17.
#: (perfil, lo que contestó Hattrick)
EL_DIECISIETE_QUE_NO_AFLOJA: list[tuple[dict[str, int], str]] = [
    (
        perfil(winger=5, defending=5, passing=18),
        "Ed=25 Lat=5 Pas 17-19 Def<=5 Jug<=4 Ano<=4 Por<=4",
    ),
    (
        perfil(winger=6, passing=17),
        "Ed=25 Lat=6 Pas 16-18 Jug<=4 Def<=4 Ano<=4 Por<=4",
    ),
    (
        perfil(winger=6, defending=6, passing=20),
        "Ed=25 Lat=6 Pas 19-21 Def 5-6 Jug<=4 Ano<=4 Por<=4",
    ),
    (
        perfil(winger=7, defending=7, passing=20),
        "Ed24-26 Lat=7 Pas 19-21 Def 6-9 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        perfil(winger=12, defending=12, passing=20),
        "Ed24-26 Lat=12 Pas 19-21 Def>=12 Jug<=5 Ano<=5 Por<=5",
    ),
]


@pytest.mark.parametrize("niveles,esperado", EL_DIECISIETE_QUE_NO_AFLOJA)
def test_el_diecisiete_que_no_es_la_primera_no_afloja(
    niveles: dict[str, int], esperado: str
) -> None:
    assert _pinta(criterios_de(25, dict(niveles))) == esperado


#: LA CUARTA ABRE LA SEGUNDA, SI LA SEGUNDA ES ALTA. Lo decía la fuente de 2009
#: --«The same happen if the third skill is high or if the third and fourth
#: skills are quite high and secondary is high»-- y estuvo dos días dado por
#: refutado porque los dos barridos que lo buscaban tenían la segunda en 7,
#: justo por debajo de la frontera.
#:
#: Rejilla del 2026-10-12. Extremo con el Lateral de primera, los Pases de
#: segunda, las Jugadas de tercera y la Defensa de cuarta.
#: (lateral, pases, jugadas, defensa, lo que contestó Hattrick)
LA_CUARTA_ABRE_AL_SEGUNDO: list[tuple[int, int, int, int, str]] = [
    # la cuarta en 0 y en 4 no abre; en 5 y en 6 sí
    (16, 8, 5, 0, "Ed=25 Lat=16 Pas=8 Jug 4-6 Def<=4 Ano<=4 Por<=4"),
    (16, 8, 5, 4, "Ed=25 Lat=16 Pas=8 Jug 4-6 Def<=4 Ano<=4 Por<=4"),
    (16, 8, 5, 5, "Ed=25 Lat=16 Pas 7-9 Jug 4-6 Def 4-6 Ano<=4 Por<=4"),
    (16, 8, 5, 6, "Ed=25 Lat=16 Pas 7-9 Jug 4-6 Def 5-7 Ano<=4 Por<=4"),
    (16, 8, 6, 0, "Ed=25 Lat=16 Pas=8 Jug 5-7 Def<=4 Ano<=4 Por<=4"),
    (16, 8, 6, 4, "Ed=25 Lat=16 Pas=8 Jug 5-7 Def<=4 Ano<=4 Por<=4"),
    (16, 8, 6, 5, "Ed=25 Lat=16 Pas 7-9 Jug 5-7 Def 4-6 Ano<=4 Por<=4"),
    (16, 8, 6, 6, "Ed=25 Lat=16 Pas 7-9 Jug 5-7 Def 5-7 Ano<=4 Por<=4"),
    (16, 9, 5, 0, "Ed=25 Lat=16 Pas=9 Jug 4-6 Def<=4 Ano<=4 Por<=4"),
    (16, 9, 5, 4, "Ed=25 Lat=16 Pas=9 Jug 4-6 Def<=4 Ano<=4 Por<=4"),
    (16, 9, 5, 5, "Ed=25 Lat=16 Pas 8-10 Jug 4-6 Def 4-6 Ano<=4 Por<=4"),
    (16, 9, 5, 6, "Ed=25 Lat=16 Pas 8-10 Jug 4-6 Def 5-7 Ano<=4 Por<=4"),
    (16, 9, 6, 0, "Ed=25 Lat=16 Pas=9 Jug 5-7 Def<=4 Ano<=4 Por<=4"),
    (16, 9, 6, 4, "Ed=25 Lat=16 Pas=9 Jug 5-7 Def<=4 Ano<=4 Por<=4"),
    (16, 9, 6, 5, "Ed=25 Lat=16 Pas 8-10 Jug 5-7 Def 4-6 Ano<=4 Por<=4"),
    (16, 9, 6, 6, "Ed24-26 Lat=16 Pas 8-10 Jug 5-8 Def 5-8 Ano<=5 Por<=5"),
    # ...y con la segunda en 6 y en 7 no abre ni con la cuarta en 6
    (16, 7, 5, 5, "Ed=25 Lat=16 Pas=7 Jug 4-6 Def 4-6 Ano<=4 Por<=4"),
    (16, 7, 6, 6, "Ed=25 Lat=16 Pas=7 Jug 5-7 Def 5-7 Ano<=4 Por<=4"),
    (16, 6, 5, 5, "Ed=25 Lat=16 Pas=6 Jug 4-6 Def 4-6 Ano<=4 Por<=4"),
    # no depende de la primera: 12, 16 y 20 abren igual
    (12, 8, 5, 5, "Ed=25 Lat=12 Pas 7-9 Jug 4-6 Def 4-6 Ano<=4 Por<=4"),
    (20, 8, 5, 5, "Ed24-26 Lat=20 Pas 7-9 Jug 4-7 Def 4-7 Ano<=5 Por<=5"),
    # control: la segunda en 10 abre ella sola, sin cuarta
    (16, 10, 5, 0, "Ed=25 Lat=16 Pas 9-11 Jug 4-6 Def<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("lateral,pases,jugadas,defensa,esperado", LA_CUARTA_ABRE_AL_SEGUNDO)
def test_la_cuarta_abre_al_segundo(
    lateral: int, pases: int, jugadas: int, defensa: int, esperado: str
) -> None:
    niveles = perfil(winger=lateral, passing=pases, playmaking=jugadas, defending=defensa)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: LAS DOS LISTAS INICIALES DEL EXTREMO. El 2026-10-12, con la fuente de 2009
#: delante --«the list of skills is sorted by the initial order having
#: importance unless the skills are higher then the skill before them in the
#: initial list by more then the difference in the initial skills»-- se
#: entendió que el mecanismo ES un orden total por `nivel − importancia`, y que
#: lo que el texto no dice es CUÁNTAS listas iniciales hay.
#:
#: Un extremo con Pases, Defensa y Anotación los tres en el conjunto usa otra
#: lista, y con eso la familia de FASE Q --que llevaba dos días «descartando
#: cualquier orden por clave»-- sale entera.
#: (defensa, el orden que contestó Hattrick)
GIRO_DEL_EXTREMO_CON_DEFENSA: list[tuple[int, int, str]] = [
    # Lateral 16, Pases 9 y Anotación 9 fijas, la Defensa barrida.
    (9, 4, "Lat Pas Ano"),
    (9, 5, "Lat Pas Ano"),
    (9, 6, "Lat Pas Ano"),
    (9, 7, "Lat Pas Ano"),
    (9, 8, "Lat Pas Ano"),
    (9, 9, "Lat Ano Pas Def"),
    (9, 10, "Lat Ano Def Pas"),
    (9, 11, "Lat Def Ano Pas"),
    # Y LA PREDICCIÓN: con Pases 7 y Anotación 7 el giro no cae en 9 --no es un
    # nivel-- sino en 7, que es donde la Defensa entra en el conjunto.
    (7, 4, "Lat Pas Ano"),
    (7, 5, "Lat Pas Ano"),
    (7, 6, "Lat Pas Ano"),
    (7, 7, "Lat Ano Pas Def"),
    (7, 8, "Lat Ano Def Pas"),
    (7, 9, "Lat Def Ano Pas"),
]


@pytest.mark.parametrize("par,defensa,esperado", GIRO_DEL_EXTREMO_CON_DEFENSA)
def test_el_extremo_con_defensa_usa_otra_lista(par: int, defensa: int, esperado: str) -> None:
    niveles = perfil(winger=16, passing=par, scoring=par, defending=defensa)
    orden = _puestos(niveles, _tipo(niveles))
    assert " ".join(ABREVIATURA[h] for h in orden[: len(esperado.split())]) == esperado


#: Y LOS QUINCE SUBCONJUNTOS DE FASE Q, que son la prueba de verdad: un extremo
#: de Lateral 16 con las demás a 9. La fila de `Pas,Ano` y la de `Pas,Def,Ano`
#: ordenan la misma pareja al revés, y eso era lo que parecía imposible.
#: (habilidades a 9, el orden que contestó Hattrick)
QUINCE_SUBCONJUNTOS_DEL_EXTREMO: list[tuple[tuple[str, ...], str]] = [
    (("playmaking",), "Lat Jug"),
    (("passing",), "Lat Pas"),
    (("defending",), "Lat Def"),
    (("scoring",), "Lat Ano"),
    (("playmaking", "passing"), "Lat Jug Pas"),
    (("playmaking", "defending"), "Lat Jug Def"),
    (("playmaking", "scoring"), "Lat Jug Ano"),
    (("passing", "defending"), "Lat Pas Def"),
    (("passing", "scoring"), "Lat Pas Ano"),
    (("defending", "scoring"), "Lat Ano Def"),
    (("playmaking", "passing", "defending"), "Lat Jug Pas Def"),
    (("playmaking", "passing", "scoring"), "Lat Jug Pas Ano"),
    (("playmaking", "defending", "scoring"), "Lat Jug Ano Def"),
    (("passing", "defending", "scoring"), "Lat Ano Pas Def"),
    (("playmaking", "passing", "defending", "scoring"), "Lat Jug Pas Def"),
]


@pytest.mark.parametrize("cuales,esperado", QUINCE_SUBCONJUNTOS_DEL_EXTREMO)
def test_los_quince_subconjuntos_de_fase_q(cuales: tuple[str, ...], esperado: str) -> None:
    niveles = perfil(winger=16, **{c: 9 for c in cuales})
    orden = _puestos(niveles, _tipo(niveles))
    assert " ".join(ABREVIATURA[h] for h in orden[: len(esperado.split())]) == esperado


#: LA ENTRADA DEL CUARTO, medida y todavía sin regla. Extremo de Lateral 16 con
#: la Defensa en 9. Lo que el motor SÍ reproduce de estas ocho celdas; las tres
#: que no están en `PENDIENTES` del banco, con su medida.
#: (pases, anotacion, lo que contestó Hattrick)
ENTRADA_DEL_CUARTO: list[tuple[int, int, str]] = [
    (8, 8, "Ed24-26 Lat=16 Ano 7-9 Def 8-11 Pas 6-11 Jug<=5 Por<=5"),
    (9, 8, "Ed24-26 Lat=16 Pas 8-10 Ano 7-10 Def 7-12 Jug<=5 Por<=5"),
    (8, 5, "Ed24-26 Lat=16 Def 8-10 Pas 7-10 Ano 4-7 Jug<=5 Por<=5"),
    (8, 6, "Ed24-26 Lat=16 Def 8-10 Pas 7-10 Ano 5-8 Jug<=5 Por<=5"),
    (8, 7, "Ed24-26 Lat=16 Def 8-10 Pas 7-10 Ano 6-9 Jug<=5 Por<=5"),
]


@pytest.mark.parametrize("pases,anotacion,esperado", ENTRADA_DEL_CUARTO)
def test_la_entrada_del_cuarto(pases: int, anotacion: int, esperado: str) -> None:
    niveles = perfil(winger=16, defending=9, passing=pases, scoring=anotacion)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: LAS DOS LISTAS DEL MEDIOCENTRO. Igual que el extremo, pero al contrario: con
#: Defensa de verdad la Anotación BAJA en vez de subir, que es lo que cabe
#: esperar de un mediocentro defensivo. Umbral medido: Defensa >= Anotación − 3,
#: con el suelo de la entrada.
#:
#: Barridos del 2026-10-12, con la frontera a los dos lados en cuatro de ellos.
#: Aquí están los que el motor reproduce; los que no, en `PENDIENTES` del banco.
#: (habilidades sobre Jugadas 16, lo que contestó Hattrick)
LAS_DOS_LISTAS_DEL_MEDIOCENTRO: list[tuple[dict[str, int], str]] = [
    # «Defensa entre insuficiente y bueno» = [5,7], no [5,8]: bueno es 7 y
    # excelente es 8. Lo transcribi mal el 2026-10-12 y se paso dos horas en
    # PENDIENTES del banco como si el motor fallara. El motor daba [5,7].
    (dict(winger=8, scoring=8, defending=6), "Ed=25 Jug=16 Lat=8 Def 5-7 Pas<=4 Ano<=9 Por<=4"),
    (
        dict(passing=9, scoring=10, defending=6),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Def 5-8 Lat<=5 Por<=5",
    ),
    (
        dict(passing=9, scoring=10, defending=7),
        "Ed24-26 Jug=16 Pas 8-10 Ano 9-12 Def 6-9 Lat<=5 Por<=5",
    ),
    (
        dict(passing=9, scoring=10, defending=9),
        "Ed24-26 Jug=16 Pas 8-10 Ano 9-12 Def 7-12 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=6),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Def 5-8 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=7),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Def 6-9 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=8),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Def 6-11 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=9),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Def 7-12 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=10),
        "Ed24-26 Jug=16 Pas 11-13 Ano>=13 Def 8-13 Lat<=5 Por<=5",
    ),
    (
        dict(passing=12, scoring=13, defending=11),
        "Ed24-26 Jug=16 Pas 11-13 Ano>=13 Def 9-14 Lat<=5 Por<=5",
    ),
    (dict(passing=5, scoring=6, defending=5), "Ed=25 Jug=16 Pas=5 Ano 5-7 Def 4-6 Lat<=4 Por<=4"),
    (dict(passing=5, scoring=6, defending=6), "Ed=25 Jug=16 Def=6 Pas 4-6 Ano 5-7 Lat<=4 Por<=4"),
    (dict(passing=5, scoring=6, defending=7), "Ed=25 Jug=16 Def=7 Pas 4-6 Ano 5-7 Lat<=4 Por<=4"),
    (dict(passing=7, scoring=8, defending=5), "Ed=25 Jug=16 Pas 6-8 Ano 7-9 Def 4-6 Lat<=4 Por<=4"),
    (
        dict(passing=7, scoring=8, defending=9),
        "Ed24-26 Jug=16 Def 8-10 Pas 6-9 Ano 6-11 Lat<=5 Por<=5",
    ),
    (
        dict(winger=8, scoring=8, defending=0),
        "Ed24-26 Jug=16 Ano 7-9 Lat 7-10 Pas<=5 Def<=5 Por<=5",
    ),
]


@pytest.mark.parametrize("extra,esperado", LAS_DOS_LISTAS_DEL_MEDIOCENTRO)
def test_las_dos_listas_del_mediocentro(extra: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(playmaking=16, **extra))) == esperado


#: LA ANOTACION DEL MEDIOCENTRO CON DEFENSA: la echa el LATERAL, no la lista.
#: Discriminador del 2026-10-12. Dos lecturas explicaban los tres casos de los
#: barridos --«con la lista de Defensa, el Lateral en el conjunto la echa» y
#: «la echa si no supera al Lateral»-- y esta consulta las separa: con Lateral 5
#: y Anotacion 9 la Anotacion SE QUEDA y el Lateral se va al monton. La primera
#: lectura queda descartada.
#:
#: Y el ultimo caso corrigio la condicion de la lista: ahi la Defensa 5 no entra
#: en el conjunto, y entonces vale la lista NORMAL aunque el umbral se cumpla.
#: (habilidades sobre Jugadas 16, lo que contestó Hattrick)
LA_ANOTACION_Y_EL_LATERAL_DEL_MEDIO: list[tuple[dict[str, int], str]] = [
    (dict(winger=5, scoring=9, defending=6), "Ed24-26 Jug=16 Ano=9 Def 5-8 Pas<=5 Lat<=7 Por<=5"),
    (dict(scoring=8, defending=5), "Ed=25 Jug=16 Ano=8 Def 4-6 Pas<=4 Lat<=4 Por<=4"),
    (
        dict(winger=8, scoring=8, passing=8, defending=5),
        "Ed24-26 Jug=16 Pas 7-9 Ano 7-10 Lat 6-11 Def<=7 Por<=5",
    ),
]


@pytest.mark.parametrize("extra,esperado", LA_ANOTACION_Y_EL_LATERAL_DEL_MEDIO)
def test_la_anotacion_y_el_lateral_del_medio(extra: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(playmaking=16, **extra))) == esperado


#: LAS VEINTICINCO FICHAS REALES DE LA PLANTILLA, pedidas por la VIA NORMAL
#: --sin tocar el panel «Editar búsqueda»-- el 2026-10-12, después de los cuatro
#: cambios de regla de ese día. Son perfiles que nadie diseñó para probar nada,
#: que es lo que las hace valer: cubren de la edad 20 a la 45, los cinco tipos,
#: un portero con balón parado 20 y tres jugadores por encima de los 35.
#:
#: Esto es COMPROBAR, no ajustar: ninguna constante del motor sale de aquí. Lo
#: que la plantilla del propietario aporta es una muestra que no elegí yo.
#: (edad, perfil, lo que contestó Hattrick)
LAS_FICHAS_REALES: list[tuple[int, dict[str, int], str]] = [
    (
        29,
        perfil(
            keeper=1, defending=15, playmaking=6, winger=13, passing=13, scoring=5, set_pieces=3
        ),
        "Ed28-30 Def=15 Pas 12-14 Lat>=13 Jug 5-8 Ano<=7 Por<=5",
    ),
    (
        29,
        perfil(keeper=1, defending=18, playmaking=10, winger=4, passing=9, scoring=4, set_pieces=3),
        "Ed28-30 Def=18 Jug 9-11 Pas 8-11 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        30,
        perfil(
            keeper=1, defending=12, playmaking=11, winger=17, passing=13, scoring=5, set_pieces=9
        ),
        "Ed29-31 Lat=17 Pas 12-14 Jug>=11 Def 10-15 Ano<=7 Por<=5",
    ),
    (
        29,
        perfil(
            keeper=1, defending=13, playmaking=11, winger=15, passing=11, scoring=3, set_pieces=2
        ),
        "Ed28-30 Lat=15 Def 12-14 Jug>=11 Pas 9-14 Ano<=5 Por<=5",
    ),
    (
        30,
        perfil(
            keeper=1, defending=5, playmaking=13, winger=6, passing=13, scoring=15, set_pieces=2
        ),
        "Ed29-31 Ano=15 Pas 12-14 Jug>=13 Lat 5-8 Def<=7 Por<=5",
    ),
    (
        28,
        perfil(keeper=1, defending=16, playmaking=12, winger=4, passing=9, scoring=3, set_pieces=6),
        "Ed27-29 Def=16 Jug 11-13 Pas 8-11 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        29,
        perfil(
            keeper=1, defending=11, playmaking=12, winger=3, passing=16, scoring=4, set_pieces=1
        ),
        "Ed28-30 Jug=12 Pas 15-17 Def>=11 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        31,
        perfil(keeper=1, defending=4, playmaking=7, winger=4, passing=13, scoring=18, set_pieces=9),
        "Ed30-32 Ano=18 Pas 12-14 Jug 6-9 Lat<=5 Def<=5 Por<=5",
    ),
    (
        29,
        perfil(
            keeper=1, defending=16, playmaking=10, winger=10, passing=10, scoring=4, set_pieces=3
        ),
        "Ed28-30 Def=16 Pas 9-11 Jug 9-12 Lat 8-13 Ano<=5 Por<=5",
    ),
    (
        28,
        perfil(
            keeper=1, defending=13, playmaking=3, winger=11, passing=14, scoring=5, set_pieces=2
        ),
        "Ed27-29 Def=13 Pas 13-15 Lat>=11 Jug<=5 Ano<=7 Por<=5",
    ),
    (
        29,
        perfil(
            keeper=1, defending=14, playmaking=4, winger=11, passing=13, scoring=2, set_pieces=6
        ),
        "Ed28-30 Def=14 Pas 12-14 Lat>=11 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        28,
        perfil(keeper=15, defending=8, playmaking=2, winger=1, passing=2, scoring=3, set_pieces=20),
        "Ed27-29 Por=15 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5",
    ),
    (
        26,
        perfil(keeper=1, defending=11, playmaking=6, winger=4, passing=9, scoring=3, set_pieces=4),
        "Ed=26 Def=11 Pas=9 Jug 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        23,
        perfil(keeper=1, defending=10, playmaking=3, winger=4, passing=10, scoring=3, set_pieces=6),
        "Ed=23 Def=10 Pas 9-11 Lat<=4 Jug<=4 Ano<=4 Por<=4",
    ),
    (
        20,
        perfil(keeper=1, defending=4, playmaking=3, winger=6, passing=10, scoring=10, set_pieces=5),
        "Ed=20 Ano=10 Pas 9-11 Lat 5-7 Jug<=4 Def<=4 Por<=4",
    ),
    (
        20,
        perfil(keeper=1, defending=12, playmaking=2, winger=3, passing=6, scoring=5, set_pieces=4),
        "Ed=20 Def=12 Pas=6 Lat<=4 Jug<=4 Ano<=6 Por<=4",
    ),
    (
        23,
        perfil(keeper=1, defending=11, playmaking=6, winger=4, passing=8, scoring=3, set_pieces=9),
        "Ed=23 Def=11 Pas=8 Jug 5-7 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        21,
        perfil(keeper=1, defending=12, playmaking=6, winger=4, passing=4, scoring=3, set_pieces=1),
        "Ed=21 Def=12 Jug=6 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        21,
        perfil(keeper=1, defending=11, playmaking=4, winger=7, passing=7, scoring=2, set_pieces=4),
        "Ed=21 Def=11 Pas 6-8 Lat 6-8 Jug<=4 Ano<=4 Por<=4",
    ),
    (
        21,
        perfil(keeper=2, defending=3, playmaking=5, winger=10, passing=7, scoring=5, set_pieces=1),
        "Ed=21 Lat=10 Pas=7 Jug 4-6 Ano 4-6 Def<=4 Por<=4",
    ),
    (
        20,
        perfil(keeper=2, defending=10, playmaking=4, winger=3, passing=3, scoring=3, set_pieces=3),
        "Ed=20 Def=10 Jug=4 Pas<=4 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        34,
        perfil(keeper=1, defending=5, playmaking=7, winger=2, passing=13, scoring=2, set_pieces=8),
        "Ed=34 Jug=7 Pas 12-14 Def 4-6 Lat<=4 Ano<=4 Por<=4",
    ),
    (
        42,
        perfil(keeper=5, passing=1, set_pieces=11),
        "Ed35-99 Por=5 Def<=1 BP 9-13 Lat<=4 Ano<=4 Jug<=4",
    ),
    (43, perfil(playmaking=2), "Ed35-99 Jug=2 Pas<=2 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (45, perfil(passing=1, set_pieces=6), "Ed35-99 Lat=0 Pas<=2 Jug<=4 Def<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("edad,niveles,esperado", LAS_FICHAS_REALES)
def test_las_fichas_reales(edad: int, niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(edad, dict(niveles))) == esperado


#: LA ENTRADA DEL CUARTO, que era lo último que quedaba sin regla. Aquí están
#: las celdas que la cierran, y las dos piezas que salieron de ellas:
#:
#: 1. EL CORTE ES POR NIVEL, y la plantilla sólo desempata. Durante dos días
#:    fue `nivel − posición`, que coincidía en todo lo medido hasta
#:    «Jug16 Pas8 Ano6 Def5»: ahí Hattrick se queda con la Anotación 6 y tira
#:    la Defensa 5, y por `nivel − posición` sale al contrario.
#:
#: 2. EL CUARTO PUESTO entra de 6 en adelante, y en 5 sólo si la SEGUNDA
#:    HABILIDAD DE LA PLANTILLA no pasa de 7. Barrido con Jugadas 16 y Defensa
#:    5 de cuarta: con los Pases en 5 o 7 entra, y en 8, 9 o 12 no. Dos
#:    lecturas rivales cayeron midiendo: «el hueco a la segunda» --con la
#:    Anotación 13 de segunda la Defensa 5 entra igual-- y «el hueco a la
#:    tercera» --con Pases 8 y Anotación 8, hueco 3, no entra--.
#:
#: Y es la segunda de la PLANTILLA, no «los Pases»: al extremo de Lateral 16,
#: Defensa 9 y Pases 8 le entra una Anotación de 5, porque la segunda de su
#: plantilla son las Jugadas y valen 0.
#: (edad, perfil, lo que contestó Hattrick)
LA_ENTRADA_DEL_CUARTO: list[tuple[int, dict[str, int], str]] = [
    (
        25,
        perfil(defending=9, winger=16, passing=5, scoring=8),
        "Ed24-26 Lat=16 Def 8-10 Ano 7-10 Jug<=5 Pas<=7 Por<=5",
    ),
    (
        25,
        perfil(defending=9, winger=16, passing=6, scoring=8),
        "Ed24-26 Lat=16 Def 8-10 Ano 7-10 Jug<=5 Pas<=8 Por<=5",
    ),
    (
        25,
        perfil(defending=9, winger=16, passing=7, scoring=8),
        "Ed24-26 Lat=16 Def 8-10 Ano 7-10 Jug<=5 Pas<=9 Por<=5",
    ),
    (
        25,
        perfil(defending=9, playmaking=16, passing=7, scoring=8),
        "Ed24-26 Jug=16 Def 8-10 Pas 6-9 Ano 6-11 Lat<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=5, playmaking=16, winger=9, scoring=6),
        "Ed24-26 Jug=16 Lat=9 Def 4-7 Pas<=5 Ano<=8 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, passing=9, scoring=10),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Lat<=5 Def<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=3, playmaking=16, passing=9, scoring=10),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Lat<=5 Def<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=4, playmaking=16, passing=9, scoring=10),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Lat<=5 Def<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=5, playmaking=16, passing=9, scoring=10),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Lat<=5 Def<=7 Por<=5",
    ),
    (
        25,
        perfil(defending=5, playmaking=16, passing=12, scoring=13),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Lat<=5 Def<=7 Por<=5",
    ),
    (
        25,
        perfil(defending=4, playmaking=16, passing=7, scoring=8),
        "Ed24-26 Jug=16 Ano 7-9 Pas 6-9 Lat<=5 Def<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=4, playmaking=16, winger=8, scoring=8),
        "Ed24-26 Jug=16 Ano 7-9 Lat 7-10 Pas<=5 Def<=5 Por<=5",
    ),
    (
        25,
        perfil(defending=5, playmaking=16, winger=8, scoring=8),
        "Ed=25 Jug=16 Lat=8 Def 4-6 Pas<=4 Ano<=9 Por<=4",
    ),
    (
        25,
        perfil(defending=7, playmaking=16, winger=8, scoring=8),
        "Ed24-26 Jug=16 Lat 7-9 Def 6-9 Pas<=5 Ano<=10 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, passing=7, scoring=13, defending=5),
        "Ed24-26 Jug=16 Ano 12-14 Pas 6-9 Def 4-7 Lat<=5 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, passing=5, scoring=13, defending=5),
        "Ed24-26 Jug=16 Ano 12-14 Pas 4-7 Def 4-7 Lat<=5 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, passing=7, scoring=10, defending=5),
        "Ed24-26 Jug=16 Ano 9-11 Pas 6-9 Def 4-7 Lat<=5 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, passing=8, scoring=8, defending=5),
        "Ed=25 Jug=16 Pas 7-9 Ano 7-9 Lat<=4 Def<=6 Por<=4",
    ),
    (
        25,
        perfil(playmaking=16, passing=8, scoring=6, defending=5),
        "Ed=25 Jug=16 Pas=8 Ano 5-7 Lat<=4 Def<=6 Por<=4",
    ),
    (
        25,
        perfil(playmaking=16, passing=12, scoring=13, defending=7),
        "Ed24-26 Jug=16 Ano 12-14 Pas>=12 Def 6-9 Lat<=5 Por<=5",
    ),
    (
        25,
        perfil(playmaking=16, winger=9, scoring=6, defending=5),
        "Ed24-26 Jug=16 Lat=9 Def 4-7 Pas<=5 Ano<=8 Por<=5",
    ),
]


@pytest.mark.parametrize("edad,niveles,esperado", LA_ENTRADA_DEL_CUARTO)
def test_la_entrada_del_cuarto_cerrada(edad: int, niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(edad, dict(niveles))) == esperado


#: LOS CINCO NÚMEROS QUE SÓLO ESTABAN ACOTADOS, medidos el 2026-10-12 con una
#: consulta cada uno. La auditoría de `cuanto_esta_fijado_cada_numero.py` dijo
#: que estos cinco caían dentro de un intervalo que el banco no distinguía, y
#: sacó el perfil que los separaba. **Tres de los cinco estaban mal.**
#:
#:   HABILIDADES_QUE_CUENTAN = 4       confirmado
#:   BP_BANDA_MAXIMA = 15              confirmado
#:   LATERAL_DEL_MEDIO_SIN_AYUDA       era 7, es 6
#:   UMBRAL_CON_EMPATE_ARRIBA          era 25, es 26
#:   DESCUENTO_DEL_BALON_PARADO        era 10, es 9
#:
#: Y de paso, con `Def8` de cuarta salió `[6,10]` y no `[6,11]`: la banda ancha
#: del cuarto TAMBIÉN sigue al dial, `v+3` holgado y `v+2` ajustado. Eso explica
#: además las cuatro medidas viejas del cuarto puesto, que eran todas holgadas.
#: (perfil, lo que contestó Hattrick)
LOS_CINCO_NUMEROS_ACOTADOS: list[tuple[dict[str, int], str]] = [
    (
        dict(winger=11, playmaking=8, passing=8, defending=8, scoring=8),
        "Ed=25 Lat=11 Jug 7-9 Pas 7-9 Def 6-10 Ano<=9 Por<=4",
    ),
    (dict(keeper=8, set_pieces=11), "Ed=25 Por=8 Def<=1 BP 9-13 Lat<=4 Ano<=4 Jug<=4"),
    (dict(keeper=8, set_pieces=16), "Ed24-26 Por=8 Def<=1 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
    (dict(playmaking=8, winger=6), "Ed=25 Jug=8 Lat=6 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (
        dict(winger=12, passing=12, scoring=7),
        "Ed=25 Lat=12 Pas 11-13 Ano 6-8 Jug<=4 Def<=4 Por<=4",
    ),
]


@pytest.mark.parametrize("niveles,esperado", LOS_CINCO_NUMEROS_ACOTADOS)
def test_los_cinco_numeros_acotados(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(**niveles))) == esperado


#: EL DEFENSA NO TIENE SEGUNDA LISTA. Barrido del 2026-10-12 con Defensa 16,
#: Jugadas 10 y Pases 9 --que EMPATAN en clave, 10−2 = 9−1 = 8, para que las dos
#: listas hipotéticas discrepasen-- y el Lateral de 0 a 12.
#:
#: El orden `Jug, Pas` NO GIRA en ningún punto. El Lateral adelanta en 11, que es
#: exactamente donde lo predicen los pesos normales. Una sola lista.
#: (lateral, lo que contestó Hattrick)
EL_DEFENSA_NO_TIENE_SEGUNDA_LISTA: list[tuple[int, str]] = [
    (0, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat<=5 Ano<=5 Por<=5"),
    (4, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat<=5 Ano<=5 Por<=5"),
    (5, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 4-7 Ano<=5 Por<=5"),
    (6, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 5-8 Ano<=5 Por<=5"),
    (7, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 6-9 Ano<=5 Por<=5"),
    (8, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 6-11 Ano<=5 Por<=5"),
    (9, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 7-12 Ano<=5 Por<=5"),
    (10, "Ed24-26 Def=16 Jug 9-11 Pas 8-11 Lat 8-13 Ano<=5 Por<=5"),
    (11, "Ed24-26 Def=16 Lat 10-12 Jug 9-12 Pas 7-12 Ano<=5 Por<=5"),
    (12, "Ed24-26 Def=16 Lat 11-13 Jug 9-12 Pas 7-12 Ano<=5 Por<=5"),
]


@pytest.mark.parametrize("lateral,esperado", EL_DEFENSA_NO_TIENE_SEGUNDA_LISTA)
def test_el_defensa_no_tiene_segunda_lista(lateral: int, esperado: str) -> None:
    niveles = perfil(defending=16, playmaking=10, passing=9, winger=lateral)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: Y AL DELANTERO LA DEFENSA NO LE ENTRA NUNCA. Barrido del 2026-10-12 con
#: Anotación 16, Pases 9 y Lateral 10 --que empatan en clave-- y la Defensa de 0
#: a 11: se queda SIEMPRE en el montón, y el orden es invariablemente
#: `Ano, Lat, Pas`. Es la exclusión por tipo que el motor ya tenía.
#:
#: LAS DOS TANDAS JUNTAS ACOTAN EL FENOMENO: la segunda lista existe donde la
#: Defensa PUEDE ser criterio sin ser la habilidad del propio tipo, o sea en el
#: extremo y en el mediocentro. Al defensa es la suya, al portero su segunda, y
#: al delantero no le entra.
#: (defensa, lo que contestó Hattrick)
AL_DELANTERO_NO_LE_ENTRA_LA_DEFENSA: list[tuple[int, str]] = [
    (0, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=5 Por<=5"),
    (4, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=5 Por<=5"),
    (5, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=7 Por<=5"),
    (6, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=8 Por<=5"),
    (7, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=9 Por<=5"),
    (8, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=10 Por<=5"),
    (9, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=11 Por<=5"),
    (10, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=12 Por<=5"),
    (11, "Ed24-26 Ano=16 Lat 9-11 Pas 8-11 Jug<=5 Def<=13 Por<=5"),
]


@pytest.mark.parametrize("defensa,esperado", AL_DELANTERO_NO_LE_ENTRA_LA_DEFENSA)
def test_al_delantero_no_le_entra_la_defensa(defensa: int, esperado: str) -> None:
    niveles = perfil(scoring=16, passing=9, winger=10, defending=defensa)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: EL LATERAL DEL MEDIOCENTRO, A SOLAS: la frontera está en la DOMINANTE.
#:
#: La rejilla de noventa celdas del 2026-10-11 tenía la dominante de 12 a 20 y
#: una compañera (Pases 9 o Defensa 10) siempre puesta, y de ahí salió «el
#: Lateral pide 7». El 2026-10-12, midiendo con el Lateral SOLO, resultó que
#: entra con 6 hasta Jugadas 11 y se cae desde Jugadas 12: los dos conjuntos de
#: medidas no se solapaban en la dominante, y por eso la frontera no se veía.
#:
#: Así que lo que decide no es el umbral del Lateral --que sigue siendo 7-- sino
#: el HUECO a la dominante, y son cinco niveles. Primero probé cambiar el umbral
#: a 6: el banco dio 404/404 y fueron las pruebas de la rejilla las que cazaron
#: que eso rompía noventa celdas. Después probé el hueco en 2 y el banco también
#: lo dio por bueno, porque 2 y 3 eran indistinguibles con lo que había. Sólo
#: este barrido lo fija.
#: (jugadas, lateral, si el Lateral es criterio)
EL_LATERAL_A_SOLAS: list[tuple[int, int, bool]] = [
    (7, 6, True),
    (8, 6, True),
    (9, 6, True),
    (10, 6, True),
    (11, 6, True),
    (12, 6, False),
    (13, 6, False),
    (14, 6, False),
    (16, 6, False),
    (12, 5, False),
    (12, 7, True),
]


@pytest.mark.parametrize("jugadas,lateral,es_criterio", EL_LATERAL_A_SOLAS)
def test_el_lateral_a_solas(jugadas: int, lateral: int, es_criterio: bool) -> None:
    niveles = perfil(playmaking=jugadas, winger=lateral)
    assert _lateral_es_criterio(niveles) is es_criterio


#: EL DESCUENTO DEL BALÓN PARADO, el último número que quedaba sin fijar. La
#: auditoría lo dejó en 5..9 y `Por8 BP12` lo separa: sale `Ed=25` con la banda
#: `10-14` y techos 4, que es la predicción de **9**. Con 5 habría aflojado.
#: (balón parado, lo que contestó Hattrick)
EL_DESCUENTO_DEL_BALON_PARADO: list[tuple[int, str]] = [
    (12, "Ed=25 Por=8 Def<=1 BP 10-14 Lat<=4 Ano<=4 Jug<=4"),
    (13, "Ed=25 Por=8 Def<=1 BP 11-15 Lat<=4 Ano<=4 Jug<=4"),
    (14, "Ed=25 Por=8 Def<=1 BP 12-16 Lat<=4 Ano<=4 Jug<=4"),
]


@pytest.mark.parametrize("balon_parado,esperado", EL_DESCUENTO_DEL_BALON_PARADO)
def test_el_descuento_del_balon_parado(balon_parado: int, esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(keeper=8, set_pieces=balon_parado))) == esperado


#: EL MONTÓN VA POR NIVEL, y eso faltaba por comprobar en los tipos que no son
#: el mediocentro. Barrido del 2026-10-13 con dos sobrantes por debajo de 3 --para
#: que ninguno pueda ser criterio-- y los niveles cruzados:
#:
#:   extremo   Pas13, Jug0 Def2 -> «Def<=5 Jug<=5»   | Jug2 Def0 -> «Jug<=5 Def<=5»
#:   defensa   Pas13, Jug0 Lat2 -> «Lat<=5 Jug<=5»   | Jug2 Lat0 -> «Jug<=5 Lat<=5»
#:   delantero Pas13, Lat0 Jug2 -> «Jug<=5 Lat<=5»   | Lat2 Jug0 -> «Lat<=5 Jug<=5»
#:
#: Las seis en las dos direcciones: manda el nivel, no la plantilla.
#:
#: Y DOS LECCIONES DE METODO. La primera: un acompañante en 4 no es sobrante, es
#: SEGUNDO CRITERIO --la entrada del segundo son 3-- y el primer diseño de este
#: barrido se fue por ahí. La segunda: con «Jug16 Pas13 Def2» la Defensa parece
#: ir delante del Lateral en el montón, y no es el montón: es el TERCER puesto
#: con techo, porque 2 no llega a 5. Casi monto una regla sobre eso.
#: (perfil, lo que contestó Hattrick)
EL_MONTON_VA_POR_NIVEL: list[tuple[dict[str, int], str]] = [
    (
        dict(winger=16, passing=13, defending=2),
        "Ed24-26 Lat=16 Pas 12-14 Def<=5 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        dict(winger=16, passing=13, playmaking=2),
        "Ed24-26 Lat=16 Pas 12-14 Jug<=5 Def<=5 Ano<=5 Por<=5",
    ),
    (
        dict(defending=16, passing=13, winger=2),
        "Ed24-26 Def=16 Pas 12-14 Lat<=5 Jug<=5 Ano<=5 Por<=5",
    ),
    (
        dict(defending=16, passing=13, playmaking=2),
        "Ed24-26 Def=16 Pas 12-14 Jug<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(scoring=16, passing=13, playmaking=2),
        "Ed24-26 Ano=16 Pas 12-14 Jug<=5 Lat<=5 Def<=5 Por<=5",
    ),
    (
        dict(scoring=16, passing=13, winger=2),
        "Ed24-26 Ano=16 Pas 12-14 Lat<=5 Jug<=5 Def<=5 Por<=5",
    ),
    # y los del mediocentro, donde la Defensa baja de 2 a 4 es TERCER PUESTO
    (
        dict(playmaking=16, passing=13, defending=2),
        "Ed24-26 Jug=16 Pas 12-14 Def<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(playmaking=16, passing=13, winger=2),
        "Ed24-26 Jug=16 Pas 12-14 Def<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(playmaking=16, passing=13, defending=4),
        "Ed24-26 Jug=16 Pas 12-14 Def<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(playmaking=16, passing=13, winger=4),
        "Ed24-26 Jug=16 Pas 12-14 Def<=5 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(playmaking=16, passing=9, scoring=10, defending=4),
        "Ed24-26 Jug=16 Ano 9-11 Pas 8-11 Lat<=5 Def<=5 Por<=5",
    ),
]


@pytest.mark.parametrize("niveles,esperado", EL_MONTON_VA_POR_NIVEL)
def test_el_monton_va_por_nivel(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(**niveles))) == esperado


#: UN ACOMPAÑANTE EN 4 ES SEGUNDO CRITERIO, no sobrante. Las seis del
#: 2026-10-13 que lo enseñaron, y una que destapa otra cosa: con `Lat16 Ano4` la
#: Anotación no entra --necesita 5-- y el segundo puesto se lo queda las Jugadas
#: a nivel 0, con techo 2, que es el techo del SEGUNDO cuando no llega a 3. No
#: es el techo del montón, que sería 4.
#: (perfil, lo que contestó Hattrick)
UN_ACOMPANANTE_EN_CUATRO: list[tuple[dict[str, int], str]] = [
    (dict(winger=16, defending=4), "Ed=25 Lat=16 Def=4 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    (dict(winger=16, scoring=4), "Ed=25 Lat=16 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (dict(defending=16, winger=4), "Ed=25 Def=16 Lat=4 Pas<=4 Jug<=4 Ano<=4 Por<=4"),
    (dict(defending=16, playmaking=4), "Ed=25 Def=16 Jug=4 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (dict(scoring=16, playmaking=4), "Ed=25 Ano=16 Jug=4 Pas<=4 Lat<=4 Def<=4 Por<=4"),
    (dict(scoring=16, winger=4), "Ed=25 Ano=16 Lat=4 Pas<=4 Jug<=4 Def<=4 Por<=4"),
]


@pytest.mark.parametrize("niveles,esperado", UN_ACOMPANANTE_EN_CUATRO)
def test_un_acompanante_en_cuatro(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(**niveles))) == esperado


#: LA EDAD POR ENCIMA DE 33, que sólo tenía puntos sueltos de fichas reales.
#: Barrido del 2026-10-13 con el mismo par de perfiles que usó FASE G: ajustado
#: (Def12 Jug9) y holgado (Def16 Jug12).
#:
#: Y SALE UNA ASIMETRÍA: el suelo abierto de los 35 es **sólo del modo
#: ajustado**. En holgado la edad sigue siendo ±1 a los 35 y a los 36.
#:
#:   ajustado  33 -> 32-34 | 34 -> 33-35 | 35, 36, 40 -> >= 35
#:   holgado   33 -> 32-34 | 34 -> 33-35 | 35 -> 34-36 | 36 -> 35-37
#:
#: El motor ya lo hacía: la condición del suelo abierto lleva `not holgado`.
#: (edad, holgado, lo que contestó Hattrick)
LA_EDAD_POR_ENCIMA_DE_33: list[tuple[int, bool, str]] = [
    (33, False, "Ed32-34 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (34, False, "Ed33-35 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (35, False, "Ed35-99 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (36, False, "Ed35-99 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (40, False, "Ed35-99 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4"),
    (33, True, "Ed32-34 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5"),
    (34, True, "Ed33-35 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5"),
    (35, True, "Ed34-36 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5"),
    (36, True, "Ed35-37 Def=16 Jug 11-13 Pas<=5 Lat<=5 Ano<=5 Por<=5"),
]


@pytest.mark.parametrize("edad,holgado,esperado", LA_EDAD_POR_ENCIMA_DE_33)
def test_la_edad_por_encima_de_33(edad: int, holgado: bool, esperado: str) -> None:
    niveles = perfil(defending=16, playmaking=12) if holgado else perfil(defending=12, playmaking=9)
    assert _pinta(criterios_de(edad, niveles)) == esperado


#: EL PASADOR SE RECLASIFICA, y su orden nunca se había barrido como el de los
#: otros cinco tipos. Barrido del 2026-10-13 con Pases 16 y dos compañeras:
#: **el primer criterio es la compañera MÁS ALTA**, y los Pases bajan a segundo.
#:
#:   Pas16 Jug10 Def9  -> «Jugadas = destacado, Pases 15-17, Defensa 8-11»
#:   Pas16 Jug9  Def10 -> «Defensa = destacado, Pases 15-17, Jugadas 8-11»
#:   Pas16 Def9  Ano10 -> «Anotación = destacado, Pases 15-17»  (y AJUSTADO)
#:
#: El tipo sale de la compañera, no de los Pases, y eso es lo que separa a un
#: pasador de un extremo: con Pases 16 y todo lo demás a cero el primer criterio
#: es `Lateral = nulo`.
#: (perfil, lo que contestó Hattrick)
EL_PASADOR_SE_RECLASIFICA: list[tuple[dict[str, int], str]] = [
    (
        dict(passing=16, playmaking=10, defending=9),
        "Ed24-26 Jug=10 Pas 15-17 Def 8-11 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(passing=16, playmaking=9, defending=10),
        "Ed24-26 Def=10 Pas 15-17 Jug 8-11 Lat<=5 Ano<=5 Por<=5",
    ),
    (
        dict(passing=16, playmaking=10, winger=9),
        "Ed24-26 Jug=10 Pas 15-17 Lat 8-11 Def<=5 Ano<=5 Por<=5",
    ),
    (
        dict(passing=16, playmaking=9, winger=10),
        "Ed24-26 Lat=10 Pas 15-17 Jug 8-11 Def<=5 Ano<=5 Por<=5",
    ),
    (
        dict(passing=16, defending=10, scoring=9),
        "Ed24-26 Def=10 Pas 15-17 Jug<=5 Lat<=5 Ano<=11 Por<=5",
    ),
    (
        dict(passing=16, defending=9, scoring=10),
        "Ed=25 Ano=10 Pas 15-17 Lat<=4 Jug<=4 Def<=10 Por<=4",
    ),
]


@pytest.mark.parametrize("niveles,esperado", EL_PASADOR_SE_RECLASIFICA)
def test_el_pasador_se_reclasifica(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(**niveles))) == esperado


#: EL SUELO FIJO DEL BALÓN PARADO, barrido entero. Sólo tenía dos puntos --16 y
#: 20-- y el 20 venía de una ficha real. Barrido del 2026-10-13 con el mismo
#: portero de 14 a 20: banda `[v−3, v+3]` hasta 15, y de 16 en adelante el suelo
#: fijo en 14, que ya no depende del nivel. La frontera, a los dos lados.
#: (balón parado, lo que contestó Hattrick)
EL_SUELO_DEL_BALON_PARADO: list[tuple[int, str]] = [
    (14, "Ed24-26 Por=13 Def 7-9 BP 11-17 Lat<=5 Ano<=5 Jug<=5"),
    (15, "Ed24-26 Por=13 Def 7-9 BP 12-18 Lat<=5 Ano<=5 Jug<=5"),
    (16, "Ed24-26 Por=13 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
    (17, "Ed24-26 Por=13 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
    (18, "Ed24-26 Por=13 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
    (19, "Ed24-26 Por=13 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
    (20, "Ed24-26 Por=13 Def 7-9 BP>=14 Lat<=5 Ano<=5 Jug<=5"),
]


@pytest.mark.parametrize("balon_parado,esperado", EL_SUELO_DEL_BALON_PARADO)
def test_el_suelo_del_balon_parado(balon_parado: int, esperado: str) -> None:
    niveles = perfil(keeper=13, defending=8, set_pieces=balon_parado)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: EL BALÓN PARADO DE UN JUGADOR DE CAMPO NO ENTRA NUNCA, ni con 20. Lo decía la
#: fuente de 2009 --«since set pieces is so wide in range adding it to comparison
#: might lead to too few results»-- y es una de las cláusulas que sigue viva.
#: Medido el 2026-10-13 en un extremo y en un defensa.
#:
#: Y EL TOPE DE DÍAS DE LOS 17, que sólo estaba medido una vez: sale `Días <= 24`
#: en los tres perfiles y en los DOS modos del dial --la holgura no lo
#: ensancha-- y a los 18 no hay tope. Es una constante, y eso simplifica la
#: decisión de producto que queda pendiente.
#: (edad, perfil, criterios, tope de días)
EL_BALON_PARADO_Y_EL_TOPE_DE_DIAS: list[tuple[int, dict[str, int], str, int | None]] = [
    (
        25,
        dict(winger=16, passing=13, set_pieces=20),
        "Ed24-26 Lat=16 Pas 12-14 Jug<=5 Def<=5 Ano<=5 Por<=5",
        None,
    ),
    (
        25,
        dict(defending=16, set_pieces=20),
        "Ed=25 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=4",
        None,
    ),
    (17, dict(defending=12, playmaking=9), "Ed=17 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4", 24),
    (
        17,
        dict(defending=16, playmaking=12),
        "Ed=17 Def=16 Jug 11-13 Pas<=4 Lat<=4 Ano<=4 Por<=4",
        24,
    ),
    (17, dict(winger=16), "Ed=17 Lat=16 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4", 24),
    (18, dict(defending=12, playmaking=9), "Ed=18 Def=12 Jug=9 Pas<=4 Lat<=4 Ano<=4 Por<=4", None),
]


@pytest.mark.parametrize("edad,niveles,esperado,dias", EL_BALON_PARADO_Y_EL_TOPE_DE_DIAS)
def test_el_balon_parado_y_el_tope_de_dias(
    edad: int, niveles: dict[str, int], esperado: str, dias: int | None
) -> None:
    criterios = criterios_de(edad, perfil(**niveles))
    assert _pinta(criterios) == esperado
    assert criterios.tope_de_dias == dias


#: LA DEFENSA DEL PORTERO POR ENCIMA DE 9, el hueco que FASE AO encontró y no
#: pudo medir. Estaba barrida del 1 al 9 --clavada hasta 6, banda desde 7-- y de
#: 10 arriba el motor le aplicaba la regla general del segundo puesto por
#: EXTENSIÓN, no por medida.
#:
#: Medido el 2026-10-13: la banda `[v−1, v+1]` aguanta hasta 18, y **no aparece
#: ningún suelo**. Que era la alternativa interesante: al tercer puesto le sale
#: un suelo desde 11 y al balón parado desde 16, y si a la Defensa del portero le
#: pasara lo mismo el motor fallaría ahí sin que se notara, porque ninguna de las
#: 25 fichas reales tiene un portero con Defensa 12 o más.
#: (defensa, lo que contestó Hattrick)
LA_DEFENSA_DEL_PORTERO_ARRIBA: list[tuple[int, str]] = [
    (10, "Ed24-26 Por=18 Def 9-11 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (11, "Ed24-26 Por=18 Def 10-12 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (12, "Ed24-26 Por=18 Def 11-13 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (14, "Ed24-26 Por=18 Def 13-15 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (16, "Ed24-26 Por=18 Def 15-17 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (18, "Ed24-26 Por=18 Def 17-19 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
]


@pytest.mark.parametrize("defensa,esperado", LA_DEFENSA_DEL_PORTERO_ARRIBA)
def test_la_defensa_del_portero_arriba(defensa: int, esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(keeper=18, defending=defensa))) == esperado


#: EL BALÓN PARADO DEL PORTERO POR DEBAJO DE 7, el otro hueco de FASE AO: estaba
#: medido de 7 arriba y en 0, y en medio sólo había un 3 de una ficha real.
#: Medido el 2026-10-13: techo en 1, 2, 3 y 4, y banda `[v−3, v+3]` desde 5. La
#: frontera es el mismo umbral de entrada de 5 que gobierna todo lo demás.
#: (balón parado, lo que contestó Hattrick)
EL_BALON_PARADO_ABAJO: list[tuple[int, str]] = [
    (1, "Ed24-26 Por=13 Def 7-9 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (2, "Ed24-26 Por=13 Def 7-9 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (3, "Ed24-26 Por=13 Def 7-9 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (4, "Ed24-26 Por=13 Def 7-9 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (5, "Ed24-26 Por=13 Def 7-9 BP 2-8 Lat<=5 Ano<=5 Jug<=5"),
    (6, "Ed24-26 Por=13 Def 7-9 BP 3-9 Lat<=5 Ano<=5 Jug<=5"),
]


@pytest.mark.parametrize("balon_parado,esperado", EL_BALON_PARADO_ABAJO)
def test_el_balon_parado_abajo(balon_parado: int, esperado: str) -> None:
    niveles = perfil(keeper=13, defending=8, set_pieces=balon_parado)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: EL PAR QUE DESHACE LA CONTRADICCIÓN DEL PORTERO (2026-10-28, medido por el
#: usuario a petición mía).
#:
#: `portero-cerrado.txt` concluía que el dial del portero NO PUEDE ser una suma
#: contra un listón, y lo apoyaba en dos perfiles con el mismo total y distinta
#: respuesta: `Por 15 Def 5` ajusta y `Por 14 Def 6` afloja, los dos suman 20.
#:
#: TENÍA UNA TRAMPA QUE NO VI: esos dos no sólo se diferencian en el reparto,
#: también en el balón parado --0 contra 13--. Así que la diferencia podía ser
#: el balón parado y no el reparto, y el argumento no distinguía entre las dos
#: cosas. Esta medida tapa esa grieta: mismo total (20) y mismo balón parado
#: (13) que el que afloja.
#:
#: AFLOJA. O sea que el total de Portería+Defensa nunca fue la cuenta, y la
#: contradicción se deshace sin tocar nada.
#:
#: LA EXPLICACIÓN QUE SE ESCRIBIÓ AQUÍ ERA OTRA Y ESTABA MAL. Decía que el
#: balón parado le disputa el SEGUNDO puesto a la Defensa: con BP 13 valdría
#: 10, adelantaría a la Defensa de 5 y la rareza saltaría de 20 a 25. Esa
#: lectura predecía bien estas siete líneas y fallaba en siete observaciones
#: más, las del rincón `Por 14`. El 2026-11-04 se cambió por la que las da
#: todas --el balón parado NO disputa puesto: suma aparte-- y esta medida sigue
#: saliendo igual: 15 + 5 + max(0, 13 − 11) = 22, contra un listón de 21.
#: Ver `EL_RINCON_DE_POR_14`, justo debajo, y `DESCUENTO_DEL_BALON_PARADO`.
def test_el_par_que_deshace_la_contradiccion_del_portero() -> None:
    niveles = perfil(keeper=15, defending=5, set_pieces=13)
    assert _pinta(criterios_de(26, niveles)) == "Ed25-27 Por=15 Def=5 BP 10-16 Lat<=5 Ano<=5 Jug<=5"
    # Y su gemelo sin balón parado, ya medido, sigue ajustando: es el contraste
    # que hace que esta medida signifique algo.
    assert (
        _pinta(criterios_de(26, perfil(keeper=15, defending=5)))
        == "Ed=26 Por=15 Def=5 BP<=4 Lat<=4 Ano<=4 Jug<=4"
    )


#: EL RINCÓN DE `Por 14`: los siete fallos que el motor arrastró del 2026-10-26
#: al 2026-11-04, y las tres medidas vecinas que los acotan.
#:
#: Es todo lo medido con Portería 14: la Defensa baja y el balón parado movido.
#: Se puntúa por el DIAL --holgado o ajustado-- y no por la cadena, porque las
#: sondas que lo midieron anotaron sólo si la búsqueda salía ancha o estrecha;
#: por eso no cabían en `OBSERVADO` y por eso se quedaron en `ciego-medido.txt`
#: sin que ninguna prueba las mirara.
#:
#: LO QUE ESTAS DIEZ LÍNEAS OBLIGAN, que es el arreglo entero:
#:
#:   · `Def 6 BP 13` AFLOJA y `Def 4 BP 13` AJUSTA. Mismo balón parado, así que
#:     la Defensa entera cuenta en las dos --el 6 llega al listón de 21 y el 4
#:     no-- y por tanto el balón parado NO le ha quitado el puesto. Con el
#:     balón parado disputando puesto no hay descuento que dé las dos a la vez:
#:     si adelanta a la Defensa, las dos salen iguales; si no la adelanta,
#:     aporta lo mismo en las dos. Era el modelo que fallaba.
#:   · `Def 6 BP 9` AJUSTA y `Def 6 BP 13` AFLOJA: el balón parado sí cuenta,
#:     así que tampoco vale ignorarlo por debajo de 16.
#:   · `Def 2 BP 15` AJUSTA y `Def 2 BP 16` AFLOJA. La frontera en 16 es la
#:     misma que la pantalla ya tenía medida en `BP_BANDA_MAXIMA`.
#:
#: LO QUE NO ESTÁ AQUÍ, Y POR QUÉ. `Def 6 BP 15` estuvo en esta lista unas
#: horas, el 2026-11-04, y no es una medida: lo saqué de una frase que el
#: comentario de `DESCUENTO_DEL_BALON_PARADO` arrastraba desde el primer commit
#: --«un balón parado de 9 deja la búsqueda ajustada y uno de 15 la abre»-- y
#: de `Por 14 Def 6` el registro sólo tiene DOS sondas: `BP 9`, ajustada, y
#: `BP 13`, holgada. El 15 se deduce --si 13 ya afloja, 15 no puede
#: desaflojar-- y deducido no es medido. En una lista que se llama «lo medido»
#: no entra; y si entrase, el dia que alguien la use para decidir entre dos
#: lecturas estaria decidiendo con una prediccion propia.
#:
#: Esto NO cambia el arreglo: lo que ata el descuento son `Def 6 BP 13`,
#: `Def 4 BP 13` y la fila `Def 2 BP 10-15`, las tres medidas.
#: (defensa, balón parado, si Hattrick aflojó)
EL_RINCON_DE_POR_14: list[tuple[int, int, bool]] = [
    (2, 10, False),
    (2, 11, False),
    (2, 12, False),
    (2, 13, False),
    (2, 14, False),
    (2, 15, False),
    (2, 16, True),
    (4, 13, False),
    (6, 9, False),
    (6, 13, True),
]


@pytest.mark.parametrize("defensa,balon_parado,holgado", EL_RINCON_DE_POR_14)
def test_el_rincon_de_por_14(defensa: int, balon_parado: int, holgado: bool) -> None:
    niveles = perfil(keeper=14, defending=defensa, set_pieces=balon_parado)
    assert criterios_de(26, niveles).holgado is holgado


def test_el_balon_parado_no_le_quita_el_puesto_a_la_defensa() -> None:
    """La FORMA de la cuenta, no sólo el sí o el no del dial.

    Es lo que volvería a cazar el fallo si alguien devuelve el balón parado a
    la cola de puestos. El contraste tiene que hacerse ARRIBA del umbral de
    entrada de la Defensa, porque por debajo de 5 la Defensa no suma y el
    contraste no distinguiría una cosa de la otra: con el balón parado en 13,
    pasar la Defensa de 5 a 6 tiene que mover la rareza UN punto, porque las
    dos están enteras en la cuenta. Con el balón parado disputándole el puesto
    --valía 10 con BP 13-- la Defensa caía al tercer puesto, donde por debajo
    de 6 no suma nada, así que las dos daban lo mismo y ningún listón podía
    separarlas.
    """
    assert rareza(perfil(keeper=14, defending=5, set_pieces=13)) == 21
    assert rareza(perfil(keeper=14, defending=6, set_pieces=13)) == 22
    # Y LA ENTRADA DE CINCO, que es la pieza del 2026-11-04: con la Defensa en
    # 4 no suma nada, así que caen seis puntos de golpe y no uno.
    assert rareza(perfil(keeper=14, defending=4, set_pieces=13)) == 16
    # El balón parado aporta lo que le pasa de once --su descuento propio de
    # cinco más el peaje de seis del tercer puesto-- sin tocar lo de debajo.
    assert rareza(perfil(keeper=14, defending=6)) == 20
    assert rareza(perfil(keeper=14, defending=6, set_pieces=11)) == 20
    assert rareza(perfil(keeper=14, defending=6, set_pieces=12)) == 21


#: LA TANDA DEL PANEL (2026-11-04), seis consultas que cierran la FORMA del
#: dial del portero.
#:
#: POR QUE HICIERON FALTA. El 2026-11-04 por la mañana se cerró el rincón
#: `Por 14`: las treinta observaciones de portero salían todas. Pero salían con
#: MÁS DE UNA lectura. Las medidas de portero caen casi todas en una diagonal
#: --Portería alta con Defensa baja, o al revés-- y en una diagonal no se
#: distingue `Por + Def >= 21` de `Por + (Def − 3) >= 18`, que son la misma
#: recta corrida. El rincón estaba fijado por sus bordes, no por su forma.
#:
#: COMO SE ELIGIERON. `forma_del_portero.py` enumera 595 545 lecturas de una
#: familia --listón, descuento y umbral de entrada de la Defensa, descuento y
#: umbral de entrada del balón parado, desde dónde afloja solo, y si disputa
#: puesto--, se queda con las que reproducen lo medido y busca el perfil cuya
#: respuesta parte ese conjunto en dos mitades. Cada respuesta lo partió:
#:
#:   94 lecturas / 43 clases  ->  Por 15 Def 2 BP 15  AJUSTADO  ->  22 clases
#:                            ->  Por 16 Def 0 BP 15  AJUSTADO  ->  10
#:                            ->  Por  9 Def 8 BP 15  HOLGADO   ->   6
#:                            ->  Por 14 Def 6 BP 12  HOLGADO   ->   3
#:                            ->  Por 14 Def 3 BP 15  AJUSTADO  ->   2
#:                            ->  Por 14 Def 4 BP 14  AJUSTADO  ->   1
#:
#: Y DE CONTROL: el modelo viejo --el balón parado disputando el segundo
#: puesto-- estaba dentro de la familia, y de las 94 que cuadraban con lo
#: medido no era NINGUNA. Un arnés que no elimina lo que sabemos que falla no
#: sirve para elegir entre lo que queda.
#:
#: LO QUE LA PRIMERA DESTAPÓ. `Por 15 Def 2 BP 15` salió AJUSTADA y el motor de
#: esa mañana la daba por holgada --15 + 2 + 4 = 21 contra un listón de 21--.
#: O sea que el arreglo de la mañana estaba incompleto, y lo que faltaba es que
#: LA DEFENSA DEL PORTERO NO SUMA POR DEBAJO DE 5, el mismo umbral de entrada
#: que gobierna todo lo demás. Con eso, la cuenta es `Portería + Defensa (desde
#: 5) + max(0, balón parado − 11)` contra un listón de 21.
#: (porteria, defensa, balón parado, si Hattrick aflojó)
LA_TANDA_DEL_PANEL: list[tuple[int, int, int, bool]] = [
    (15, 2, 15, False),
    (16, 0, 15, False),
    (9, 8, 15, True),
    (14, 6, 12, True),
    (14, 3, 15, False),
    (14, 4, 14, False),
]


@pytest.mark.parametrize("porteria,defensa,balon_parado,holgado", LA_TANDA_DEL_PANEL)
def test_la_tanda_del_panel(porteria: int, defensa: int, balon_parado: int, holgado: bool) -> None:
    niveles = perfil(keeper=porteria, defending=defensa, set_pieces=balon_parado)
    assert criterios_de(26, niveles).holgado is holgado


def test_la_defensa_del_portero_entra_desde_cinco() -> None:
    """La pieza que faltaba, en la frontera y a los dos lados.

    Con Portería 16 y el balón parado a cero, la Defensa es lo único que puede
    llevar la cuenta al listón de 21, y hacen falta cinco. Si contara desde 4
    --o desde 0, como contaba hasta el 2026-11-04-- la de 4 ya llegaría a 20 y
    la de 2 a 18, y `Por 15 Def 2 BP 15` habría aflojado, que es justo lo que
    el panel desmintió.
    """
    assert rareza(perfil(keeper=16, defending=4)) == 16
    assert rareza(perfil(keeper=16, defending=5)) == 21
    # Y la frontera del dial cae donde la deja esa entrada.
    assert not criterios_de(26, perfil(keeper=16, defending=4)).holgado
    assert criterios_de(26, perfil(keeper=16, defending=5)).holgado


def test_el_balon_parado_no_empata_con_la_porteria() -> None:
    """Un numero que no entra en la cuenta no puede decidir el resultado.

    `Por 11 Def 9 BP 11` a los 26: el balon parado aporta CERO a la rareza
    --11 menos su descuento de once-- y la rareza sale 20, por debajo del listón
    de 21. Pero empataba en nivel con la Portería, y la rebaja por empate arriba
    bajaba el listón a 20 y lo aflojaba, mientras que el mismo portero con el
    balón parado a 0 salía ajustado.

    No lo puede hacer: `_puestos` deja el balón parado SIEMPRE tercero en el
    portero, así que no es una de «las dos primeras». Igual que no disputa
    puesto en `rareza`, tampoco empata arriba en `liston_de`.

    NO HAY MEDIDA QUE TOQUE ESTE CASO --de las treinta y seis observaciones de
    portero, ninguna tiene la Portería empatada con el balón parado-- así que
    esto se fija por coherencia con la forma que sí está medida, no contra una
    respuesta de Hattrick. Si algún día se mide y sale al revés, manda la
    medida. Lo cazó una revisión automática del PR #22.
    """
    con_balon = perfil(keeper=11, defending=9, set_pieces=11)
    sin_balon = perfil(keeper=11, defending=9)
    # El balón parado no aporta nada a la cuenta en este perfil...
    assert rareza(con_balon) == rareza(sin_balon) == 20
    # ...así que tampoco puede mover el listón ni el dial.
    assert liston_de(con_balon) == liston_de(sin_balon) == 21
    assert not criterios_de(26, con_balon).holgado
    assert not criterios_de(26, sin_balon).holgado
    # Y el empate que SÍ cuenta sigue contando: Portería con Defensa.
    assert liston_de(perfil(keeper=11, defending=11)) == 20


def test_el_balon_parado_de_16_le_afloja_solo_al_portero() -> None:
    """Con una Portería de 8, que sumando no llega al listón ni de lejos.

    Medido: `Por 8 Def 0` ajusta con el balón parado en 11, 12, 13 y 14 --las
    cadenas están en `EL_DESCUENTO_DEL_BALON_PARADO`-- y afloja en 16.
    """
    assert not es_holgado(perfil(keeper=8, set_pieces=14), edad=26)
    assert es_holgado(perfil(keeper=8, set_pieces=16), edad=26)
    # Y NO SE LE APLICA AL JUGADOR DE CAMPO, que es lo que esta regla podría
    # romper de un tirón: a un defensa el balón parado no le cambia ni una
    # línea, lo tenga en 0 o en 20. Está medido en
    # `EL_BALON_PARADO_Y_EL_TOPE_DE_DIAS`, y aquí se compara con el gemelo sin
    # balón parado para que quede fijada la cadena ENTERA.
    assert not es_holgado(perfil(defending=16, set_pieces=20), edad=25)
    assert _pinta(criterios_de(25, perfil(defending=16, set_pieces=20))) == _pinta(
        criterios_de(25, perfil(defending=16))
    )


#: AL PORTERO LOS PASES NO LE APARECEN, ni como criterio ni como techo. Una
#: pregunta que no se había hecho: `EXCLUIDAS["keeper"]` le quita Jugadas,
#: Lateral y Anotación, pero los Pases no estaban en esa lista... porque **no
#: están en su plantilla**, que es `Por, Def, BP, Lat, Ano, Jug`. Así que su
#: cadena tiene SEIS entradas y los Pases no son una de ellas.
#:
#: Medido el 2026-10-13 con un portero de Portería 16, Defensa 10 y balón parado
#: 10, moviendo los Pases de 0 a 16: la cadena no cambia en nada.
#:
#: IMPORTA PARA EL PRODUCTO: significa que una comparación de portero no
#: restringe los Pases, así que un portero candidato con cualquier nivel de Pases
#: puede ganarse el sello del 100 %. Si el motor les pusiera un techo --como hace
#: con las otras tres que el portero no usa-- rechazaríamos comparables que
#: Hattrick sí enseña.
#: (pases, lo que contestó Hattrick)
AL_PORTERO_LOS_PASES_NO_LE_APARECEN: list[tuple[int, str]] = [
    (0, "Ed24-26 Por=16 Def 9-11 BP 7-13 Lat<=5 Ano<=5 Jug<=5"),
    (8, "Ed24-26 Por=16 Def 9-11 BP 7-13 Lat<=5 Ano<=5 Jug<=5"),
    (12, "Ed24-26 Por=16 Def 9-11 BP 7-13 Lat<=5 Ano<=5 Jug<=5"),
    (16, "Ed24-26 Por=16 Def 9-11 BP 7-13 Lat<=5 Ano<=5 Jug<=5"),
]


@pytest.mark.parametrize("pases,esperado", AL_PORTERO_LOS_PASES_NO_LE_APARECEN)
def test_al_portero_los_pases_no_le_aparecen(pases: int, esperado: str) -> None:
    criterios = criterios_de(25, perfil(keeper=16, defending=10, set_pieces=10, passing=pases))
    assert _pinta(criterios) == esperado
    assert all(c.habilidad != "passing" for c in criterios.habilidades)


#: EL PASADOR PURO EXISTE SÓLO CON TODAS LAS DEMÁS A CERO, y eso cierra el único
#: cabo que quedaba de la pregunta de las dos listas.
#:
#: El razonamiento era: la segunda lista inicial aparece donde la Defensa puede
#: ser criterio **sin ser la habilidad del propio tipo**, o sea en el extremo y el
#: mediocentro, y de ahí que no hubiera un tercer tipo donde probar si las dos
#: exclusiones en espejo son una regla o dos. Pero faltaba un tipo: el **pasador**,
#: para quien la Defensa también es ajena.
#:
#: Medido el 2026-10-13: con Pases 16, basta una compañera en **1** para que le
#: quite el tipo. `Pas16 Def1` sale «Defensa = desastroso» de primera, y
#: `Pas16 Jug1` sale «Jugadas = desastroso». El pasador puro --primer criterio
#: `Lateral = nulo`-- sólo se da con las otras seis exactamente a cero.
#:
#: Así que el pasador NUNCA puede tener la Defensa en su conjunto: en cuanto la
#: tiene, deja de ser pasador. No hay un tercer tipo donde la conmutación pueda
#: ocurrir, y ahora está medido en vez de supuesto.
#: (habilidad de la compañera, nivel, lo que contestó Hattrick)
EL_PASADOR_PURO: list[tuple[str, int, str]] = [
    ("defending", 0, "Ed=25 Lat=0 Pas 15-17 Jug<=4 Def<=4 Ano<=4 Por<=4"),
    ("defending", 1, "Ed=25 Def=1 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 2, "Ed=25 Def=2 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 3, "Ed=25 Def=3 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 4, "Ed=25 Def=4 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 5, "Ed=25 Def=5 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 6, "Ed=25 Def=6 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("defending", 8, "Ed=25 Def=8 Pas 15-17 Jug<=4 Lat<=4 Ano<=4 Por<=4"),
    ("playmaking", 1, "Ed=25 Jug=1 Pas 15-17 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    ("playmaking", 2, "Ed=25 Jug=2 Pas 15-17 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    ("playmaking", 3, "Ed=25 Jug=3 Pas 15-17 Def<=4 Lat<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("habilidad,nivel,esperado", EL_PASADOR_PURO)
def test_el_pasador_puro(habilidad: str, nivel: int, esperado: str) -> None:
    niveles = perfil(passing=16, **({habilidad: nivel} if nivel else {}))
    assert _pinta(criterios_de(25, niveles)) == esperado


#: LAS TRES PAREJAS DEL DIAL QUE FALTABAN, y dos no eran lo que el motor
#: suponía. `UMBRAL_POR_PAREJA` tenía doce celdas medidas y el resto caía en
#: `UMBRAL_POR_TIPO`; del extremo faltaban tres, que heredaban el 27.
#:
#: Medidas el 2026-10-13 con Lateral 16 y una sola segunda --rareza = 16 +
#: segunda-- y el dial leído por sus **dos** marcas, la edad y los techos:
#:
#:   con Jugadas    25 ajustado · 26 ajustado · 27 HOLGADO   -> listón 27 ✓
#:   con Defensa    25 ajustado · 26 HOLGADO                 -> listón 26
#:   con Anotación  24 ajustado · 25 HOLGADO                 -> listón 25
#:
#: Las tres con frontera a los dos lados; la de la Anotación se bisecó por abajo
#: hasta 22 y todas salen ajustadas. Medir el valor por defecto en vez de darlo
#: por bueno es lo que destapó las dos.
#: (habilidad de la segunda, nivel, lo que contestó Hattrick)
LAS_TRES_PAREJAS_DEL_DIAL: list[tuple[str, int, str]] = [
    ("playmaking", 9, "Ed=25 Lat=16 Jug=9 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    ("playmaking", 10, "Ed=25 Lat=16 Jug 9-11 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    ("playmaking", 11, "Ed24-26 Lat=16 Jug 10-12 Pas<=5 Def<=5 Ano<=5 Por<=5"),
    ("defending", 9, "Ed=25 Lat=16 Def=9 Jug<=4 Pas<=4 Ano<=4 Por<=4"),
    ("defending", 10, "Ed24-26 Lat=16 Def 9-11 Jug<=5 Pas<=5 Ano<=5 Por<=5"),
    ("defending", 11, "Ed24-26 Lat=16 Def 10-12 Jug<=5 Pas<=5 Ano<=5 Por<=5"),
    ("scoring", 6, "Ed=25 Lat=16 Ano=6 Jug<=4 Pas<=4 Def<=4 Por<=4"),
    ("scoring", 7, "Ed=25 Lat=16 Ano=7 Jug<=4 Pas<=4 Def<=4 Por<=4"),
    ("scoring", 8, "Ed=25 Lat=16 Ano=8 Jug<=4 Pas<=4 Def<=4 Por<=4"),
    ("scoring", 9, "Ed24-26 Lat=16 Ano=9 Jug<=5 Pas<=5 Def<=5 Por<=5"),
    ("scoring", 10, "Ed24-26 Lat=16 Ano 9-11 Jug<=5 Pas<=5 Def<=5 Por<=5"),
    ("scoring", 11, "Ed24-26 Lat=16 Ano 10-12 Jug<=5 Pas<=5 Def<=5 Por<=5"),
]


@pytest.mark.parametrize("habilidad,nivel,esperado", LAS_TRES_PAREJAS_DEL_DIAL)
def test_las_tres_parejas_del_dial(habilidad: str, nivel: int, esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(winger=16, **{habilidad: nivel}))) == esperado


#: LOS PERFILES PLANOS, que es donde se amontonan todos los empates y por tanto
#: donde el orden y los operadores se pisan. FASE A los midió en 5, 10 y 16;
#: faltaban los dos extremos de la escala y los tramos de en medio.
#:
#: Medidos el 2026-10-13 con las siete habilidades al mismo nivel:
#:
#:   plano 1  -> `Lat=1  Jug<=2`   el segundo puesto por debajo de la entrada
#:   plano 3  -> `Lat=3  Jug=3`    justo en la entrada del segundo
#:   plano 8  -> cuatro criterios, ajustado
#:   plano 13 -> cuatro criterios, holgado, con suelo en los Pases
#:   plano 20 -> el tope de la escala, que Hattrick escribe «divino (+1)» y
#:               «divino (+2)» para los sublniveles por encima de 20
#: (nivel de las siete, lo que contestó Hattrick)
LOS_PERFILES_PLANOS_MEDIDOS: list[tuple[int, str]] = [
    (1, "Ed=25 Lat=1 Jug<=2 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (3, "Ed=25 Lat=3 Jug=3 Pas<=4 Def<=4 Ano<=4 Por<=4"),
    (8, "Ed=25 Lat=8 Jug 7-9 Pas 7-9 Def 6-8 Ano<=9 Por<=9"),
    (13, "Ed24-26 Lat=13 Jug 12-14 Pas>=13 Def 11-13 Ano<=15 Por<=15"),
    (20, "Ed24-26 Lat=20 Jug 19-21 Pas>=20 Def 18-20 Ano<=22 Por<=22"),
]


@pytest.mark.parametrize("nivel,esperado", LOS_PERFILES_PLANOS_MEDIDOS)
def test_los_perfiles_planos_medidos(nivel: int, esperado: str) -> None:
    habilidades = [
        "keeper",
        "defending",
        "playmaking",
        "winger",
        "passing",
        "scoring",
        "set_pieces",
    ]
    assert _pinta(criterios_de(25, dict.fromkeys(habilidades, nivel))) == esperado


#: EL TIPO DE JUGADOR NO DEPENDE DE LA EDAD, que era una suposición del motor
#: que nadie había probado: `_tipo` mira sólo los niveles. Si Hattrick lo hiciera
#: distinto en jóvenes o veteranos, nos equivocaríamos en todos ellos.
#:
#: Medido el 2026-10-13 en la frontera más fina que hay --el sesgo del portero
#: sobre la defensa, que con Defensa 16 está en Portería 12-- a cuatro edades:
#: `Por11` sale defensa y `Por12` sale portero a los 17, 25, 33 y 40. La
#: frontera no se mueve.
#:
#: Y de paso cuatro cosas más, cada una en su sitio: el tope de días de los 17
#: aparece **sea el tipo que sea**; a los 17 el portero sale AJUSTADO aunque su
#: rareza pase del listón, porque hasta los 21 no hay dial; a los 40 el defensa
#: --ajustado, porque a él la Portería no le cuenta para la rareza-- recibe el
#: suelo abierto `>= 35` y el portero --holgado-- recibe `39-41`; y la Portería
#: sobrante de un defensa tiene techo `v+1`, no el del montón.
#: (edad, portería, lo que contestó Hattrick)
EL_TIPO_NO_DEPENDE_DE_LA_EDAD: list[tuple[int, int, str]] = [
    (17, 11, "Ed=17 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=12"),
    (17, 12, "Ed=17 Por=12 Def 15-17 BP<=4 Lat<=4 Ano<=4 Jug<=4"),
    (25, 11, "Ed=25 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=12"),
    (25, 12, "Ed24-26 Por=12 Def 15-17 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (33, 11, "Ed32-34 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=12"),
    (33, 12, "Ed32-34 Por=12 Def 15-17 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
    (40, 11, "Ed35-99 Def=16 Pas<=2 Jug<=4 Lat<=4 Ano<=4 Por<=12"),
    (40, 12, "Ed39-41 Por=12 Def 15-17 BP<=5 Lat<=5 Ano<=5 Jug<=5"),
]


@pytest.mark.parametrize("edad,porteria,esperado", EL_TIPO_NO_DEPENDE_DE_LA_EDAD)
def test_el_tipo_no_depende_de_la_edad(edad: int, porteria: int, esperado: str) -> None:
    niveles = perfil(keeper=porteria, defending=16)
    assert _pinta(criterios_de(edad, niveles)) == esperado
    assert _tipo(niveles) == ("keeper" if porteria >= 12 else "defending")


#: EL DESEMPATE DEL TIPO, EN LOS DOS EXTREMOS DE LA ESCALA. El orden
#: `Lateral → Anotación → Defensa → Jugadas → Portería → Pases` se midió en
#: FASE Q con las dos habilidades empatadas en **10**, y nunca en otro nivel.
#:
#: Medido el 2026-10-13 con las parejas adyacentes de ese orden empatadas en 3 y
#: en 18: gana siempre la misma, así que el orden no depende del nivel.
#: (nivel, la que gana, la que pierde)
EMPATES_DEL_ORDEN_LLANO: list[tuple[int, str, str]] = [
    (3, "winger", "scoring"),
    (3, "scoring", "defending"),
    (3, "defending", "playmaking"),
    (3, "playmaking", "passing"),
    (18, "winger", "scoring"),
    (18, "scoring", "defending"),
    (18, "defending", "playmaking"),
    (18, "playmaking", "passing"),
]


@pytest.mark.parametrize("nivel,gana,pierde", EMPATES_DEL_ORDEN_LLANO)
def test_empates_del_orden_llano(nivel: int, gana: str, pierde: str) -> None:
    assert _tipo(perfil(**{gana: nivel, pierde: nivel})) == gana


#: EL BALÓN PARADO DE UN JUGADOR DE CAMPO NO AFECTA AL DIAL, que era la mitad de
#: la pregunta que quedaba suelta. Que no aparece como criterio está medido
#: (`EL_BALON_PARADO_Y_EL_TOPE_DE_DIAS`); si además contara para la **rareza**,
#: aflojaría búsquedas que ahora salen ajustadas, y eso no se había comprobado.
#:
#: Medido el 2026-10-13 en la frontera: un extremo de Lateral 16 y Pases 10 tiene
#: rareza 26, justo por debajo del listón 27 de su pareja, así que sale ajustado.
#: Con balón parado 20 la cadena es **idéntica**, y lo mismo con un perfil más
#: bajo. No cuenta ni para los criterios ni para el dial.
#: (lateral, pases, balón parado, lo que contestó Hattrick)
EL_BALON_PARADO_DE_CAMPO_NO_AFECTA_AL_DIAL: list[tuple[int, int, int, str]] = [
    (16, 10, 0, "Ed=25 Lat=16 Pas 9-11 Jug<=4 Def<=4 Ano<=4 Por<=4"),
    (16, 10, 20, "Ed=25 Lat=16 Pas 9-11 Jug<=4 Def<=4 Ano<=4 Por<=4"),
    (10, 8, 0, "Ed=25 Lat=10 Pas=8 Jug<=4 Def<=4 Ano<=4 Por<=4"),
    (10, 8, 20, "Ed=25 Lat=10 Pas=8 Jug<=4 Def<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize(
    "lateral,pases,balon_parado,esperado", EL_BALON_PARADO_DE_CAMPO_NO_AFECTA_AL_DIAL
)
def test_el_balon_parado_de_campo_no_afecta_al_dial(
    lateral: int, pases: int, balon_parado: int, esperado: str
) -> None:
    niveles = perfil(winger=lateral, passing=pases, set_pieces=balon_parado)
    assert _pinta(criterios_de(25, niveles)) == esperado


#: DÓNDE TERMINA LA EXCEPCIÓN DEL PASADOR. A quien lo más alto que tiene son
#: Pases la edad NO se le abre a los 32: le aguanta clavada hasta los 34, medido
#: contra su gemelo. Lo que nadie había comprobado es qué pasa en los 35, donde
#: el modo ajustado recibe el suelo abierto: ¿gana la excepción o el suelo?
#:
#: Medido el 2026-10-13: **gana el suelo**. A los 34 el pasador conserva la edad
#: clavada (`Ed=34`) frente al `33-35` de su gemelo, y desde los 35 los dos
#: reciben `>= 35`. La excepción opera sólo en la ventana 32-34.
#: (edad, si es pasador, lo que contestó Hattrick)
DONDE_TERMINA_LA_EXCEPCION_DEL_PASADOR: list[tuple[int, bool, str]] = [
    (34, True, "Ed=34 Jug=7 Pas 12-14 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (35, True, "Ed35-99 Jug=7 Pas 12-14 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (36, True, "Ed35-99 Jug=7 Pas 12-14 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (34, False, "Ed33-35 Jug=13 Pas=7 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (35, False, "Ed35-99 Jug=13 Pas=7 Def<=4 Lat<=4 Ano<=4 Por<=4"),
    (36, False, "Ed35-99 Jug=13 Pas=7 Def<=4 Lat<=4 Ano<=4 Por<=4"),
]


@pytest.mark.parametrize("edad,pasador,esperado", DONDE_TERMINA_LA_EXCEPCION_DEL_PASADOR)
def test_donde_termina_la_excepcion_del_pasador(edad: int, pasador: bool, esperado: str) -> None:
    niveles = perfil(passing=13, playmaking=7) if pasador else perfil(playmaking=13, passing=7)
    assert _pinta(criterios_de(edad, niveles)) == esperado


#: LAS DOS REBAJAS DEL DIAL NO SE ACUMULAN, Y LA DEL EMPATE ES UNA RESTA. Dos
#: hallazgos de la misma tanda, y el segundo corrigió una regla.
#:
#: El listón de la pareja baja **2** con un cuarto criterio de identidad y baja
#: con las dos primeras empatadas. Lo que no se había medido es qué pasa cuando
#: concurren, ni si la del empate era una resta o un tope en 26 --con las medidas
#: que había, las dos lecturas daban lo mismo--.
#:
#: `Lat11 Ano11 Pas8 Jug5` las separa: rareza 24 y **afloja**. El listón de su
#: pareja (extremo, Anotación) ya es 25, así que un tope en 26 lo dejaría
#: ajustado; restando uno da 24 y afloja. **Es una resta.**
#:
#: Y NO SE ACUMULAN: `Def9 Jug9 Lat9 Pas9` a los 28 y `Def9 Jug9 Lat8 Pas8` a los
#: 25 tienen las dos cosas --empate arriba y cuarto criterio-- y salen AJUSTADOS.
#: Sumando las dos rebajas aflojarían los dos. Manda la mayor.
#: (perfil, lo que contestó Hattrick)
LAS_DOS_REBAJAS_NO_SE_ACUMULAN: list[tuple[dict[str, int], str]] = [
    (
        dict(winger=11, scoring=11, passing=8, playmaking=6),
        "Ed24-26 Lat=11 Ano 10-12 Pas 7-10 Jug 5-8 Def<=5 Por<=5",
    ),
    (
        dict(winger=11, scoring=11, passing=9, playmaking=6),
        "Ed24-26 Lat=11 Ano 10-12 Pas 8-11 Jug 5-8 Def<=5 Por<=5",
    ),
    (
        dict(winger=11, scoring=11, passing=8, playmaking=5),
        "Ed24-26 Lat=11 Ano 10-12 Pas 7-10 Jug 4-7 Def<=5 Por<=5",
    ),
]


@pytest.mark.parametrize("niveles,esperado", LAS_DOS_REBAJAS_NO_SE_ACUMULAN)
def test_las_dos_rebajas_no_se_acumulan(niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(25, perfil(**niveles))) == esperado


#: LA SEGUNDA FRONTERA DE EDAD DEL DIAL (2026-10-26). El cuarto criterio de
#: identidad baja el listón **tres** puntos hasta los 24 y **dos** de los 25 en
#: adelante. El dial ya tenía una frontera por abajo --`EDAD_QUE_APRIETA_TODO`,
#: que aprieta la búsqueda entera a los 21 y por debajo-- y resulta que tiene
#: otra arriba.
#:
#: SE DESTAPÓ CON UN FALLO. El mismo defensa de `Def9 Jug9 Lat8 Pas8` sale
#: HOLGADO a los 24 y AJUSTADO a los 25, con la misma rareza de 22. El apunte
#: viejo de los 25 se volvió a medir y seguía ajustado, así que no era un error
#: de transcripción: era la edad.
#:
#: Y NO ES UNA REBAJA POR SER JOVEN A SECAS, que fue la primera lectura. El
#: extremo de `Lat11 Ano11 Def7` --empate arriba pero sin cuarto criterio-- sale
#: ajustado a los 24 igual que a los 25. Lo que la edad cambia es el precio del
#: cuarto criterio, no el listón entero.
#:
#: LO QUE SEPARÓ LAS DOS LECTURAS. «Se suman las dos rebajas por debajo de 25» y
#: «el cuarto criterio vale 3 por debajo de 25» daban lo mismo en todo lo medido,
#: porque cada perfil con cuarto criterio tenía también empate arriba. El
#: mediocentro de `Jug11 Lat10 Pas7 Def6` tiene cuarto criterio y NO tiene
#: empate: rareza 22 contra un listón base de 25. Sumando daría 25-2 = 23 y
#: ajustaría; con el cuarto en 3 da 22 y afloja. Afloja.
#:
#: Y EL TAMAÑO ESTÁ ACOTADO POR ARRIBA: `Def9 Jug9 Lat8 Pas7` a los 24 --rareza
#: 21, dos puntos por debajo del listón en vez de uno-- sale AJUSTADO. La rebaja
#: extra es de exactamente uno.
#: (edad, perfil, lo que contestó Hattrick)
LA_EDAD_QUE_ABARATA_EL_CUARTO: list[tuple[int, dict[str, int], str]] = [
    # El defensa que destapó todo, barrido por edades. A los 21 manda el tope
    # duro, de 22 a 24 afloja, y de 25 en adelante ajusta.
    (
        21,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed=21 Def=9 Jug 8-10 Pas 7-9 Lat 6-9 Ano<=4 Por<=4",
    ),
    (
        22,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed21-23 Def=9 Jug 8-10 Pas 7-10 Lat 6-9 Ano<=5 Por<=5",
    ),
    (
        23,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed22-24 Def=9 Jug 8-10 Pas 7-10 Lat 6-9 Ano<=5 Por<=5",
    ),
    (
        24,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed23-25 Def=9 Jug 8-10 Pas 7-10 Lat 6-9 Ano<=5 Por<=5",
    ),
    (
        25,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed=25 Def=9 Jug 8-10 Pas 7-9 Lat 6-9 Ano<=4 Por<=4",
    ),
    (
        26,
        dict(defending=9, playmaking=9, winger=8, passing=8),
        "Ed=26 Def=9 Jug 8-10 Pas 7-9 Lat 6-9 Ano<=4 Por<=4",
    ),
    # Dos puntos por debajo del listón: la rebaja extra no llega.
    (
        24,
        dict(defending=9, playmaking=9, winger=8, passing=7),
        "Ed=24 Def=9 Jug 8-10 Pas 6-8 Lat 6-9 Ano<=4 Por<=4",
    ),
    # Empate arriba SIN cuarto criterio: la edad no le hace nada.
    (
        24,
        dict(defending=7, winger=11, scoring=11),
        "Ed=24 Lat=11 Ano 10-12 Jug<=4 Pas<=4 Def<=8 Por<=4",
    ),
    (
        25,
        dict(defending=7, winger=11, scoring=11),
        "Ed=25 Lat=11 Ano 10-12 Jug<=4 Pas<=4 Def<=8 Por<=4",
    ),
    # Cuarto criterio SIN empate arriba: el caso que separó las dos lecturas.
    (
        23,
        dict(defending=6, playmaking=11, winger=10, passing=7),
        "Ed22-24 Jug=11 Lat 9-11 Pas 6-9 Def 5-8 Ano<=5 Por<=5",
    ),
    (
        24,
        dict(defending=6, playmaking=11, winger=10, passing=7),
        "Ed23-25 Jug=11 Lat 9-11 Pas 6-9 Def 5-8 Ano<=5 Por<=5",
    ),
    (
        25,
        dict(defending=6, playmaking=11, winger=10, passing=7),
        "Ed=25 Jug=11 Lat 9-11 Pas 6-8 Def 5-7 Ano<=4 Por<=4",
    ),
]


@pytest.mark.parametrize("edad,niveles,esperado", LA_EDAD_QUE_ABARATA_EL_CUARTO)
def test_la_edad_que_abarata_el_cuarto(edad: int, niveles: dict[str, int], esperado: str) -> None:
    assert _pinta(criterios_de(edad, perfil(**niveles))) == esperado
