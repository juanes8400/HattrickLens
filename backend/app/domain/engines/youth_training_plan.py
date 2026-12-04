"""A quién poner en cada plaza cuando se entrenan DOS cosas a la vez.

2026-08-23, modelo dictado por el usuario. Hattrick juvenil entrena una cosa
principal y otra secundaria, y cada entrenamiento llega a un conjunto de
puestos del campo. Puestos, no habilidades: por eso «Lateral» y «Pases» se
cruzan en los extremos, y por eso la misma habilidad puede entrenarse por dos
caminos distintos («Lateral» y «Lateral (extremos y delanteros)»).

Dibujado como un diagrama de Venn con las dos bolas:

    A ∩ B   los puestos que reciben LOS DOS entrenamientos
    A − B   solo el principal
    B − A   solo el secundario
    fuera   ni uno ni otro

Y se llena en ese orden, sin volver atrás:

1. La intersección primero, que es la plaza más valiosa: doble ración. Ahí van
   los mejores de la cola del PRINCIPAL.
2. `A − B` sigue bajando por esa misma cola: los que venían detrás y no
   cupieron arriba.
3. `B − A` cambia de criterio. Se mira a los que quedaron fuera de las dos
   regiones anteriores y se les ordena por la habilidad SECUNDARIA: gente que
   no valía para lo principal pero sí puede valer para lo otro.
4. Lo que sobre va a los puestos que no entrenan nada.

Los cupos a media ración cuentan como plazas normales; lo único que cambia es
que se llenan al final de su región.
"""

from collections.abc import Callable, Container, Mapping, Sequence
from dataclasses import dataclass, field

from app.domain.engines.youth_skill_score import (
    PlayerNote,
)

#: Los once de una alineación juvenil. Ninguna región puede repartir más.
PLAZAS_DE_UNA_ALINEACION = 11

#: Cuántos caben de cada puesto, en el orden en que se rellenan las plazas que
#: ningún entrenamiento toca. El portero primero porque un once sin portero no
#: es un once; después el centro de la defensa, que es lo que suele quedar
#: fuera de los entrenamientos de banda.
PUESTOS_DE_UN_ONCE: tuple[tuple[str, int], ...] = (
    ("keeper", 1),
    ("central_defender", 3),
    ("inner_midfield", 3),
    ("forward", 3),
    ("wingback", 2),
    ("winger", 2),
)


#: El banquillo juvenil: un suplente por puesto, mas uno suelto. Se llena con
#: el MISMO criterio que el once --primero los puestos que reciben los dos
#: entrenamientos, luego los del principal, luego los del secundario, y al
#: final los que no reciben nada-- porque un suplente que entra recibe lo que
#: toque su puesto, y elegirlos por otro orden desperdicia esa entrada.
#:
#: 2026-08-24, pedido asi por el usuario.
#: Uno por puesto y nada mas: un suplente "extra" sin puesto no esta en
#: ninguna region, asi que no recibiria nada, y ocuparlo seria fingir una
#: plaza. Quien no cabe aqui se queda fuera, que es lo mismo pero dicho.
PUESTOS_DE_UN_BANQUILLO: tuple[str, ...] = (
    "keeper",
    "central_defender",
    "wingback",
    "inner_midfield",
    "winger",
    "forward",
)


#: Qué PUESTOS toca cada entrenamiento, y con cuánta ración. Los números salen
#: de `SLOT_CUPOS`; esto dice a qué puestos corresponden.
#:
#: 2026-08-23. Los dos casos con media ración están comprobados contra la wiki
#: de Hattrick: «Playmaking training trains the skill Playmaking for Inner
#: Midfielders and wingers (half rate)» y «Wing backs receive only half of the
#: training when trained in crossing». Los demás salen de que las cuentas del
#: usuario cuadran exactamente con este reparto: defensa 2 laterales + 3
#: centrales = 5, pases 3 medios + 2 extremos + 3 delanteros = 8, anotación 3
#: delanteros, balón parado los once.
#:
#: Si algún día uno resulta estar mal, se corrige AQUÍ y todo lo demás se
#: recalcula solo, es la única tabla del módulo con una opinión sobre las
#: reglas del juego.
#: Cada ENTRENAMIENTO --no cada habilidad-- con los puestos que toca. La
#: distincion importa: Hattrick entrena la misma habilidad por caminos
#: distintos, y cada camino llega a gente distinta. «Pases» no toca a ningun
#: defensa; «Pases (defensas y centro del campo completo)» si.
#:
#: 2026-08-23, dictado por el usuario. Los dos casos de media racion estan
#: comprobados contra la wiki de Hattrick (ver git). Si alguno cambia, se
#: corrige AQUI y todo lo demas se recalcula solo.
#: Los seis puestos, para escribir la tabla de abajo sin repetirse.
POR = "keeper"
DFC = "central_defender"
LAT = "wingback"
MED = "inner_midfield"
EXT = "winger"
DEL = "forward"

#: Cuanto de un entrenamiento le llega a cada puesto, en porcentaje.
#:
#: 2026-08-24, dictada por el usuario. Es la unica tabla del modulo con una
#: opinion sobre las reglas del juego: si algo cambia se corrige AQUI y todo
#: lo demas se recalcula solo.
#:
#: Los valores no se quedan en 100: Balon Parado da 125 al portero. La barra
#: de la pantalla se topea, el numero no.
TODOS = (POR, DFC, LAT, MED, EXT, DEL)

#: Lo que rinde «Individual» EN CADA HABILIDAD, en porcentaje.
#:
#: No es un solo numero, y ahi estaba el error: Anotacion entrena al 40% y
#: Pases al 100%. Un unico "ritmo de Individual" no puede describir eso.
#:
#: Fuente: estudio de glynzales, post #13 del hilo 17350846 (2020-07-13),
#: capturado en `docs/reference/ENTRENAMIENTO_INDIVIDUAL_JUVENIL.md`. Son
#: MEDICIONES de la comunidad con su margen, no cifras publicadas por
#: Hattrick, y por eso viven citadas y con fecha.
#:
#: El autor deja dos huecos declarados: Porteria ("?") y Balon parado
#: ("guess!"). El de Porteria lo cerro el usuario el 2026-08-26 --tambien 100%--
#: asi que ya no es conjetura nuestra. Ver `RITMO_INDIVIDUAL_DUDOSO`.
RITMO_INDIVIDUAL_POR_HABILIDAD: dict[str, float] = {
    "passing": 100.0,  # ±1
    "defending": 68.5,  # ±1
    "playmaking": 56.5,  # ±1
    "winger": 42.5,  # ±5
    "scoring": 40.0,  # ±1
    "set_pieces": 100.0,  # conjetura declarada por el autor; el usuario la da por buena
    "keeper": 100.0,  # el autor pone "?"; CONFIRMADO por el usuario el 2026-08-26
}

#: Lo que el estudio NO midio. Se lista para que nadie lo tome por medido, no
#: para dudar del numero: el valor de las dos es 100% y el usuario lo da por
#: bueno. Porteria salio de aqui el 2026-08-26 al confirmarla el; Balon parado
#: se queda porque su propio autor escribe "guess!" al lado.
RITMO_INDIVIDUAL_DUDOSO: frozenset[str] = frozenset({"set_pieces"})

#: La defensa de un PORTERO entrena mas que la de un jugador de campo: 82%
#: contra 68,5%. El autor avisa de que es **una sola observacion** (±10), asi
#: que es el dato mas fragil de toda la tabla.
RITMO_INDIVIDUAL_DEFENSA_DEL_PORTERO = 82.0


def _mismo(puestos: tuple[str, ...], cuanto: int) -> dict[str, int]:
    return dict.fromkeys(puestos, cuanto)


@dataclass(frozen=True)
class LineaDeEntrenamiento:
    """Una linea de la celda: que sube, cuanto, y --si se sortea-- con que
    probabilidad.

    `probabilidad` en None significa «esto pasa siempre», no «no se sabe». Es
    la diferencia entre un sorteo y un entrenamiento que sube dos cosas a la
    vez, y la pantalla la usa para poner o quitar el «(proba: N%)».
    """

    skill: str
    #: Sin el castigo del hueco secundario: lo aplica quien lo enseña, que es
    #: el unico que sabe en cual de los dos huecos esta esta plaza.
    ritmo: float
    probabilidad: int | None


@dataclass(frozen=True)
class Entrenamiento:
    """Un entrenamiento juvenil: que sube, a quien llega y cuanto le da."""

    codigo: str
    skill: str
    label: str
    #: Puesto -> porcentaje. Un puesto que no aparece no recibe nada.
    ritmos: dict[str, int]
    #: «Individual» es el unico entrenamiento que no entrena una habilidad
    #: fija: SORTEA una por jugador y partido, con una distribucion que
    #: depende del puesto en el que jugo mas minutos. Los demas suben siempre
    #: la misma y dejan esto en None. Puesto -> {habilidad: probabilidad}.
    distribucion_por_puesto: dict[str, dict[str, int]] | None = None
    #: Hay un entrenamiento que sube DOS habilidades a ritmos distintos:
    #: «Anotación y balón parado» da 60 de Anotación y 40 de Balón parado.
    #: Se declara una vez, bajo la primera, y aparece como variante de las dos.
    tambien_sube: str | None = None
    ritmos_de_la_otra: dict[str, int] | None = None

    def reparto_en(self, puesto: str) -> dict[str, int]:
        """La ruleta de esa plaza: habilidad -> probabilidad, en porcentaje.

        Un entrenamiento normal es una ruleta de una sola casilla al 100%, y
        decirlo asi deja que todo lo demas trate a los dos igual.
        """
        if self.distribucion_por_puesto is not None:
            return dict(self.distribucion_por_puesto.get(puesto, {}))
        return {self.skill: 100} if self.ritmos.get(puesto, 0) > 0 else {}

    def lineas_en(self, puesto: str) -> list["LineaDeEntrenamiento"]:
        """Lo que hay que ENSEÑAR en la celda de esa plaza, linea a linea.

        Es distinto de `reparto_en`, y a proposito. Aquella son PROBABILIDADES
        y suman 100 --de ella viven `skill_en` y `probabilidad_de_descubrir`--;
        esta son las lineas de la pantalla, que no siempre son un sorteo:

        - «Individual» sortea, asi que cada linea lleva su probabilidad.
        - «Anotación y balón parado» sube LAS DOS siempre, a ritmos distintos.
          Sus lineas van sin probabilidad: no hay nada que sortear, y poner un
          «(proba: 100%)» al lado de cada una mentiria sobre el mecanismo.
        - Los demas dan UNA linea, que es exactamente lo que se ve hoy.

        Mezclar los dos conceptos en `reparto_en` corrompia el sorteo: al
        añadirle la segunda habilidad de «Anotación y balón parado», la ruleta
        pasaba a sumar mas de 100 y `probabilidad_de_descubrir` devolvia
        numeros imposibles.
        """
        if self.distribucion_por_puesto is not None:
            reparto = self.reparto_en(puesto)
            return [
                LineaDeEntrenamiento(sk, ritmo_individual(puesto, sk), prob)
                for sk, prob in sorted(reparto.items(), key=lambda kv: (-kv[1], kv[0]))
            ]

        lineas: list[LineaDeEntrenamiento] = []
        propio = self.ritmos.get(puesto, 0)
        if propio > 0:
            lineas.append(LineaDeEntrenamiento(self.skill, float(propio), None))
        if self.tambien_sube:
            otra = (self.ritmos_de_la_otra or {}).get(puesto, 0)
            if otra > 0:
                lineas.append(LineaDeEntrenamiento(self.tambien_sube, float(otra), None))
        return lineas

    def skill_en(self, puesto: str, sin_saber: Container[str] | None = None) -> str:
        """Que habilidad sube este entrenamiento EN ESA PLAZA.

        Para todos menos «Individual» es la misma siempre. Para el hay que
        elegir una de la ruleta, y la que importa no es la mas probable a
        secas sino **la mas probable de las que todavia no sabemos**: la
        plaza esta ahi para descubrir, y anunciar una habilidad ya revelada
        no dice nada. Sin `sin_saber` cae en la mas probable del puesto.

        Los empates se rompen por nombre para que dos recargas no bailen.
        """
        reparto = self.reparto_en(puesto)
        if not reparto:
            return self.skill
        candidatas = {k: v for k, v in reparto.items() if sin_saber is None or k in sin_saber}
        if not candidatas:
            candidatas = reparto
        return max(candidatas.items(), key=lambda kv: (kv[1], kv[0]))[0]

    def probabilidad_de_descubrir(self, puesto: str, sin_saber: Container[str]) -> int:
        """Que posibilidad hay de que esta plaza destape algo, en porcentaje.

        Es la suma de la ruleta sobre las casillas que no conocemos. Un chico
        con todo revelado da 0 --la plaza se desperdicia en el-- y uno del que
        no se sabe nada da 100.

        **Hoy NADIE la llama, y conviene saber por que antes de enchufarla.**
        La cola de Individual la ordena `reparto_por_descubrimiento.cola_de_descubrimiento`
        contando cuantas habilidades no se saben, no con este numero. No es un
        descuido: esta funcion necesita un PUESTO, y cuando se ordena la cola
        todavia no se sabe en cual va a caer cada chico --el puesto lo reparte
        despues `youth_training_plan`--. Ademas satura: con la cantera tan a
        oscuras casi todos dan 100 en su mejor puesto, asi que no distingue a
        nadie, mientras que el conteo si.

        Donde SI serviria es en el reparto: no gastar la plaza de portero en
        alguien cuya Porteria ya se conoce. Eso es cambiar como se asignan los
        puestos, no como se ordena la cola, y esta sin hacer.
        """
        return sum(v for k, v in self.reparto_en(puesto).items() if k in sin_saber)

    def ritmo(self, puesto: str, skill: str | None = None) -> int:
        """Lo que recibe ese puesto. `skill` elige cual de las dos, si sube dos."""
        if skill is not None and skill == self.tambien_sube:
            return (self.ritmos_de_la_otra or {}).get(puesto, 0)
        return self.ritmos.get(puesto, 0)


ENTRENAMIENTOS: dict[str, Entrenamiento] = {
    e.codigo: e
    for e in (
        Entrenamiento("keeper", "keeper", "Portería", {POR: 100}),
        Entrenamiento("defending", "defending", "Defensa", {DFC: 100, LAT: 100}),
        Entrenamiento(
            "defending_wide",
            "defending",
            "Defensa (porteros, defensas y centro del campo completo)",
            _mismo((POR, DFC, LAT, MED, EXT), 80),
        ),
        Entrenamiento("playmaking", "playmaking", "Jugadas", {MED: 100, EXT: 50}),
        Entrenamiento("winger", "winger", "Lateral", {EXT: 100, LAT: 50}),
        Entrenamiento(
            "winger_forwards", "winger", "Lateral (extremos y delanteros)", {EXT: 60, DEL: 60}
        ),
        Entrenamiento("passing", "passing", "Pases", _mismo((MED, EXT, DEL), 100)),
        Entrenamiento(
            "passing_defenders",
            "passing",
            "Pases (defensas y centro del campo completo)",
            _mismo((DFC, LAT, MED, EXT), 80),
        ),
        Entrenamiento("scoring", "scoring", "Anotación", {DEL: 100}),
        Entrenamiento(
            "scoring_set_pieces",
            "scoring",
            "Anotación y balón parado",
            _mismo(TODOS, 60),
            tambien_sube="set_pieces",
            ritmos_de_la_otra=_mismo(TODOS, 40),
        ),
        Entrenamiento(
            "set_pieces",
            "set_pieces",
            "Balón parado",
            {POR: 125, DFC: 100, LAT: 100, MED: 100, EXT: 100, DEL: 100},
        ),
        #: El que descubre. Llega a los seis puestos, y en cada uno SORTEA la
        #: habilidad entre las que Hattrick considera utiles para ese puesto.
        #: Por eso un solo once puede tocar las siete, y por eso se siente
        #: lentisimo: un mediocentro saca Jugadas 39 veces de cada 100.
        #:
        #: La tabla sale de `docs/reference/ENTRENAMIENTO_INDIVIDUAL_JUVENIL.md`
        #: --revision comunitaria de 2023--. Es una ESTIMACION de la comunidad,
        #: no una regla publicada por Hattrick, y por eso vive citada y con
        #: fecha: si aparece una investigacion mejor se cambia AQUI y todo lo
        #: demas se recalcula solo.
        #:
        #: Cada fila suma 100. Ninguna habilidad esta excluida de antemano:
        #: todos los puestos pueden sacar Balon parado, y casi todos Pases.
        Entrenamiento(
            "individual",
            #: Sin habilidad fija: la elige `skill_en(puesto, sin_saber)`.
            "",
            "Individual",
            #: Se rellena abajo con una marca neutra de cobertura. Las
            #: velocidades reales siguen separadas por habilidad en la ruleta;
            #: no se colapsan en una media esperada.
            {},
            distribucion_por_puesto={
                POR: {"keeper": 40, "defending": 42, "set_pieces": 18},
                DFC: {"defending": 37, "playmaking": 27, "passing": 26, "set_pieces": 10},
                LAT: {
                    "defending": 32,
                    "playmaking": 18,
                    "passing": 17,
                    "winger": 23,
                    "set_pieces": 10,
                },
                MED: {"defending": 28, "playmaking": 39, "passing": 23, "set_pieces": 10},
                EXT: {
                    "defending": 15,
                    "playmaking": 20,
                    "passing": 21,
                    "winger": 34,
                    "set_pieces": 10,
                },
                DEL: {"passing": 26, "winger": 26, "scoring": 38, "set_pieces": 10},
            },
        ),
    )
}


def ritmo_individual(puesto: str, skill: str) -> float:
    """Lo que rinde «Individual» si en esa plaza sale esa habilidad.

    La unica excepcion por puesto es la defensa del portero, que rinde mas.
    """
    if skill == "defending" and puesto == POR:
        return RITMO_INDIVIDUAL_DEFENSA_DEL_PORTERO
    return RITMO_INDIVIDUAL_POR_HABILIDAD.get(skill, 0.0)


#: El codigo del entrenamiento que descubre. Aqui arriba para no repetir la
#: cadena en cada sitio que la necesita.
CODIGO_INDIVIDUAL = "individual"

#: «Individual» alcanza cualquier puesto. Estos 100 NO son una velocidad
#: promedio: son solamente una marca neutra de cobertura para que el reparto
#: sepa que todos los puestos entrenan. La velocidad y la probabilidad reales
#: permanecen separadas, habilidad por habilidad, en `lineas_en`. Colapsarlas
#: en un valor esperado volveria a mezclar dos magnitudes que el usuario pidio
#: expresamente no usar para decidir la formacion.
ENTRENAMIENTOS[CODIGO_INDIVIDUAL].ritmos.update({puesto: 100 for puesto, _ in PUESTOS_DE_UN_ONCE})

#: El hueco secundario rinde dos tercios de lo que rendiria ese mismo
#: entrenamiento puesto de principal. Si se repite EL MISMO entrenamiento,
#: Hattrick castiga esa segunda racion a la mitad: 2/3 x 1/2 = 1/3. Por eso
#: el total es 100% + 33,3% = 133,3%, no 150%. Dos entrenamientos distintos
#: que suben la misma habilidad no cuentan como repeticion.
SECUNDARIO_NORMAL = 2 / 3
CASTIGO_POR_REPETIR = 1 / 2
SECUNDARIO_DUPLICADO = SECUNDARIO_NORMAL * CASTIGO_POR_REPETIR


def factor_secundario(principal: str, secundaria: str) -> float:
    """Factor efectivo del hueco secundario.

    La identidad se compara por entrenamiento, no por habilidad producida:
    Lateral + Individual sigue siendo una pareja distinta aunque la ruleta de
    Individual elija Lateral; Pases + Pases sí es una repetición.
    """
    return SECUNDARIO_DUPLICADO if principal == secundaria else SECUNDARIO_NORMAL


#: Las variantes de cada habilidad, en el orden en que se declararon. La
#: primera es la forma "normal" y sirve de respaldo.
VARIANTES_POR_HABILIDAD: dict[str, list[str]] = {}
for _e in ENTRENAMIENTOS.values():
    if not _e.skill:
        continue  # «Individual» no es variante de ninguna: las sube todas.
    VARIANTES_POR_HABILIDAD.setdefault(_e.skill, []).append(_e.codigo)
    if _e.tambien_sube:
        VARIANTES_POR_HABILIDAD.setdefault(_e.tambien_sube, []).append(_e.codigo)


def _entrenamiento(clave: str) -> Entrenamiento:
    """Acepta el codigo de un entrenamiento o el de una habilidad a secas."""
    if clave in ENTRENAMIENTOS:
        return ENTRENAMIENTOS[clave]
    variantes = VARIANTES_POR_HABILIDAD.get(clave)
    if variantes:
        return ENTRENAMIENTOS[variantes[0]]
    raise KeyError(clave)


@dataclass(frozen=True)
class Cupo:
    """Una plaza concreta que reparte entrenamiento.

    `racion` es la del entrenamiento al que pertenece la plaza: 100 o 50. Los
    de 50 van al final de su región, nunca a otra región. `racion_pareja` solo
    se usa en la intersección, donde la misma plaza recibe de los dos y cada
    uno puede darle una ración distinta.
    """

    puesto: str
    racion: int
    racion_pareja: int = 0


@dataclass(frozen=True)
class Asignacion:
    """Un canterano, su plaza y qué entrenamiento le llega ahí."""

    player: str
    puesto: str
    region: str
    #: Lo que de verdad recibe, ya con el castigo del hueco secundario
    #: aplicado: la celda ensena el producto, no la casilla de la tabla.
    racion_principal: float
    racion_secundaria: float
    #: En qué peldaño venía, y de qué cola salió. Sin esto la pantalla enseña
    #: un nombre en una plaza y no hay forma de saber por qué está ahí.
    peldano: int = 9
    #: La habilidad por la que se le eligió: la principal en las dos primeras
    #: regiones, la secundaria en la tercera. En las plazas que no entrenan se
    #: enseña igualmente la principal, para poder comparar con los demás.
    elegido_por: str = ""
    #: Su edad hoy y lo que el ojeador dijo de ESA habilidad. Es el motivo de
    #: que esté en esa plaza, y sin verlo la lista es una lista de nombres.
    age_days_total: int = 0
    #: En que se puede convertir, en HTMS28. Es lo que la tabla enseña en vez
    #: de la edad --que va dentro de este numero-- desde el 2026-08-24.
    htms28_min: int = 0
    htms28_max: int = 0
    current: int | None = None
    maximum: int | None = None
    max_reached: bool = False

    @property
    def recibe_doble(self) -> bool:
        return self.racion_principal > 0 and self.racion_secundaria > 0


@dataclass
class PlanDeEntrenamiento:
    principal: str
    secundaria: str
    asignaciones: list[Asignacion] = field(default_factory=list)
    #: Los que no entraron en los once, con lo mismo que llevan los de dentro:
    #: en el banquillo tambien hace falta saber quien es cada uno.
    fuera: list[Asignacion] = field(default_factory=list)

    @property
    def con_doble(self) -> int:
        return sum(1 for a in self.asignaciones if a.recibe_doble)

    @property
    def doble_a_ciegas(self) -> int:
        """De los que reciben doble racion, a cuantos no se les sabe nada.

        No es un defecto del reparto: la cola los pone ahi a proposito, porque
        entrenar a un desconocido es lo que hace que se revele. Pero quien
        mira la cancha tiene derecho a saber cuanta de esa apuesta es a
        ciegas, que aqui suele ser casi toda.
        """
        return sum(
            1
            for a in self.asignaciones
            if a.recibe_doble and a.current is None and a.maximum is None and not a.max_reached
        )


REGION_AMBOS = "ambos"
REGION_SOLO_PRINCIPAL = "solo_principal"
REGION_SOLO_SECUNDARIA = "solo_secundaria"
REGION_SIN_ENTRENAMIENTO = "sin_entrenamiento"


#: Cuantas plazas hay de cada puesto en un once juvenil.
CUANTOS_DE_CADA: dict[str, int] = dict(PUESTOS_DE_UN_ONCE)


def cupos_de(clave: str) -> list[Cupo]:
    """Las plazas de un entrenamiento, de mas racion a menos.

    El orden importa: dentro de una region se reparten en este orden, asi que
    quien va primero en la cola cae en la plaza que mas recibe.
    """
    e = _entrenamiento(clave)
    plazas = [
        Cupo(puesto, e.ritmos[puesto])
        for puesto, _ in PUESTOS_DE_UN_ONCE
        for _ in range(CUANTOS_DE_CADA[puesto])
        if e.ritmos.get(puesto, 0) > 0
    ]
    # AQUI NO SE TOPA A ONCE, y es a proposito (2026-08-26, corregido con el
    # usuario). Lo que esta funcion describe es el ALCANCE del entrenamiento
    # --a que puestos llega-- y «Balón parado» llega a los seis: entrena a
    # todos los que juegan, sean quienes sean.
    #
    # Antes se recortaba aqui a once ordenando por racion, y con raciones
    # iguales el corte caia por orden de la lista: `PUESTOS_DE_UN_ONCE` acaba
    # en laterales y extremos, asi que «Balón parado» y «Anotación y balón
    # parado» perdian los DOS extremos y uno de los dos laterales. El cruce
    # con «Lateral» daba 1 en vez de 4, y la pantalla decia "Así 1 recibe las
    # dos cosas".
    #
    # El once lo impone la ALINEACION, no el entrenamiento, y ese tope ya
    # existe donde toca: `youth_training_plan` corta al llegar a `plazas`.
    return sorted(plazas, key=lambda c: -c.racion)


def mejor_variante(principal: str, skill_secundaria: str) -> str:
    """De todas las formas de entrenar esa habilidad, la que mas solapa.

    Es la pregunta que resuelve el ejemplo del usuario: con «Defensa» arriba,
    «Pases» a secas no toca a ningun defensa y la interseccion sale VACIA;
    «Pases (defensas y centro del campo completo)» la deja en cinco. Misma
    habilidad, mismo puesto en el ranking, y la diferencia entre cero y cinco.

    A igualdad de solape gana la forma normal, que es la primera declarada:
    sin motivo para complicarse, no se complica.
    """
    variantes = VARIANTES_POR_HABILIDAD.get(skill_secundaria)
    if not variantes:
        return skill_secundaria
    mejor, cuantos = variantes[0], -1
    for codigo in variantes:
        solape = len(_reparte_por_region(principal, codigo)[0])
        if solape > cuantos:
            mejor, cuantos = codigo, solape
    return mejor


def _reparte_por_region(
    principal: str, secundaria: str
) -> tuple[list[Cupo], list[Cupo], list[Cupo]]:
    """Las tres regiones del diagrama, cada una con sus plazas.

    Un puesto está en la intersección cuando los dos entrenamientos lo tocan.
    Se emparejan plaza a plaza: si «Pases» pone tres medios y «Jugadas» pone
    tres medios, son los mismos tres puestos y reciben doble. Y un puesto puede
    ser entero en un entrenamiento y medio en el otro, así que la plaza guarda
    las dos raciones.
    """
    de_a, de_b = cupos_de(principal), cupos_de(secundaria)
    sin_usar_b = list(de_b)

    ambos: list[Cupo] = []
    solo_a: list[Cupo] = []
    for cupo in de_a:
        pareja = next((c for c in sin_usar_b if c.puesto == cupo.puesto), None)
        if pareja is None:
            solo_a.append(cupo)
            continue
        sin_usar_b.remove(pareja)
        ambos.append(Cupo(cupo.puesto, cupo.racion, pareja.racion))
    return ambos, solo_a, sin_usar_b


def _orden_de_cola(jugadores: list[PlayerNote]) -> list[PlayerNote]:
    """La cola ya viene ordenada por los nueve peldaños; aquí solo se copia."""
    return list(jugadores)


def _orden_de_peldano(p: PlayerNote) -> tuple[int, int, int, int, str]:
    """La misma clave con la que `score_skills` ordena cada cola.

    Hace falta fuera de allí para poder mezclar DOS colas sin inventar un
    orden nuevo: peldaño, techo, edad de hoy, nivel actual y nombre.
    """
    return (p.priority, -(p.note or 0), p.age_days_total, -(p.current or 0), p.name)


#: LA TABLA «POR TECHO» (2026-12-02, hecha por el usuario en una hoja de
#: cálculo, celda a celda, y simulada con su cantera antes de programarla).
#: Cada canterano es un par: su techo en la habilidad del principal y en la
#: del secundario. «≤4/máx» junta el techo de 4 o menos y la habilidad que
#: Hattrick ya marca como terminada; «?» es un techo que nadie ha revelado.
TECHOS: tuple[str, ...] = ("8", "7", "6", "?", "5", "≤4/máx")
TECHO_QUE_NO_SUBE = "≤4/máx"

#: Cada plaza, por lo que da de cada entrenamiento: C(ompleto), P(arcial) o
#: N(inguno), principal primero. «CP» es el extremo con Lateral entero y Pases
#: al 80 %.
TIPOS_DE_PLAZA: tuple[str, ...] = ("CC", "CP", "CN", "PC", "PP", "PN", "NC", "NP", "NN")

#: Lo que aprovecha quien tiene un lado que ya no sube, en su orden: primero
#: las plazas que sólo dan lo que aprovecha, luego las mixtas, de las que dan
#: más de lo suyo a las que menos desperdician de lo otro (el reparo del caso
#: Gonzalo: con Lateral terminado no ocupa una plaza que da Lateral mientras
#: haya una de sólo Pases).
_UTILES_SIN_SECUNDARIO = ("CN", "PN", "CP", "CC", "PP", "PC")
_UTILES_SIN_PRINCIPAL = ("NC", "NP", "PC", "CC", "PP", "CP")
_UTILES_NORMALES = ("CC", "CP", "CN", "PC", "PP", "PN", "NC", "NP")


def pares_por_techo() -> list[tuple[str, str]]:
    """Las filas de la hoja, en su orden: para cada techo, del mejor al peor,
    primero el par consigo mismo, luego con los peores de secundario y luego
    con los peores de principal. (8,8), (8,7) … (8,≤4/máx), (7,8) … (≤4/máx,8),
    (7,7) … y al final (≤4/máx,≤4/máx)."""
    pares: list[tuple[str, str]] = []
    for i, techo in enumerate(TECHOS):
        pares.append((techo, techo))
        pares.extend((techo, peor) for peor in TECHOS[i + 1 :])
        pares.extend((peor, techo) for peor in TECHOS[i + 1 :])
    return pares


def orden_por_techo() -> dict[tuple[str, str, str], int]:
    """El número de cada casilla de la hoja: (techo principal, techo
    secundario, tipo de plaza) → paso, del 1 al 324.

    Primero, par a par y en el orden de las filas, las plazas que el par
    aprovecha. Después, en el mismo orden, las que no le dan nada: la de sin
    entrenamiento y las que sólo dan lo que ya no le sube.
    """
    pares = pares_por_techo()
    paso: dict[tuple[str, str, str], int] = {}
    n = 0
    for a, b in pares:
        if a == b == TECHO_QUE_NO_SUBE:
            utiles: tuple[str, ...] = ()
        elif b == TECHO_QUE_NO_SUBE:
            utiles = _UTILES_SIN_SECUNDARIO
        elif a == TECHO_QUE_NO_SUBE:
            utiles = _UTILES_SIN_PRINCIPAL
        else:
            utiles = _UTILES_NORMALES
        for tipo in utiles:
            n += 1
            paso[(a, b, tipo)] = n
    for a, b in pares:
        for tipo in TIPOS_DE_PLAZA:
            if (a, b, tipo) not in paso:
                n += 1
                paso[(a, b, tipo)] = n
    return paso


ORDEN_POR_TECHO = orden_por_techo()


def techo_de(nota: PlayerNote | None, terminada: bool) -> str:
    """El techo de un canterano en una habilidad, como lo cuenta la hoja.

    Sin la marca de terminado de Hattrick, un 7/7 sigue contando por su 7 (la
    regla de Ireneo). Sin lectura, o con el techo sin revelar, es «?».
    """
    if terminada or (nota is not None and nota.max_reached):
        return TECHO_QUE_NO_SUBE
    if nota is None or nota.note is None:
        return "?"
    if nota.note >= 8:
        return "8"
    if nota.note <= 4:
        return TECHO_QUE_NO_SUBE
    return str(nota.note)


def entrenamiento_util(
    plan: PlanDeEntrenamiento,
    cola_principal: Sequence[PlayerNote],
    cola_secundaria: Sequence[PlayerNote],
    *,
    tope_principal: Container[str] = frozenset(),
    tope_secundaria: Container[str] = frozenset(),
) -> float:
    """La función objetivo de la sugerencia (2026-12-03): cuánto entrenamiento
    cae en habilidades que todavía pueden subir.

    Por cada chico del once, la ración del principal que recibe si en esa
    habilidad su techo no es «≤4/máx», más la del secundario (ya rebajada a
    2/3, o a 1/3 si se repite) con la misma condición. No distingue subir un 5
    de subir un 7: eso lo decide la tabla «Por techo» al elegir quién entra.
    """
    nota_a = {p.name: p for p in cola_principal}
    nota_b = {p.name: p for p in cola_secundaria}
    total = 0.0
    for a in plan.asignaciones:
        n = a.player
        sube_a = techo_de(nota_a.get(n), n in tope_principal) != TECHO_QUE_NO_SUBE
        sube_b = techo_de(nota_b.get(n), n in tope_secundaria) != TECHO_QUE_NO_SUBE
        if a.racion_principal > 0 and sube_a:
            total += a.racion_principal
        if a.racion_secundaria > 0 and sube_b:
            total += a.racion_secundaria
    return round(total, 2)


def elegir_formas(
    principal: str,
    secundaria: str,
    util_de: Callable[[str, str], float],
) -> tuple[str, str]:
    """Qué forma de cada habilidad entrenar: la pareja que más entrenamiento
    útil da (2026-12-03, pedido del usuario).

    Hasta ese día el principal iba siempre en su forma normal y sólo se
    elegía la del secundario, la que más plazas compartía; «Pases (defensas y
    centro del campo completo)» de principal no se probaba nunca. Ahora se
    prueban todas, y a igualdad se queda la de siempre.
    """
    de_siempre = (principal, mejor_variante(principal, secundaria))
    candidatos = [de_siempre] + [
        (vp, vs)
        for vp in VARIANTES_POR_HABILIDAD.get(principal, [principal])
        for vs in VARIANTES_POR_HABILIDAD.get(secundaria, [secundaria])
        if vp != vs and (vp, vs) != de_siempre
    ]
    mejor, mejor_util = de_siempre, util_de(*de_siempre)
    for vp, vs in candidatos[1:]:
        util = util_de(vp, vs)
        if util > mejor_util:
            mejor, mejor_util = (vp, vs), util
    return mejor


def _tipo_de_plaza(racion: float, racion_pareja: float) -> str:
    def nivel(r: float) -> str:
        return "C" if r >= 100 else ("P" if r > 0 else "N")

    return nivel(racion) + nivel(racion_pareja)


#: Cuánto pesa cada punto de descubrimiento frente a la edad. Separar los dos
#: criterios en órdenes de magnitud es lo que los hace jerárquicos de verdad:
#: ninguna diferencia de edad puede volcar un punto de descubrimiento.
PESO_DEL_DESCUBRIMIENTO = 10_000
#: Un tope de días por encima de cualquier juvenil (17 años son 1.904), para
#: convertir «menos días» en «más puntos» sin números negativos.
DIAS_DE_SOBRA = 10_000


def _candidatos_de_relleno(
    cola_principal: Sequence[PlayerNote],
    cola_secundaria: Sequence[PlayerNote],
    cantera: Sequence[PlayerNote],
    ya_puestos: Container[str],
) -> list[PlayerNote]:
    """Quién puede ocupar una plaza sin entrenamiento, sin repetir a nadie.

    Las tres fuentes en orden --principal, secundaria, cantera-- y el primero
    que aparezca gana, que es el que trae la nota más relevante. La cantera va
    al final porque es la red de seguridad: lo que hace que el once llegue a
    once cuando las dos colas se quedan cortas.
    """
    vistos: set[str] = set()
    fuera: list[PlayerNote] = []
    for lista in (cola_principal, cola_secundaria, cantera):
        for p in lista:
            if p.name in ya_puestos or p.name in vistos:
                continue
            vistos.add(p.name)
            fuera.append(p)
    return fuera


def _habilidades_que_suben(*codigos: str) -> frozenset[str]:
    """Lo que los entrenamientos elegidos ya iluminan, para no contarlo dos veces.

    Si al chico le va a salir Lateral por el entrenamiento, que una plaza
    pueda destaparle Lateral no aporta nada nuevo. Es la misma regla que el
    usuario subrayó en `reparto_por_descubrimiento`.
    """
    salen: set[str] = set()
    for codigo in codigos:
        ent = ENTRENAMIENTOS.get(codigo)
        if ent is None:
            continue
        if ent.skill:
            salen.add(ent.skill)
        if ent.tambien_sube:
            salen.add(ent.tambien_sube)
    return frozenset(salen)


def _relleno_con_criterio(
    libres: list[str],
    candidatos: Sequence[PlayerNote],
    sin_revelar: Mapping[str, frozenset[str]] | None,
    principal: str,
    secundaria: str,
) -> list[tuple[PlayerNote, str]]:
    """A quién se le da cada plaza sin entrenamiento, y por qué.

    El orden de decisión, que es lo que pidió el usuario:

    1. **Lo que esa plaza puede destaparle.** La ruleta de «Individual» dice
       qué habilidades usa cada puesto, y ésa es la definición de «relevante
       para la posición»: no una lista aparte que se nos desparejaría, sino la
       tabla que ya gobierna el descubrimiento. De ahí se descuenta lo que los
       entrenamientos ya van a iluminar.
    2. **La edad**, más joven primero, entre los que iluminan lo mismo. Al que
       se va el año que viene, esa plaza le sirve de poco.

    Se resuelve con el emparejamiento ÓPTIMO y no por turnos, por el mismo
    motivo que en `reparto_por_descubrimiento`: quitarle el portero a quien más
    lo aprovecha puede costar más de lo que gana quien se lo queda.

    Sin `sin_revelar` no hay con qué juzgar, así que se cae al comportamiento
    de siempre: por orden de cola y la primera plaza libre.
    """
    from app.domain.engines.asignacion_optima import asignacion_maxima

    if not candidatos:
        return []
    if sin_revelar is None or not libres:
        return [(p, libres.pop(0) if libres else "") for p in candidatos]

    individual = ENTRENAMIENTOS.get(CODIGO_INDIVIDUAL)
    excluidas = _habilidades_que_suben(principal, secundaria)

    def vale(jugador: PlayerNote, plaza: tuple[int, str]) -> float:
        _, puesto = plaza
        ruleta = individual.reparto_en(puesto) if individual else {}
        tapadas = sin_revelar.get(jugador.name, frozenset())
        descubre = sum(
            p for skill, p in ruleta.items() if skill in tapadas and skill not in excluidas
        )
        juventud = max(0, DIAS_DE_SOBRA - jugador.age_days_total)
        return descubre * PESO_DEL_DESCUBRIMIENTO + juventud

    numeradas = list(enumerate(libres))
    pares = asignacion_maxima(list(candidatos), numeradas, vale)
    por_indice = {plaza[0]: jugador for jugador, plaza in pares}
    emparejados = [(por_indice[i], puesto) for i, puesto in numeradas if i in por_indice]

    # Quien no cogió plaza va detrás, por si quedan sillas sin puesto (el once
    # cuenta once asignaciones aunque alguna se quede sin dibujar).
    con_plaza = {j.name for j, _ in emparejados}
    return emparejados + [(p, "") for p in candidatos if p.name not in con_plaza]


def youth_training_plan(
    principal: str,
    secundaria: str,
    cola_principal: list[PlayerNote],
    cola_secundaria: list[PlayerNote],
    *,
    tope_principal: set[str] | None = None,
    tope_secundaria: set[str] | None = None,
    plazas: int = PLAZAS_DE_UNA_ALINEACION,
    cantera: Sequence[PlayerNote] = (),
    sin_revelar: Mapping[str, frozenset[str]] | None = None,
) -> PlanDeEntrenamiento:
    """El once propuesto: quién ocupa cada plaza y qué entrenamiento recibe.

    `cola_principal` y `cola_secundaria` son las listas que ya ordena
    `score_skills` por los nueve peldaños, cada una para SU habilidad. Aquí no
    se reordena nada: se van tomando por turnos.

    `cantera` es LA PLANTILLA JUVENIL ENTERA, y existe para poder llegar a
    once. Las colas no la contienen: cada una trae a los de SU habilidad, así
    que con un entrenamiento principal de ocho candidatos el once salía con
    ocho jugadores y tres sillas vacías, no por falta de chicos sino porque a
    los demás no se les miraba nunca. (2026-11-04, lo vio el usuario.)

    `sin_revelar` dice, por jugador, qué habilidades no se le conocen todavía
    y aún pueden subir. Es lo que permite dar criterio a las plazas que no
    entrena nadie; sin ella, esas plazas se reparten como antes, por orden.
    """
    ambos, solo_a, solo_b = _reparte_por_region(principal, secundaria)

    # El hueco secundario rinde menos, y lo que se ensena es lo que recibe.
    factor = factor_secundario(principal, secundaria)

    def _rebajado(racion: int) -> float:
        return round(racion * factor, 2)

    plan = PlanDeEntrenamiento(principal=principal, secundaria=secundaria)
    ya_puestos: set[str] = set()

    tope_a = tope_principal or set()
    tope_b = tope_secundaria or set()

    # Todos los canteranos conocidos, por si una cola se queda corta: una
    # plaza que entrena no puede quedarse vacia habiendo gente libre.
    todos = list(cola_principal) + [
        p for p in cola_secundaria if p.name not in {q.name for q in cola_principal}
    ]

    def vetados(region: str) -> set[str]:
        """Quien NO puede ocupar una plaza de esta region.

        El repuesto de arriba es lo que hacia falta vigilar: las colas ya
        vienen sin los que tocaron techo, pero al tirar de `todos` para no
        dejar una plaza vacia se podia colar alguien tapado justo en la
        habilidad que esa plaza entrena.

        En la doble, sólo quien tocó techo EN LAS DOS (2026-11-09). Era la
        unión: con tocar techo en una ya quedaba fuera, y una plaza doble le
        sigue dando la otra. Ver `_cola_doble`.
        """
        if region == REGION_AMBOS:
            return tope_a & tope_b
        if region == REGION_SOLO_PRINCIPAL:
            return tope_a
        if region == REGION_SOLO_SECUNDARIA:
            return tope_b
        return set()

    def siguiente(cola: list[PlayerNote], fuera: set[str]) -> PlayerNote | None:
        for p in cola:
            if p.name not in ya_puestos and p.name not in fuera:
                return p
        for p in todos:
            if p.name not in ya_puestos and p.name not in fuera:
                return p
        return None

    # De qué cola salió cada uno en la doble: la plaza se le dio por esa
    # habilidad, y es la que se enseña al lado de su nombre.
    origen_doble: dict[str, str] = {}

    def _cola_doble() -> list[PlayerNote]:
        """Quién entra en las plazas que reciben LOS DOS entrenamientos.

        CADA CHICO VALE POR SU MEJOR PELDAÑO DE LOS DOS (2026-11-09, decisión
        del usuario: «cuentan los dos por igual»). Hasta hoy esta región se
        llenaba con la cola del principal y nada más: con Pases + Lateral,
        Ireneo Rodríguez --Lateral 7/7 todavía sin la marca de terminado-- y
        Adolfo Velásquez empataban en Pases, desempataba la edad y la plaza
        que también entrena Lateral se la llevaba quien no lo necesitaba. La
        regla que lo motivó, dicha por él: un jugador «le debe ser programado
        su entrenamiento siempre y cuando no diga terminado».

        Dentro de un mismo peldaño, el orden de siempre: techo, edad de hoy,
        nivel actual y nombre. Ver `score_skills`.

        Desde el 2026-12-02 sólo la usa «Individual»: con lo demás manda la
        tabla «Por techo».

        MENOS CON «INDIVIDUAL», que se queda como estaba. Su cola no va por
        peldaños sino por cuántos topes ocultos tiene cada chico (ver
        `cola_de_descubrimiento`), y el peldaño que traen sus notas es el de
        una habilidad cualquiera: mezclarla por peldaño la desordenaría.
        """
        if CODIGO_INDIVIDUAL in (principal, secundaria):
            return list(cola_principal)
        mejor: dict[str, PlayerNote] = {}
        for cola, clave in ((cola_principal, principal), (cola_secundaria, secundaria)):
            for p in cola:
                actual = mejor.get(p.name)
                # Estricto: a igualdad, se queda la nota del principal.
                if actual is None or _orden_de_peldano(p) < _orden_de_peldano(actual):
                    mejor[p.name] = p
                    origen_doble[p.name] = clave

        # A IGUALDAD COMPLETA, EL PRINCIPAL PRIMERO. Es lo que había antes y
        # no hay razón para cambiarlo: la plaza doble entrena el principal
        # entero y el secundario a dos tercios.
        def clave_doble(p: PlayerNote) -> tuple[int, int, int, int, bool, str]:
            pel, techo, edad, nivel, nombre = _orden_de_peldano(p)
            del_secundario = origen_doble[p.name] != principal
            return (pel, techo, edad, nivel, del_secundario, nombre)

        return sorted(mejor.values(), key=clave_doble)

    #: Las plazas ya ocupadas, por identidad: dos plazas iguales (los dos
    #: extremos) son plazas distintas.
    ocupadas: set[int] = set()

    def coloca(
        cupos: list[Cupo], cola: list[PlayerNote], region: str, *, con_relleno: bool = True
    ) -> None:
        for cupo in cupos:
            if len(plan.asignaciones) >= plazas:
                return
            if id(cupo) in ocupadas:
                continue
            fuera = vetados(region)
            if con_relleno:
                elegido = siguiente(cola, fuera)
            else:
                elegido = next(
                    (p for p in cola if p.name not in ya_puestos and p.name not in fuera),
                    None,
                )
            if elegido is None:
                return
            ocupadas.add(id(cupo))
            ya_puestos.add(elegido.name)
            if region == REGION_AMBOS:
                elegido_por = origen_doble.get(elegido.name, principal)
            elif region == REGION_SOLO_SECUNDARIA:
                elegido_por = secundaria
            else:
                elegido_por = principal
            if region == REGION_AMBOS:
                r_principal: float
                r_secundaria: float
                r_principal, r_secundaria = cupo.racion, _rebajado(cupo.racion_pareja)
            elif region == REGION_SOLO_PRINCIPAL:
                r_principal, r_secundaria = cupo.racion, 0.0
            else:
                r_principal, r_secundaria = 0.0, _rebajado(cupo.racion)
            plan.asignaciones.append(
                Asignacion(
                    player=elegido.name,
                    puesto=cupo.puesto,
                    region=region,
                    racion_principal=r_principal,
                    racion_secundaria=r_secundaria,
                    peldano=elegido.priority,
                    elegido_por=elegido_por,
                    age_days_total=elegido.age_days_total,
                    htms28_min=elegido.htms28_min,
                    htms28_max=elegido.htms28_max,
                    current=elegido.current,
                    maximum=elegido.maximum,
                    max_reached=elegido.max_reached,
                )
            )

    # Con «Individual», el reparto de siempre; con todo lo demás, la tabla
    # «Por techo». `para_sin_entrenamiento` son los que la tabla manda a las
    # plazas que no entrenan nada: el puesto de cada uno lo decide después el
    # criterio de esas plazas (descubrir, y luego la edad).
    para_sin_entrenamiento: list[PlayerNote] | None = None
    if CODIGO_INDIVIDUAL in (principal, secundaria):
        coloca(ambos, _cola_doble(), REGION_AMBOS)
        coloca(solo_a, _orden_de_cola(cola_principal), REGION_SOLO_PRINCIPAL)
        coloca(solo_b, _orden_de_cola(cola_secundaria), REGION_SOLO_SECUNDARIA)
    else:
        # LA TABLA «POR TECHO» (2026-12-02). Sustituye a la escalera de la
        # 8.20.0, que salió del caso de Gonzalo Satizábal (Lateral 5/5
        # terminado, Pases 6/7) y que el usuario rehízo casilla a casilla.
        # Se recorre por número: en cada paso, los chicos de ese par que sigan
        # sin plaza toman las plazas libres de ese tipo. Entre dos del mismo
        # par, el menor primero (la prisa por salir se trata en otro lado).
        nota_a = {p.name: p for p in cola_principal}
        nota_b = {p.name: p for p in cola_secundaria}
        chicos: dict[str, PlayerNote] = {}
        for p in [*cola_principal, *cola_secundaria, *cantera]:
            chicos.setdefault(p.name, p)
        par_de = {
            n: (
                techo_de(nota_a.get(n), n in tope_a),
                techo_de(nota_b.get(n), n in tope_b),
            )
            for n in chicos
        }
        por_par: dict[tuple[str, str], list[str]] = {}
        for n in sorted(chicos, key=lambda n: (chicos[n].age_days_total, n)):
            por_par.setdefault(par_de[n], []).append(n)

        libres_de: dict[str, list[tuple[Cupo, str, float, float]]] = {}
        entrenan: dict[str, int] = {}
        for cupo in ambos:
            libres_de.setdefault(_tipo_de_plaza(cupo.racion, cupo.racion_pareja), []).append(
                (cupo, REGION_AMBOS, cupo.racion, _rebajado(cupo.racion_pareja))
            )
            entrenan[cupo.puesto] = entrenan.get(cupo.puesto, 0) + 1
        for cupo in solo_a:
            libres_de.setdefault(_tipo_de_plaza(cupo.racion, 0), []).append(
                (cupo, REGION_SOLO_PRINCIPAL, cupo.racion, 0.0)
            )
            entrenan[cupo.puesto] = entrenan.get(cupo.puesto, 0) + 1
        for cupo in solo_b:
            libres_de.setdefault(_tipo_de_plaza(0, cupo.racion), []).append(
                (cupo, REGION_SOLO_SECUNDARIA, 0.0, _rebajado(cupo.racion))
            )
            entrenan[cupo.puesto] = entrenan.get(cupo.puesto, 0) + 1
        sin_entrenamiento_libres = sum(
            max(0, cabidas - entrenan.get(puesto, 0)) for puesto, cabidas in PUESTOS_DE_UN_ONCE
        )

        para_sin_entrenamiento = []
        for (techo_a, techo_b, tipo), _ in sorted(ORDEN_POR_TECHO.items(), key=lambda x: x[1]):
            for n in por_par.get((techo_a, techo_b), []):
                if len(plan.asignaciones) + len(para_sin_entrenamiento) >= plazas:
                    break
                if n in ya_puestos:
                    continue
                if tipo == "NN":
                    if len(para_sin_entrenamiento) >= sin_entrenamiento_libres:
                        break
                    ya_puestos.add(n)
                    para_sin_entrenamiento.append(chicos[n])
                    continue
                if not libres_de.get(tipo):
                    break
                cupo, region, r_principal, r_secundaria = libres_de[tipo].pop(0)
                ya_puestos.add(n)
                # Se enseña la habilidad por la que la plaza le sirve: de las
                # que la plaza da, la de mejor techo; a igualdad, la principal.
                lados = []
                if r_principal > 0:
                    lados.append((TECHOS.index(techo_a), 0, principal, nota_a.get(n)))
                if r_secundaria > 0:
                    lados.append((TECHOS.index(techo_b), 1, secundaria, nota_b.get(n)))
                _, _, elegido_por, nota = min(lados, key=lambda x: (x[0], x[1]))
                quien = nota or chicos[n]
                plan.asignaciones.append(
                    Asignacion(
                        player=n,
                        puesto=cupo.puesto,
                        region=region,
                        racion_principal=r_principal,
                        racion_secundaria=r_secundaria,
                        peldano=quien.priority,
                        elegido_por=elegido_por,
                        age_days_total=quien.age_days_total,
                        htms28_min=quien.htms28_min,
                        htms28_max=quien.htms28_max,
                        current=quien.current,
                        maximum=quien.maximum,
                        max_reached=quien.max_reached or n in (tope_a | tope_b),
                    )
                )

    # Las plazas que no entrena ninguno de los dos: se deducen de lo que las
    # regiones NO ocuparon. Sin esto, quien cae ahi se quedaba sin puesto y en
    # la cancha no habia donde dibujarlo.
    usados: dict[str, int] = {}
    for a in plan.asignaciones:
        usados[a.puesto] = usados.get(a.puesto, 0) + 1
    libres: list[str] = []
    for puesto, cabidas in PUESTOS_DE_UN_ONCE:
        faltan = cabidas - usados.get(puesto, 0)
        libres.extend([puesto] * max(0, faltan))

    # LAS PLAZAS QUE NO ENTRENAN NADA TIENEN SU PROPIO CRITERIO (2026-11-04,
    # pedido del usuario). Hasta hoy eran un vertedero: se llenaban con lo que
    # quedara de la cola del principal, por orden, y el puesto era el primero
    # libre --`libres.pop(0)`--, sin mirar a quién se le daba.
    #
    # Son plazas que no suben ninguna habilidad, pero NO son inútiles: jugar un
    # puesto destapa lo que ese puesto usa, aunque no se esté entrenando. Así
    # que se reparten por lo que pueden iluminar, y entre los que iluminan lo
    # mismo manda la edad.
    if para_sin_entrenamiento is not None:
        for p in para_sin_entrenamiento:
            ya_puestos.discard(p.name)
        restantes = para_sin_entrenamiento
    else:
        restantes = _candidatos_de_relleno(cola_principal, cola_secundaria, cantera, ya_puestos)
    for jugador, puesto in _relleno_con_criterio(
        libres, restantes, sin_revelar, principal, secundaria
    ):
        if len(plan.asignaciones) >= plazas:
            break
        ya_puestos.add(jugador.name)
        plan.asignaciones.append(
            Asignacion(
                player=jugador.name,
                puesto=puesto,
                region=REGION_SIN_ENTRENAMIENTO,
                racion_principal=0.0,
                racion_secundaria=0.0,
                peldano=jugador.priority,
                # Sin entrenamiento no hay habilidad "suya", pero se enseña la
                # principal: es lo que permite compararlo con los que sí entrenan.
                elegido_por=principal,
                age_days_total=jugador.age_days_total,
                htms28_min=jugador.htms28_min,
                htms28_max=jugador.htms28_max,
                current=jugador.current,
                maximum=jugador.maximum,
                max_reached=jugador.max_reached,
            )
        )

    # El banquillo, con el MISMO criterio que el once: primero los puestos que
    # reciben los dos entrenamientos, luego los del principal, luego los del
    # secundario, y al final los que no reciben nada. Un suplente que entra
    # recibe lo que toque su puesto, asi que el orden importa igual.
    racion_de: dict[str, tuple[str, float, float]] = {}
    for cupo in ambos:
        racion_de.setdefault(
            cupo.puesto, (REGION_AMBOS, cupo.racion, _rebajado(cupo.racion_pareja))
        )
    for cupo in solo_a:
        racion_de.setdefault(cupo.puesto, (REGION_SOLO_PRINCIPAL, cupo.racion, 0.0))
    for cupo in solo_b:
        racion_de.setdefault(cupo.puesto, (REGION_SOLO_SECUNDARIA, 0.0, _rebajado(cupo.racion)))

    # Constante, aunque viva dentro de la funcion: es el orden en que se
    # leen las regiones, y no cambia.
    ORDEN = (  # noqa: N806
        REGION_AMBOS,
        REGION_SOLO_PRINCIPAL,
        REGION_SOLO_SECUNDARIA,
        REGION_SIN_ENTRENAMIENTO,
    )
    banquillo = sorted(
        PUESTOS_DE_UN_BANQUILLO,
        key=lambda puesto: ORDEN.index(racion_de.get(puesto, (REGION_SIN_ENTRENAMIENTO, 0, 0))[0]),
    )

    for puesto in banquillo:
        region, r_a, r_b = racion_de.get(puesto, (REGION_SIN_ENTRENAMIENTO, 0.0, 0.0))
        cola = cola_secundaria if region == REGION_SOLO_SECUNDARIA else cola_principal
        elegido = siguiente(_orden_de_cola(cola), vetados(region))
        if elegido is None:
            # Esta silla no, pero las siguientes puede que si. Las sillas se
            # recorren por region y cada region veta a quien ya toco techo en
            # lo que ella entrena, asi que las de abajo vetan a menos gente y
            # la ultima no veta a nadie. Cortar aqui dejaba fuera del
            # banquillo justo a quien solo cabia mas abajo (2026-10-05,
            # reportado por el usuario: canteranos que no salian ni de
            # suplentes aunque cupieran).
            continue
        ya_puestos.add(elegido.name)
        plan.fuera.append(
            Asignacion(
                player=elegido.name,
                puesto=puesto,
                region=region,
                racion_principal=r_a,
                racion_secundaria=r_b,
                peldano=elegido.priority,
                elegido_por=(secundaria if region == REGION_SOLO_SECUNDARIA else principal),
                age_days_total=elegido.age_days_total,
                htms28_min=elegido.htms28_min,
                htms28_max=elegido.htms28_max,
                current=elegido.current,
                maximum=elegido.maximum,
                max_reached=elegido.max_reached,
            )
        )

    # Y los que no caben ni en el banquillo: sin puesto ni racion, pero en la
    # lista, que sigue siendo gente de la academia.
    plan.fuera.extend(
        Asignacion(
            player=p.name,
            puesto="",
            region=REGION_SIN_ENTRENAMIENTO,
            racion_principal=0.0,
            racion_secundaria=0.0,
            peldano=p.priority,
            elegido_por=principal,
            age_days_total=p.age_days_total,
            htms28_min=p.htms28_min,
            htms28_max=p.htms28_max,
            current=p.current,
            maximum=p.maximum,
            max_reached=p.max_reached,
        )
        for p in cola_principal
        if p.name not in ya_puestos
    )
    return plan
