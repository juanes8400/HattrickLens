"""Los criterios que Hattrick usa en su Comparador de Transferencias.

QUÉ ES ESTO. Dado un jugador --edad y sus siete habilidades-- devuelve la lista
de criterios con la que Hattrick buscaría ventas parecidas. No es nuestra idea
de «parecido»: es la suya, reproducida.

DE DÓNDE SALE. De preguntárselo al juego. El Comparador tiene un panel «Editar
búsqueda» que acepta un perfil cualquiera --edad y las siete habilidades, exista
el jugador o no-- y devuelve los criterios que él mismo calcula. El 2026-10-10 se
sondeó con unas 520 consultas de perfiles sintéticos, moviendo un eje cada vez y
buscando por bisección dónde salta cada regla. Los datos crudos están en
`docs/reference/sondeo-comparador/`, y la procedencia y el método en
`docs/reference/CRITERIOS_DEL_COMPARADOR.md`.

CUÁNTO SE LE CREE. Las pruebas de `test_criterios_hattrick.py` fijan 55 casos
contra lo que contestó Hattrick, no contra este módulo. Quince de esos casos se
predijeron A CIEGAS --la regla escrita primero, la consulta después-- y acertaron
los quince, en una tanda de perfiles que el modelo no había visto nunca. Antes de
eso, la misma prueba ciega daba 8 de 15: cada fallo está anotado en los datos
crudos junto a la regla que lo arregló, porque saber por dónde falló importa
tanto como la regla.

POR QUÉ ASÍ Y NO AJUSTANDO. `AGENTS.md` prohíbe sacar fórmulas ajustándolas
contra la plantilla del propietario. Aquí no se ajusta nada: se le pregunta la
regla al juego, que es la fuente general que esa norma exige, y los perfiles
sondeados son inventados. Los jugadores propios sólo sirvieron para abrir la
página.

QUÉ NO SE SABE. Está marcado en el código con `DESCONOCIDO`. Lo que no se
sondeó no se extrapola.

CADUCIDAD. Hattrick cambió este comparador al menos una vez sin publicar qué
--temporada 69, 30 de julio de 2018-- y la única explicación oficial que existe
es de 2009 y ya estaba desfasada cuando la leímos. Esta tabla puede quedarse
vieja igual. Por eso se guarda la fecha del sondeo y los datos en bruto: para
poder repetirlo y comparar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

#: Las seis habilidades, en el orden en que Hattrick decide DE QUÉ TIPO es el
#: jugador cuando dos valen lo mismo.
#:
#: Se midió por eliminación --las seis a 12, se mira cuál manda, se pone a cero
#: la ganadora y se repite-- y luego empate a empate, que es lo que vale: con
#: Lateral 10 y Portería 10 sale extremo, con Anotación 10 y Portería 10 sale
#: delantero, con Jugadas 10 y Portería 10 sale mediocentro, y con Defensa 12
#: y Jugadas 12 sale defensa.
#:
#: LA PRIMERA MEDIDA PUSO LA PORTERÍA TERCERA Y ERA FALSO. Salió de que con
#: todo a 12 gana el portero y de que con Portería 11 y Defensa 11 también.
#: Las dos cosas las explica el sesgo de `_umbral_de_portero`, no el desempate:
#: medido de uno en uno, la Portería pierde el empate contra Jugadas.
#:
#: Y SU SITIO EN ESTA TUPLA NO HACE NADA, que es distinto de que la medición no
#: valga. `_tipo` saca la Portería de la lista y la compara aparte, así que
#: moverla de tercera a quinta no cambia ni un caso de los 236 del banco --se
#: comprobó quitándola, con `cuanto_sostiene_cada_regla.py`--. Lo que la
#: medición sostiene es el `>` ESTRICTO de `_tipo`: con Jugadas 10 y Portería
#: 10 sale mediocentro. Se deja quinta para que la tupla cuente el orden
#: medido, no porque el código lo lea.
ORDEN_LLANO: tuple[str, ...] = (
    "winger",
    "scoring",
    "defending",
    "playmaking",
    "keeper",
    "passing",
)

#: Balón parado. Sólo entra en la plantilla del portero: se comprobó que un
#: jugador de campo con 0, con 12 y con 20 recibe criterios idénticos.
BALON_PARADO = "set_pieces"

#: La plantilla de cada tipo de jugador: qué habilidades mira Hattrick y en qué
#: orden las desempata. El tipo lo da la habilidad dominante.
#:
#: Se midió dos veces, con el resto del perfil a 0 y con el resto a 10, y salió
#: el mismo orden las dos veces: la plantilla depende sólo de quién domina.
PLANTILLAS: dict[str, tuple[str, ...]] = {
    "keeper": ("keeper", "defending", BALON_PARADO, "winger", "scoring", "playmaking"),
    "defending": ("defending", "passing", "playmaking", "winger", "scoring", "keeper"),
    "playmaking": ("playmaking", "passing", "defending", "winger", "scoring", "keeper"),
    "winger": ("winger", "playmaking", "passing", "defending", "scoring", "keeper"),
    "passing": ("winger", "passing", "playmaking", "defending", "scoring", "keeper"),
    "scoring": ("scoring", "passing", "winger", "playmaking", "defending", "keeper"),
}

#: La cola --lo que recibe tope-- va en orden del corte salvo en el mediocentro,
#: que tiene el suyo y manda la Defensa al final. Lo explica `_puestos`.
COLA_POR_TIPO: dict[str, tuple[str, ...]] = {
    "playmaking": ("passing", "winger", "defending", "scoring", "keeper", "playmaking"),
}

#: La habilidad que da el tipo va SIEMPRE la primera, aunque otra tenga más
#: nivel. Sólo se nota en el pasador: con Pases 16 y todo lo demás a cero, el
#: primer criterio es «Lateral = nulo». Clavar el Lateral es lo que separa a un
#: pasador de un extremo de verdad.


#: QUE HABILIDADES PUEDEN SER CRITERIO, por tipo. Las demas reciben tope
#: siempre, valgan lo que valgan. Medido levantando cada habilidad a 9 sobre
#: una dominante de 12 y mirando si sale como criterio o como tope:
#:
#:   portero    -> Defensa, Balon parado     (ni Jugadas, Lateral, Anotacion)
#:   defensa    -> Pases, Jugadas, Lateral    (ni Anotacion ni Porteria)
#:   jugadas    -> Defensa, Lateral, Pases, Anotacion  (nunca Porteria)
#:   lateral    -> Defensa, Jugadas, Pases, Anotacion  (nunca Porteria)
#:   anotacion  -> Jugadas, Lateral, Pases             (ni Porteria ni Defensa)
#:
#: Tiene sentido futbolistico: a un central no se le compara por Anotacion, a
#: un delantero no se le compara por Defensa, y a NADIE de campo por Porteria.
#: Lo del defensa se midio el 2026-10-12 barriendo su Porteria de 5 a 13 con
#: Defensa 18 --y de 5 a 7 con Defensa 12--: nunca llega a ser criterio, solo
#: le sube el techo. La primera medicion lo daba como elegible y era falso;
#: hacia que al defensa con algo de Porteria se le clavara como SEGUNDO
#: criterio, que es el error mas gordo que podia cometer aqui.
#: Es la lista de «secondary, tertiary and quartile skills» que el post de 2009
#: decia que se elegia por tipo de jugador, sin decir cual era.
#:
#: Explica el ultimo agujero que quedaba: tres jugadores reales con Anotacion 5
#: a los que Hattrick trataba distinto. No era el nivel, era el tipo.

#: EL ORDEN PARA DESEMPATAR NO ES EL MISMO QUE EL DE LA LISTA. En el extremo,
#: Anotacion pesa como si fuera el cuarto puesto --por delante de Defensa--
#: aunque en la lista de topes salga detras. Sale de una rejilla de 4x4 con
#: Lateral 10 y Pases 7 fijos, moviendo Jugadas y Anotacion de 5 a 8: los
#: dieciseis ordenes se reproducen con Anotacion en la posicion 3 y ninguno
#: con ella en la 4.
#:
#: Donde no se midio se usa la plantilla tal cual.
#: Se expresa como PESO por habilidad y no como lista, porque dos pueden pesar
#: lo mismo: en el extremo, Defensa y Anotacion comparten el tercer puesto y
#: entre ellas desempata el nivel. Eso reproduce a la vez la rejilla de 4x4
#: --donde Anotacion adelanta a Jugadas-- y un extremo real de Lateral 15,
#: Defensa 13 y Jugadas 11, donde Defensa adelanta a Jugadas.
#:
#: ESTE ORDEN ES UN AJUSTE, NO LA REGLA DE HATTRICK, y eso esta demostrado.
#: Ningun vector de pesos por habilidad puede reproducir lo medido el
#: 2026-10-11, porque lo medido no es un orden: depende del conjunto.
#:
#:   Extremo con Lateral 16 y todo lo demas a 9
#:     Pases, Anotacion            -> Pases, Anotacion
#:     Pases, Anotacion, Defensa   -> ANOTACION, Pases, Defensa
#:
#: Las mismas dos habilidades, los mismos niveles, y meter una tercera le da
#: la vuelta a su orden. Un `sorted` por clave no puede hacer eso, y tampoco
#: una lista por puesto ni una asignacion a huecos: las tres fallan la misma
#: pareja de casos. En el mediocentro pasa igual: con Jugadas 16, Pases 10 y
#: Anotacion 11 manda la Anotacion --haria falta que pesara 2-- pero con
#: Pases 7, Defensa 9 y Anotacion 8 manda Pases por delante de Anotacion
#: --haria falta que pesara 3--.
#:
#: Que queda en pie: el ajuste clava los 146 casos de la prueba, incluidas
#: las 24 fichas reales de la plantilla y la rejilla de 4x4. Falla en una
#: familia sintetica --tres habilidades secundarias juntas entre 7 y 9, con
#: alguna a cero-- que esta anotada entera en fase-a.txt, FASE Q. Mientras no
#: aparezca el mecanismo de verdad, esto es lo que hay, dicho como lo que es.
ORDEN_DE_IMPORTANCIA: dict[str, dict[str, int]] = {
    "winger": {
        "winger": 0,
        "playmaking": 1,
        "passing": 2,
        "defending": 3,
        "scoring": 3,
        "keeper": 5,
    },
    # EL MEDIOCENTRO TAMBIEN LE DA A LA ANOTACION EL PESO DE LA DEFENSA, y eso
    # estaba medido en FASE Q desde el 2026-10-11 y se habia quedado sin
    # escribir. Se destapo con Jugadas 16, Lateral 5 y Anotacion 5: Hattrick
    # lista «Anotacion = insuficiente» segunda y el Lateral tercero, y con la
    # Anotacion en el cuarto puesto de la plantilla salia al contrario.
    #
    # Las fronteras que lo fijan: con Pases 10, la Anotacion adelanta con 11 y
    # el Lateral necesita 12; con Lateral 7, la Anotacion empata y gana; con
    # Defensa 7, el Lateral necesita 8. Al reves que en el extremo, aqui el
    # empate entre Defensa y Anotacion lo gana la DEFENSA.
    "playmaking": {
        "playmaking": 0,
        "passing": 1,
        "defending": 2,
        "scoring": 2,
        "winger": 3,
        "keeper": 5,
    },
    # EL EXTREMO CON DEFENSA DE VERDAD USA OTRA LISTA, y esto es lo que cierra
    # la familia de contraejemplos de FASE Q, que llevaba dos dias descartando
    # «cualquier orden por clave».
    #
    # El texto de 2009 dice que el sistema «checks which player type is
    # compared» y que entonces «a set of secondary tertiary and quartile skills
    # are chosen», ordenado por «the initial order having importance». O sea:
    # una lista inicial POR TIPO, y un orden total dentro de ella. Lo que no
    # dice es cuantos tipos hay. Si un extremo con Defensa de verdad es un TIPO
    # DISTINTO de un extremo sin ella, la permutacion deja de ser imposible:
    # son dos listas, no una lista que se contradice.
    #
    # MEDIDO EL 2026-10-12, dos barridos de la Defensa sobre el extremo:
    #
    #   Lat16 Pas9 Ano9 Def 4-8  -> Lat Pas Ano   (la Defensa al monton)
    #   Lat16 Pas9 Ano9 Def 9    -> Lat ANO PAS Def
    #   Lat16 Pas9 Ano9 Def 10   -> Lat Ano Def Pas
    #   Lat16 Pas9 Ano9 Def 11   -> Lat Def Ano Pas
    #
    #   Lat16 Pas7 Ano7 Def 4-6  -> Lat Pas Ano   (la Defensa al monton)
    #   Lat16 Pas7 Ano7 Def 7    -> Lat ANO PAS Def
    #   Lat16 Pas7 Ano7 Def 8    -> Lat Ano Def Pas
    #   Lat16 Pas7 Ano7 Def 9    -> Lat Def Ano Pas
    #
    # EL SEGUNDO BARRIDO ES UNA PREDICCION CUMPLIDA, y es lo que separa esta
    # explicacion de un ajuste: el giro no cae en un nivel fijo --no es «Def
    # 9»-- sino justo donde la Defensa ENTRA EN EL CONJUNTO, que con Anotacion
    # 7 es el 7 y con Anotacion 9 es el 9.
    #
    # Esta lista reproduce los nueve ordenes de arriba y las seis filas de
    # FASE Q que se habian quedado sin explicar, incluida la que tira la
    # Anotacion al monton con las cuatro candidatas presentes.
    "winger_con_defensa": {
        "winger": 0,
        "playmaking": 1,
        "scoring": 2,
        "passing": 3,
        "defending": 4,
        "keeper": 5,
    },
    # Y EL MEDIOCENTRO TAMBIEN TIENE DOS, en el sentido contrario: con Defensa
    # de verdad la Anotacion BAJA en vez de subir. Tiene sentido --un
    # mediocentro con Defensa es defensivo, y a uno defensivo la Anotacion le
    # importa menos-- y esta medido en cuatro barridos del 2026-10-12 con la
    # frontera a los dos lados en tres de ellos:
    #
    #   Jug16 Pas7  Ano8  -> gira en Def 5   (4 da Ano Pas, 5 da Pas Ano)
    #   Jug16 Pas9  Ano10 -> gira en Def 7   (6 da Ano Pas, 7 da Pas Ano)
    #   Jug16 Pas12 Ano13 -> gira en Def 10  (9 da Ano Pas, 10 da Pas Ano)
    #   Jug16 Lat8  Ano8  -> gira en Def 5
    #
    # EL UMBRAL ES «Defensa >= Anotacion - 3», y eso NO es un ajuste de los
    # cuatro: en los tres primeros la Anotacion era Pases+1, asi que
    # «Def >= Pases-2» encajaba igual de bien. El cuarto barrido los separa: sin
    # Pases, «Pases-2» daria umbral -2 y giraria siempre, y Hattrick gira en 5.
    "playmaking_con_defensa": {
        "playmaking": 0,
        "passing": 1,
        "defending": 2,
        "scoring": 3,
        "winger": 3,
        "keeper": 5,
    },
}

#: Cuanto puede quedarse atras la Defensa del mediocentro y seguir mandando
#: sobre la Anotacion. Medido en los cuatro barridos de arriba.
DEFENSA_QUE_BAJA_LA_ANOTACION = 3


#: Las tres que tiene que haber elegido Hattrick para que al extremo le toque
#: la otra lista. NO BASTA QUE ENTRE LA DEFENSA: el banco lo tumbo. Siete casos
#: ya medidos --entre ellos «Lat14 Pas13 Jug12 Def11» y «Lat18 Def12 Ano11»--
#: se rompen si la lista cambia con la Defensa a secas, y los siete tienen en
#: comun que la ANOTACION no esta en el conjunto. Con las tres dentro, los
#: siete vuelven y los nueve ordenes nuevos siguen saliendo.
EXTREMO_COMPLETO = frozenset({"passing", "defending", "scoring"})


def _lista_de_importancia(tipo: str, conjunto: list[str], niveles: dict[str, int]) -> str:
    """Cual de las listas iniciales le toca, con el conjunto ya elegido."""
    if tipo == "winger" and set(conjunto) >= EXTREMO_COMPLETO:
        return "winger_con_defensa"
    if tipo == "playmaking" and "defending" in conjunto:
        # LA DEFENSA TIENE QUE ESTAR EN EL CONJUNTO, igual que en el extremo.
        # Medido el 2026-10-12 con «Jug16 Pas8 Lat8 Ano8 Def5»: ahi la Defensa
        # se va al monton --no la eligen-- y Hattrick lista «Pas, Ano, Lat», que
        # es la lista NORMAL. Sin esta condicion el umbral se cumplia (5 >= 5) y
        # salia la otra, con el Lateral delante de la Anotacion.
        defensa = max(0, niveles.get("defending", 0))
        anotacion = max(0, niveles.get("scoring", 0))
        # CON EL SUELO DE LA ENTRADA, que no es un parche: una Defensa de 4 no
        # es criterio de nada, y sin el suelo «Jug16 Def4 Lat5 Ano5» giraria
        # --umbral 2-- cuando Hattrick lo deja en «Jug, Ano, Lat». Con el suelo
        # salen los cinco perfiles medidos.
        if defensa >= max(ENTRADA_TERCERO, anotacion - DEFENSA_QUE_BAJA_LA_ANOTACION):
            return "playmaking_con_defensa"
    return tipo


EXCLUIDAS: dict[str, frozenset[str]] = {
    "keeper": frozenset({"playmaking", "winger", "scoring"}),
    "defending": frozenset({"scoring", "keeper"}),
    "playmaking": frozenset({"keeper"}),
    "winger": frozenset({"keeper"}),
    "passing": frozenset({"keeper"}),
    "scoring": frozenset({"keeper", "defending"}),
}

#: Y UNA EXCLUSION QUE DEPENDE DEL NIVEL. Al extremo, la Defensa no le es
#: criterio si no llega al nivel de la Anotacion. Medido el 2026-10-12 con
#: Lateral 16 y 18:
#:
#:   Lat18 Ano12 Def 7..11  ->  la Defensa solo sube de techo, no entra
#:   Lat18 Ano12 Def 12     ->  entra, y la Anotacion le cede el segundo puesto
#:   Lat18 Ano9  Def 5..8   ->  no entra
#:   Lat18 Ano9  Def 9      ->  entra
#:
#: Y NO es simetrico: con la Defensa arriba, la Anotacion entra siempre.
#:
#:   Lat18 Def12 Ano 9, 10, 11, 12  ->  la Anotacion entra en los cuatro
#:
#: Tampoco es general: al mediocentro --donde la Anotacion tambien comparte
#: peso con la Defensa-- no le pasa; con Jugadas 18 y Anotacion 12, una Defensa
#: 9 es criterio. Ni al defensa con su Lateral. Es del extremo y de esa pareja.
#:
#: Esto explica cuatro de los seis contraejemplos de FASE Q que se quedaron sin
#: explicar: con Lateral 16, «Pases 9 Anotacion 8 Defensa 7» no saca criterio
#: de la Defensa y «Pases 9 Anotacion 7 Defensa 8» si.
#:
#: LA REGLA VIVE EN `_fuera`, no aqui. Hasta el 2026-10-18 habia ademas una
#: constante `DEFENSA_DEL_EXTREMO_PIDE_LA_ANOTACION = True` que NADIE leia: ni
#: el motor, ni los tests, ni la ablacion. La medida es buena y se queda escrita;
#: el `True` se fue. Una constante muerta es peor que no tenerla, porque invita a
#: creer que hay un interruptor donde no lo hay --la leccion de FASE AC, y la
#: misma por la que se quito `UMBRAL_CON_EMPATE_ARRIBA` en AP12--.


#: EL LATERAL DEL MEDIOCENTRO PIDE MAS QUE LOS DEMAS. Entra como criterio con
#: 7, o con 5 si la Anotacion llega a 5 y la Defensa no pasa de 4. Medido el
#: 2026-10-12 en unas noventa celdas:
#:
#:   Jug 12,14,16,18,20 + Pas9, Lateral de 4 a 9  -> cinco filas iguales, 7
#:   Jug16 + Def10,      Lateral de 4 a 8         -> 7
#:   Jug16 + Ano10,      Lateral de 4 a 8         -> 5
#:   Jug16 Lat5 Def0,  Anotacion de 4 a 9         -> entra desde Ano 5
#:   Jug16 Lat5 Ano10, Defensa   de 4 a 9         -> deja de entrar en Def 5
#:   Jug16 Lat5 Ano14, Defensa   de 4 a 9         -> igual
#:
#: El 5 de la Anotacion y el 4 de la Defensa son justo las fronteras de SER
#: CRITERIO: el Lateral del mediocentro entra barato cuando la Anotacion es
#: criterio y la Defensa no. Es la lectura de mediocentro OFENSIVO, y por eso
#: se escribe, pero sigue siendo una regla local, no el mecanismo: el porque
#: esta en la hipotesis de los PUESTOS, en CRITERIOS_DEL_COMPARADOR.md.
LATERAL_DEL_MEDIO_SIN_AYUDA = 7

#: Y cuanto hueco tiene que haber a la dominante para que el Lateral cuente
#: como PERIFERICO. Son CINCO niveles, con la frontera medida a los dos lados
#: el 2026-10-12: con el Lateral en 6 y nada mas, entra hasta Jugadas 11 y se
#: cae desde Jugadas 12. Lo explica `_fuera`.
HUECO_QUE_HACE_PERIFERICO = 5


def _corta(tipo: str, niveles: dict[str, int]) -> tuple[frozenset[str], list[str], int]:
    """El corte: qué queda fuera, en qué orden quedan las demás y cuántas entran.

    Está aquí fuera y no dentro de `_puestos` porque el DIAL también lo necesita:
    las exclusiones de segunda vuelta --las de `_fuera_con_defensa`-- cambian la
    rareza, y si `rareza` no las ve cuenta una habilidad que Hattrick acaba de
    tirar al montón. Se vio con «Jug16 Lat8 Ano8 Def5» y «Def6»: contando la
    Anotación dan rareza 26 y salen holgados, y Hattrick los da AJUSTADOS. Sin
    ella dan 24 y 24 contra un listón de 25, y con Def7 dan 25 y sí afloja, que
    es justo lo medido.

    El corte usa sólo la plantilla y los niveles, así que no depende del dial ni
    de los pesos: puede llamarse desde los tres sitios sin recursión.
    """
    plantilla = PLANTILLAS[tipo]

    def clave_de_corte(h: str) -> tuple[int, int]:
        # EL CORTE ES POR NIVEL, y la plantilla solo desempata. Ensayado por
        # `nivel - posicion` durante dos dias: coincidia en todo lo medido
        # hasta «Jug16 Pas8 Ano6 Def5», donde Hattrick se queda con la
        # Anotacion 6 y tira la Defensa 5 --por nivel sale asi, y por
        # `nivel - posicion` sale al contrario, porque la Defensa va antes en
        # la plantilla--. El caso que hizo adoptar el otro corte --un
        # mediocentro con Pases, Defensa, Lateral y Anotacion los cuatro a 11,
        # donde se queda con la Defensa y el Lateral-- sale igual por nivel,
        # porque alli los cuatro EMPATAN y manda la plantilla.
        return (-niveles.get(h, 0), plantilla.index(h))

    def vuelta(fuera: frozenset[str]) -> tuple[list[str], int]:
        ordenadas = [h for h in sorted(plantilla, key=clave_de_corte) if h not in fuera]
        cuantos = PUESTOS_DE_IDENTIDAD
        if len(ordenadas) > cuantos:
            cuarto = max(0, niveles.get(ordenadas[cuantos], 0))
            companera = max(0, niveles.get(plantilla[1], 0))
            if cuarto >= CUARTO_QUE_ENTRA_SOLO or (
                cuarto >= ENTRADA_TERCERO and companera <= COMPANERA_QUE_CIERRA_EL_CUARTO
            ):
                cuantos += 1
        return ordenadas, cuantos

    fuera = _fuera(tipo, niveles)
    ordenadas, cuantos = vuelta(fuera)
    # SEGUNDA VUELTA. Hay exclusiones que sólo valen si la Defensa ha ENTRADO en
    # el conjunto, y eso no se sabe hasta haber cortado. Se corta otra vez con
    # ellas puestas; no hay bucle porque la segunda vuelta nunca mete a nadie,
    # sólo quita. Y «ha entrado» incluye el umbral de entrada: una Defensa de 4
    # ocupa sitio pero sale con TOPE, no como criterio, y sin eso «Jug16 Def4
    # Lat5 Ano5» --medido-- perdía la Anotación que Hattrick lista segunda.
    entro = "defending" in ordenadas[:cuantos]
    if entro and max(0, niveles.get("defending", 0)) >= ENTRADA_TERCERO:
        extra = _fuera_con_defensa(tipo, niveles)
        if extra - fuera:
            fuera = fuera | extra
            ordenadas, cuantos = vuelta(fuera)
    return fuera, ordenadas, cuantos


def _fuera_con_defensa(tipo: str, niveles: dict[str, int]) -> frozenset[str]:
    """Lo que se cae SOLO si la Defensa ha entrado en el conjunto.

    Son dos reglas en espejo, y las dos salieron de releer las catorce celdas de
    «la entrada del cuarto» por HABILIDAD en vez de por nivel. El nivel no las
    explicaba: con Lat16 Def9, unos Pases 7 se caen y una Anotacion 5 entra, que
    es al reves de cualquier umbral.

    EL EXTREMO pierde los PASES si no alcanzan a la Anotacion:

        Lat16 Def9 Ano8 Pas 5,6,7 -> «Def, Ano» y los Pases al monton
        Lat16 Def9 Ano8 Pas 8,9   -> los Pases entran
        Lat16 Pas8 Ano9 Def7      -> los Pases ENTRAN por debajo de la Anotacion

    El tercero es el que ata la guarda: alli la Defensa esta excluida --7 < 9-- y
    sin Defensa en el conjunto la regla no se dispara. Sin esa guarda, este caso
    ya medido se rompe, y por eso la regla se habia descartado el mismo dia.

    EL MEDIOCENTRO pierde la ANOTACION si no SUPERA al Lateral:

        Jug16 Lat8 Ano8 Def 5,6,7 -> «Lat, Def» y la Anotacion al monton
        Jug16 Lat9 Ano6 Def5      -> «Lat, Def», idem
        Jug16 Lat5 Ano9 Def6      -> «Ano, Def» y el LATERAL al monton
        Jug16 Def4 Lat5 Ano5      -> «Ano, Lat»: sin Defensa, no se dispara
        Jug16 Pas8 Lat8 Ano8 Def5 -> «Pas, Ano, Lat»: la Defensa se cae del
                                      corte, asi que tampoco se dispara

    Los dos ultimos son los que exigen que la guarda sea la PERTENENCIA y no
    «Defensa >= 5»: en el quinto la Defensa llega a 5 y no entra.
    """
    if tipo == "winger":
        anotacion = max(0, niveles.get("scoring", 0))
        if anotacion >= ENTRADA_TERCERO and max(0, niveles.get("passing", 0)) < anotacion:
            return frozenset({"passing"})
    if tipo == "playmaking" and max(0, niveles.get("scoring", 0)) <= max(
        0, niveles.get("winger", 0)
    ):
        return frozenset({"scoring"})
    return frozenset()


def _fuera(tipo: str, niveles: dict[str, int]) -> frozenset[str]:
    """Las habilidades que no pueden ser criterio para este jugador."""
    fuera = EXCLUIDAS[tipo]
    # LA ANOTACION NECESITA CINCO; A LAS DEMAS LES BASTA TRES. Medido el
    # 2026-10-12 poniendo una sola companera a la dominante:
    #
    #   Lat16 Ano3 / Ano4 -> tope ; Ano5 -> «Anotacion = insuficiente»
    #   Jug16 Ano4        -> tope ; Ano5 -> criterio
    #   Lat16 Def3, Def4, Jug3, Jug4, Pas3, Pas4 -> criterio los seis
    #   Ano16 Lat4, Jug4 ; Def16 Pas4, Jug4      -> criterio los cuatro
    #
    # Es de la habilidad, no del tipo: pasa igual en el extremo y en el
    # mediocentro, y es lo mismo que ya pedia de tercera.
    if niveles.get("scoring", 0) < ENTRADA_TERCERO:
        fuera |= {"scoring"}
    # Y LA TAPADERA SOLO MUERDE SI LA ANOTACION ES CRITERIO. Con Lateral 16,
    # Defensa 3 y Anotacion 4, la Defensa 3 SI es criterio: una Anotacion que
    # no llega a 5 no tapa a nadie. Medido tambien con Ano2, Def4 y Def6.
    if (
        tipo == "winger"
        and "scoring" not in fuera
        and niveles.get("defending", 0) < niveles.get("scoring", 0)
    ):
        fuera |= {"defending"}
    if tipo == "playmaking" and niveles.get("winger", 0) < LATERAL_DEL_MEDIO_SIN_AYUDA:
        ofensivo = (
            niveles.get("scoring", 0) >= ENTRADA_TERCERO
            and niveles.get("defending", 0) < ENTRADA_TERCERO
        )
        # Y LA REGLA SOLO SE APLICA DONDE SE MIDIO: la rejilla tenia la
        # dominante entre 12 y 20, o sea muy por encima del Lateral. Con un
        # mediocentro plano --Jugadas 7 y Pases, Defensa, Lateral y Anotacion
        # los cuatro a 6-- el Lateral SI es criterio, y ahi el Lateral no es
        # una habilidad periferica: es codominante. Fuera del dominio medido no
        # se excluye nada, y EL HUECO SON CINCO NIVELES, con la frontera medida
        # a los dos lados el 2026-10-12: con el Lateral en 6 y NADA MAS, entra
        # hasta Jugadas 11 y se cae desde Jugadas 12. Con Jugadas 12, un Lateral
        # de 7 entra y uno de 5 no.
        #
        # NO ES EL UMBRAL DEL LATERAL, que sigue siendo 7. Cambiarlo a 6 rompe
        # las noventa celdas de la rejilla de FASE S --«Jug16 Pas9 Lat6» NO le
        # da criterio al Lateral-- y el banco lo dio por bueno porque no
        # cosechaba esas pruebas. Lo cazaron ellas.
        #
        # Y POR QUE NO SE VEIA: la rejilla tenia la dominante de 12 a 20 y este
        # barrido la tiene de 7 a 16. Los dos conjuntos de medidas no se
        # solapaban en la dominante, y la frontera caia en el hueco entre ellos.

        hueco = niveles.get("playmaking", 0) - HUECO_QUE_HACE_PERIFERICO
        periferico = niveles.get("winger", 0) < hueco
        if not ofensivo and periferico:
            fuera |= {"winger"}
    return fuera


#: CUANDO DOS PESAN LO MISMO, QUIEN VA DELANTE. Solo hace falta donde dos
#: habilidades comparten peso, y eso hoy solo pasa en el extremo, entre la
#: Defensa y la Anotacion. Lo gana la Anotacion, y esta medido cuatro veces
#: --con las dos a 6, a 8, a 10 y a 13 sobre un Lateral 16-- mas un quinto
#: caso de perfil realista: Lateral 15, Jugadas 12, Defensa 11, Anotacion 11,
#: que lista la Anotacion tercera y la Defensa cuarta.
#:
#: Ojo: en el mediocentro, donde la Anotacion tambien pesa como la Defensa, el
#: empate lo gana la DEFENSA. Por eso esto va por tipo y no es una regla sola.
DESEMPATE: dict[str, tuple[str, ...]] = {
    "winger": ("winger", "playmaking", "passing", "scoring", "defending", "keeper"),
}

#: Por debajo de esto, una habilidad no es criterio de identidad: cae al montón
#: de los techos. El segundo puesto entra antes que el tercero, y el portero
#: antes que nadie: a su Defensa le basta un 2 donde al resto le hacen falta 3.
#: El techo que le ponen mientras no entra es siempre la entrada menos uno.
#:
#: DESCONOCIDO: EL UMBRAL DEL TERCERO NO ES ABSOLUTO. Medido el 2026-10-12: con
#: Lateral 16 y Anotación 14, una Defensa de 3 a 8 nunca llega a ser criterio
#: --sólo le sube el techo-- y con Lateral 12 y Anotación 8 la Defensa entra
#: justo al empatar con la segunda, en 8. Pero con Lateral 10 y Pases 7 la
#: Jugadas 5 sí entra, dos niveles por debajo de la segunda. Depende de lo que
#: tenga por encima, y la regla no se ha sacado. El 5 de aquí es el ajuste que
#: mejor encaja: le cuesta 1 de 60 en los tres filtros de `transfersearch` y 4
#: de 60 en la cadena entera. Las medidas están en fase-a.txt, FASE R.
ENTRADA_SEGUNDO = 3
ENTRADA_SEGUNDO_PORTERO = 2
ENTRADA_TERCERO = 5

#: A partir de aquí el tercer puesto deja de ser banda y pasa a ser suelo.
SUELO_DEL_TERCERO = 11

#: Y si la primera no pasa de aquí, un tercero que la alcance no llega a ser
#: criterio: recibe techo. Lo explica `_tercero`. Medido en las cuatro casillas
#: que lo rodean el 2026-10-12: con la primera en 5 y la tercera en 5 sale
#: techo; con las dos en 6 sale banda; con la primera en 5 y la tercera en 4 la
#: tercera no entra siquiera; y con la primera en 5 y la tercera en 6 se
#: reordenan los puestos y la tercera pasa a ser PRIMERA. Ese último caso dice
#: algo más: el dominio de esta regla es UNA casilla, porque `nivel > tope` no
#: puede darse sin que el orden cambie, y `nivel < tope` lo recoge la entrada
#: del tercero. La regla es, en los hechos, «primera 5 y tercera 5».
PRIMERA_QUE_NO_SOSTIENE_TERCERO = 5

#: Y UN NIVEL MÁS ARRIBA LA PRIMERA NO LO DESTRUYE, SÓLO LO COMPRIME: con la
#: primera en 6 la banda del tercero se corta en ella --«Defensa entre
#: insuficiente y aceptable» con Lateral 6, Pases 13 y Defensa 6-- y de 7 en
#: adelante no se corta en absoluto. Barrido el 2026-10-12 con la primera y la
#: tercera igualadas en 6, 7, 8, 9, 10 y 12: sólo el 6 corta. Que la segunda
#: esté en 8 o en 20 no cambia nada, así que esto depende de la PRIMERA y no
#: del hueco que la segunda abre sobre ella.
PRIMERA_QUE_CORTA_AL_TERCERO = 6

#: Y a partir de aquí el CUARTO puesto cambia de banda estrecha a banda ancha.
CUARTO_CON_BANDA_ANCHA = 8

#: El segundo puesto deja de ir clavado si él mismo llega aquí...
#: Y el portero, otra vez, mucho antes: su Defensa va clavada hasta 6 y con
#: banda desde 7, barrido entero del 1 al 9.
SEGUNDO_CON_BANDA = 10
SEGUNDO_CON_BANDA_PORTERO = 7
#: ...o si el tercero llega aquí. Lo decía ya el texto de 2009: «lo mismo
#: ocurre si la tercera es alta». El umbral son siete, y eso no lo decía.
TERCERO_QUE_ABRE_AL_SEGUNDO = 7
#: ...o si EMPATA CON LA PRIMERA, pero sólo desde aquí. Barrido el 2026-10-12
#: con la primera y la segunda igualadas y sin tercera que estorbe: en 6 y en 7
#: la segunda sale clavada, y en 8 y en 9 sale banda. Antes esto no tenía
#: umbral y descansaba en un solo caso, el (8,8,6), que cae justo encima de la
#: frontera y por eso no la enseñaba.
EMPATE_QUE_ABRE_AL_SEGUNDO = 8
#: ...Y LA CUARTA TAMBIEN LA ABRE, pero hace falta que la SEGUNDA sea alta.
#: Esto lo dice la fuente de 2009, y yo lo habia dado por refutado midiendo el
#: rincon equivocado: «The same happen if the third skill is high or if the
#: third and fourth skills are quite high and secondary is high».
#:
#: Mis dos barridos de refutacion tenian la segunda en SIETE --Lateral 10,
#: Pases 7, Jugadas 5, Anotacion de 4 a 8; y Lateral 8, Pases 7, Jugadas 6,
#: Defensa de 4 a 7-- y con la segunda en 7 la regla no se dispara, asi que los
#: dos salieron clavados y me parecio que la regla no existia.
#:
#: Rejilla del 2026-10-12 con Lateral 16 de primera: con la segunda en 8 y en 9
#: la cuarta en 4 deja la segunda clavada y la cuarta en 5 la abre; con la
#: segunda en 6 y en 7 no la abre ni con la cuarta en 6. Y no depende de la
#: primera: con la segunda en 8 y la cuarta en 5 abre igual con la primera en
#: 12, en 16 y en 20.
CUARTA_QUE_ABRE_AL_SEGUNDO = 5

#: LA ENTRADA DEL CUARTO PUESTO, que era lo ultimo que quedaba sin regla.
#:
#: De 6 en adelante entra siempre. EN 5 ENTRA SOLO SI LA SEGUNDA HABILIDAD DE
#: LA PLANTILLA no pasa de 7. Medido el 2026-10-12 con un mediocentro de
#: Jugadas 16 y Defensa 5 de cuarta, barriendo los Pases --que son la segunda
#: de su plantilla--:
#:
#:   Pas 5, 7      -> la Defensa 5 ENTRA  (y tambien con Anotacion 10 o 13)
#:   Pas 8, 9, 12  -> la Defensa 5 al monton
#:   Def 6 o 7     -> entra con los Pases en 9 y en 12
#:
#: NO ES «la segunda de los criterios» NI «el hueco a la tercera»: las dos se
#: midieron y las dos cayeron. Con la Anotacion 13 de segunda la Defensa 5
#: entra igual, y con Pases 8 y Anotacion 8 --hueco 3 a la tercera-- no entra.
#:
#: Y ES LA SEGUNDA DE LA PLANTILLA, no «los Pases»: al extremo de Lateral 16,
#: Defensa 9 y Pases 8 le entra una Anotacion de 5, y la segunda de su
#: plantilla son las Jugadas, que valen 0. Si la regla mirase los Pases, esa
#: Anotacion no entraria.
CUARTO_QUE_ENTRA_SOLO = 6
COMPANERA_QUE_CIERRA_EL_CUARTO = 7
SEGUNDO_ALTO_PARA_LA_CUARTA = 8

#: El umbral de la cuarta para el DIAL es otro, y va aparte: un cuarto criterio
#: de identidad baja el liston de la rareza dos puntos desde 6.
CUARTA_QUE_BAJA_EL_LISTON = 6
#: Y un cuarto criterio de identidad baja el umbral del dial DOS puntos. Sale
#: de la rejilla fina de la tercera contra la cuarta: con Defensa 12 y Pases 10
#: fijos, (Jug 6, Lat 6) sale ajustado y (Jug 6, Lat 7) holgado, y entre los
#: dos solo hay un punto de rareza.
REBAJA_POR_CUARTO_CRITERIO = 2
#: Y HASTA LOS 24 ESA MISMA REBAJA VALE UNO MAS. Medido el 2026-10-26 con un
#: mediocentro de Jugadas 11, Lateral 10, Pases 7 y Defensa 6 --cuarto criterio
#: SIN empate arriba, rareza 22 contra un liston base de 25--: a los 23 y a los
#: 24 AFLOJA, y a los 25 AJUSTA. Con la rebaja en 2 el liston seria 23 y los
#: tres saldrian ajustados.
#:
#: Tiene sentido: a los 24 todavia no ha habido temporadas para cuatro
#: habilidades de verdad, asi que un jugador que ya las tiene encaja en menos
#: moldes que el mismo jugador con 25.
#:
#: NO ES UNA REBAJA POR SER JOVEN A SECAS. El extremo de Lateral 11, Anotacion
#: 11 y Defensa 7 --empate arriba pero SIN cuarto criterio-- sale ajustado a
#: los 24 igual que a los 25. Lo que cambia con la edad es el precio del cuarto
#: criterio, no el liston entero.
REBAJA_POR_CUARTO_CRITERIO_JOVEN = 3
#: Y a partir de aqui el cuarto criterio vuelve a valer 2. Es la SEGUNDA
#: frontera de edad del dial, encima del tope duro de `EDAD_QUE_APRIETA_TODO`:
#: 21 y por debajo aprieta a la fuerza, de 22 a 24 el cuarto criterio pesa mas,
#: y de 25 en adelante manda la rareza con el precio normal.
EDAD_QUE_ABARATA_EL_CUARTO = 25

#: Balón parado del portero: banda ancha hasta 15, y de 16 en adelante un suelo
#: fijo que no depende del nivel. La anchura sigue al dial, como todo lo demás:
#: con balón parado 9, un portero holgado recibe 6-12 y uno ajustado 7-11.
BP_BANDA_MAXIMA = 15
BP_SUELO_FIJO = 14
BP_SEMIANCHO_HOLGADO = 3
BP_SEMIANCHO_AJUSTADO = 2

#: EL DIAL. Hattrick afloja toda la búsqueda a la vez --la edad, la anchura del
#: tercer puesto y los techos-- cuando el jugador es raro, que es lo que
#: declararon en 2009: buscar el equilibrio entre precisión y resultados
#: suficientes.
#:
#: La medida se despejó de las parejas frontera. Para la primera y la segunda
#: cuenta el nivel entero; de la tercera en adelante, sólo lo que pase de seis.
#: Y sólo cuentan las cuatro primeras: con seis habilidades a 9 sigue ajustado.
#:
#: Cuentan LAS HABILIDADES DE SU PLANTILLA, no las seis de campo. Importa en el
#: portero por los dos lados: su balón parado SÍ entra --con Portería 12 y
#: Defensa 8, pasar el balón parado de 0 a 15 abre la búsqueda-- mientras que
#: el balón parado de un jugador de campo no cambia absolutamente nada.
#: El umbral NO es el mismo para todos. Medido con la primera clavada en 14 y
#: barriendo la segunda: extremo, delantero y medio saltan los tres en 27,
#: mientras que el defensa salta en 25 --comprobado con Jugadas y con Pases de
#: segunda, para descartar que fuera la habilidad y no el tipo-- y el portero
#: en 21. Tiene sentido: cuanto más raro es el puesto, antes hay que ensanchar.
UMBRAL_POR_TIPO: dict[str, int] = {
    "keeper": 21,
    "defending": 25,
    "playmaking": 27,
    "winger": 27,
    "passing": 27,
    "scoring": 27,
}
#: Una primera habilidad de 17 afloja ella sola, con segunda o sin ella.
PRIMERA_QUE_AFLOJA_SOLA = 17
#: Y CON LAS DOS PRIMERAS EMPATADAS el umbral baja a 25, sea el tipo que sea.
#: Medido con Lateral y Anotación a la par: rareza 25 afloja y 24 no, mientras
#: que el mismo extremo con la segunda por debajo necesitaba 27. Tiene sentido:
#: un jugador con dos habilidades iguales arriba encaja en menos moldes.
#: EL EMPATE ARRIBA RESTA UNO AL LISTON DE LA PAREJA; no lo capa en 26, que es
#: lo que parecia con las medidas que habia. Lo separo «Lat11 Ano11 Pas8 Jug5»:
#: rareza 24, afloja, y con un tope de 26 saldria ajustado --el liston de la
#: pareja (extremo, anotacion) ya es 25--. Restando uno da 24 y afloja.
#:
#: Las dos medidas viejas salen igual con las dos lecturas, y por eso no se via:
#:   Lat12 Ano12 Pas7  rareza 25, afloja -> 25-1 = 24, o min(25,26) = 25
#:   Lat12 Pas12 Ano7  rareza 25, ajusta -> 27-1 = 26, o min(27,26) = 26
REBAJA_POR_EMPATE_ARRIBA = 1
#: EL BALÓN PARADO DEL PORTERO NO DISPUTA PUESTO: suma aparte.
#:
#: Cuenta para la rareza --con Portería 14 y Defensa 6, un balón parado de 9
#: deja la búsqueda ajustada y uno de 13 la abre-- pero NO compite con la
#: Portería ni con la Defensa por los dos primeros puestos. Lo segundo es el
#: arreglo del 2026-11-04 y lo fuerzan dos medidas que sólo se diferencian en
#: la Defensa:
#:
#:   Por 14 Def 6 BP 13  ->  HOLGADO
#:   Por 14 Def 4 BP 13  ->  AJUSTADO
#:
#: Las dos llevan el mismo balón parado, así que la Defensa entera tiene que
#: estar en la cuenta en las dos --con 6 afloja y con 4 no-- y por tanto el
#: balón parado no puede haberle quitado el puesto. El modelo viejo, con el
#: balón parado disputando el segundo puesto, NO TIENE DESCUENTO que dé esas
#: dos a la vez: si adelanta a la Defensa las dos salen iguales, y si no la
#: adelanta su aportación es la misma en las dos. Eran los siete fallos del
#: rincón `Por 14` que arrastraba `portero-cerrado.txt` desde el 2026-10-26.
#:
#: SU DESCUENTO PROPIO SON CINCO --el mismo umbral de entrada que gobierna
#: todo lo demás-- y ADEMÁS paga el peaje del tercer puesto, así que aporta
#: `max(0, nivel - 5 - 6)`. Lo fijan las mismas dos medidas: con Por 14 Def 6,
#: que son 20 contra un listón de 21, un balón parado de 13 tiene que aportar
#: 1 o 2; y con Por 14 Def 4, que son 18, no puede aportar 3.
#:
#: LO QUE LAS VEINTE OBSERVACIONES NO SEPARAN: un descuento propio de 6 en vez
#: de 5 también las da todas. La consulta que lo separa es **Por 14, Def 6,
#: BP 12**, que con 5 sale HOLGADO y con 6 AJUSTADO.
DESCUENTO_DEL_BALON_PARADO = 5
#: Y DE 16 ARRIBA AFLOJA ÉL SOLO, como una primera de 17. Medido: `Por 8 Def 0`
#: ajusta con el balón parado en 11, 12, 13 y 14 y AFLOJA en 16, con una
#: Portería de 8 que sumando no llega ni de lejos al listón. Es la misma
#: frontera que la pantalla ya tenía medida --`BP_BANDA_MAXIMA = 15`: de 16
#: arriba el criterio deja de ser una banda y pasa a ser un suelo abierto--,
#: así que el 16 no es un número puesto para tapar este caso; ya estaba.
#:
#: TAMPOCO ESTÁ SEPARADO de «de 16 arriba cuenta entero y sí disputa puesto»,
#: que da las veinte igual. La consulta que las separaría: `Por 2 Def 0 BP 16`,
#: que afloja con esta lectura y ajusta con la otra.
BALON_PARADO_QUE_AFLOJA_SOLO = 16
#: HASTA AQUÍ NO HAY DIAL QUE VALGA. El mismo perfil --Defensa 17, Jugadas 3--
#: sale ajustado a los 19, 20 y 21 y holgado a los 22 y 25. No es que la edad
#: tenga su propia regla: es que al jugador joven le aprietan TODA la búsqueda.
EDAD_QUE_APRIETA_TODO = 21
DESCUENTO_DESDE_LA_TERCERA = 6
HABILIDADES_QUE_CUENTAN = 4

#: Y de viejo se abre la edad AUNQUE el resto siga ajustado: a los 32, con un
#: perfil ajustado, la edad sale 31-33 pero los techos siguen en 4 y la banda
#: de la tercera sigue midiendo tres.
EDAD_SIEMPRE_ABIERTA = 32
#: Y de aquí en adelante, si la búsqueda va ajustada, la edad deja de ser una
#: ventana y pasa a ser un SUELO abierto: «Edad >= 35», sin tope por arriba.
#: Medido con un perfil ajustado: 32→31-33, 33→32-34, 34→33-35 y 35, 36 y 40
#: todos a «>= 35». Con un perfil holgado no pasa: 35→34-36 y 36→35-37.
#:
#: No se habia visto antes porque el sondeo se acoto a 17-33 anos por decision
#: del usuario. Salio al validar contra su plantilla real, donde hay fichas de
#: 41 y 43 anos.
EDAD_DEL_SUELO_ABIERTO = 35
#: A los 17, y sólo a los 17, Hattrick parte el año en dos mitades por los
#: días: «Días <= 24» o «Días >= 25». Se pidió el mismo perfil desde la ficha
#: de uno de 2 días y desde la de uno de 20, y las dos veces salió «<= 24»;
#: desde la de uno de 33 días sale «>= 25» (2026-12-07, lo vio el usuario en
#: Hattrick). Hasta entonces se le ponía «<= 24» a todos, y el de 33 días
#: quedaba comparado con gente más joven que no podía incluirle a él mismo.
EDAD_CON_TOPE_DE_DIAS = 17
TOPE_DE_DIAS_OBSERVADO = 24
SUELO_DE_DIAS_OBSERVADO = TOPE_DE_DIAS_OBSERVADO + 1

Operador = Literal["=", "banda", ">=", "<="]


@dataclass(frozen=True, slots=True)
class Criterio:
    """Un criterio de habilidad, tal y como lo pinta la pantalla.

    `minimo` y `maximo` siempre están rellenos para que quien lo use no tenga
    que mirar el operador: un `>=` trae el máximo al tope de la escala y un
    `<=` trae el mínimo a cero. El operador se conserva para poder enseñar el
    criterio con las mismas palabras que Hattrick.
    """

    habilidad: str
    operador: Operador
    minimo: int
    maximo: int

    def admite(self, nivel: int) -> bool:
        # UN «>=» NO TIENE TECHO (2026-11-14, pregunta del usuario: Hattrick
        # dice «>= 13» y Lens «13-20», ¿y el de nivel 22?). El juego sigue
        # por encima de divino, y con el tope de la escala aquí una venta de
        # nivel 21 o 22 quedaba fuera aunque Hattrick sí la enseñaría.
        if self.operador == ">=":
            return nivel >= self.minimo
        return self.minimo <= nivel <= self.maximo


@dataclass(frozen=True, slots=True)
class Criterios:
    """La búsqueda entera: la ventana de edad y los criterios de habilidad."""

    edad_minima: int
    edad_maxima: int
    habilidades: tuple[Criterio, ...]
    #: Si el jugador cayó del lado holgado del dial. Se expone porque explica
    #: por qué la búsqueda salió ancha, y eso hay que poder enseñarlo.
    holgado: bool
    #: El tope de días, sólo a los 17 años. `None` en cualquier otro caso.
    #:
    #: LO APLICA `lo_ensenaria_hattrick` desde la migración `0103`, que añadió
    #: `market_sales.age_days`: a un jugador de 17 años y 80 días Hattrick no lo
    #: enseñaría, y antes de la `0103` nosotros le dábamos el sello del 100 %.
    #: Las ventas guardadas antes traen `-1` --«no los sabemos»-- y el tope no se
    #: les aplica; no se pueden rellenar porque CHPP no publica los días que
    #: tenía el vendido el día de la venta.
    #:
    #: LA BÚSQUEDA SÍ SIGUE SIN MANDARLO, y eso es a propósito:
    #: `transfersearch` sólo acepta años, así que pedir el superconjunto de todo
    #: el año no hace daño --lo que sobra lo descarta el sello--.
    tope_de_dias: int | None = None
    #: La otra mitad de los 17: «Días >= 25» cuando el propio jugador ya pasó
    #: de 24 días. Nunca van los dos a la vez.
    suelo_de_dias: int | None = None

    def admite_dias(self, dias: int) -> bool:
        """Si unos días de edad caben en la mitad de los 17 que toca.

        `dias < 0` es «no los sabemos» y se admite: las ventas guardadas antes
        de la columna no se descartan por un dato que no tenemos."""
        if dias < 0:
            return True
        if self.tope_de_dias is not None and dias > self.tope_de_dias:
            return False
        return not (self.suelo_de_dias is not None and dias < self.suelo_de_dias)


MAXIMO_DE_LA_ESCALA = 20

#: Lo que llega el desplegable de edad del panel. Se usa como tope del suelo
#: abierto de los mayores, que no tiene maximo de verdad.
EDAD_MAXIMA_DE_LA_ESCALA = 99


#: EL SUELO Y EL SESGO DEL PORTERO. La Portería no compite de igual a igual con
#: la Defensa: le gana desde cuatro niveles más abajo. Se bisectó la frontera
#: para cada Defensa de 1 a 20 --el resto del perfil a cero-- y salió la tabla
#: entera, que es exactamente `max(4, d - 3)` hasta Defensa 11 y `d - 4` desde
#: Defensa 12:
#:
#:   Defensa   1  2  3   4  5  6  7   8  9 10 11  12 13 14 15 16 17 18 19 20
#:   Portería  -  -  -   4  4  4  4   5  6  7  8   8  9 10 11 12 13 14 15 16
#:
#: Es lo único que rompe «manda la habilidad más alta»: se comprobaron las
#: treinta parejas con una a 16 y otra a 13 y ninguna otra se sale.
#:
#: No influye nada más: con Defensa 16 la frontera sigue en 12 con Pases 0 o
#: 10, con Lateral 14, con Jugadas 15, con Anotación 15 y con balón parado 20.
#: Y sí se aplica contra una Defensa que ganó por reclasificación: con Pases
#: 16 y Defensa 14 la frontera es 10, la de la Defensa.
#:
#: POR QUÉ EL ESCALÓN EN 12 NO SE SABE. Sale medido, no deducido; la tabla es
#: el dato y la fórmula sólo la escribe corto. Fuera de 1 a 20 no se sondeó.
SUELO_DEL_PORTERO = 4
VENTAJA_DEL_PORTERO = 3
DEFENSA_QUE_DA_UN_NIVEL_MAS = 12


def _umbral_de_portero(defensa: int) -> int:
    """Cuánta Portería hace falta para que gane a esa Defensa."""
    ventaja = VENTAJA_DEL_PORTERO + (1 if defensa >= DEFENSA_QUE_DA_UN_NIVEL_MAS else 0)
    return max(SUELO_DEL_PORTERO, defensa - ventaja)


def _tipo(niveles: dict[str, int]) -> str:
    """La habilidad dominante, que es la que elige la plantilla.

    PRIMERO SE DECIDE EL REY DE CAMPO, sin contar la Portería, porque la
    Portería no juega en esa liga: pelea aparte.

    CON UNA EXCEPCIÓN: Hattrick no tiene puesto de pasador. Cuando lo que más
    tiene el jugador son Pases, el tipo lo decide la MEJOR DE LAS DEMÁS --un
    Pases 15 con Jugadas 12 y Lateral 9 se trata como mediocentro, y sus
    criterios empiezan por «Jugadas = magnífico»--. Si no tiene ninguna otra,
    cae en extremo, que es el primero del desempate.

    DESPUÉS ENTRA LA PORTERÍA. Contra la Defensa, con el sesgo medido en
    `_umbral_de_portero`: Defensa 16 y Portería 12 es un portero. Contra todo
    lo demás tiene que ganar de verdad, y el empate lo pierde: con Jugadas 10
    y Portería 10 sale mediocentro.
    """
    campo = [h for h in ORDEN_LLANO if h != "keeper"]
    rey = min(campo, key=lambda h: (-niveles.get(h, 0), campo.index(h)))
    if rey == "passing":
        resto = [h for h in campo if h != "passing"]
        rey = min(resto, key=lambda h: (-niveles.get(h, 0), resto.index(h)))

    porteria = niveles.get("keeper", 0)
    if rey == "defending":
        if porteria >= _umbral_de_portero(niveles.get("defending", 0)):
            return "keeper"
        return rey
    if porteria > niveles.get(rey, 0):
        return "keeper"
    return rey


def rareza(niveles: dict[str, int], tipo: str | None = None) -> int:
    """La medida que mueve el dial.

    La primera y la segunda cuentan enteras; de la tercera en adelante sólo lo
    que pasa de seis, y sólo cuentan cuatro habilidades. Es la fórmula que
    reproduce las parejas frontera medidas: (16,9) afloja y (16,8) no; (13,12)
    afloja y (12,12) no; (14,10,7) afloja y (14,10,6) no.

    EL BALÓN PARADO DEL PORTERO ES LA EXCEPCIÓN: no entra en esa cola, así que
    no le quita el puesto a nadie, y suma aparte lo que le pasa de su propio
    descuento más el peaje del tercer puesto. Ver
    `DESCUENTO_DEL_BALON_PARADO`, que dice qué dos medidas lo obligan.

    Y LA DEFENSA DEL PORTERO ENTRA DESDE CINCO, que es el mismo umbral de
    entrada que gobierna todo lo demás --`ENTRADA_TERCERO`--. Por debajo no
    suma nada, aunque vaya segunda. Medido el 2026-11-04 con seis consultas en
    el panel, elegidas para partir en dos el conjunto de lecturas que cuadraban
    con lo medido; ver `LA_TANDA_DEL_PANEL` en las pruebas y
    `forma_del_portero.py` en el sondeo.

    NO SE SABE SI ES DE LA DEFENSA O DEL SEGUNDO PUESTO. En el portero el
    segundo puesto es SIEMPRE la Defensa, así que las dos lecturas son la misma
    aquí, y en los jugadores de campo no hay ninguna medida con la segunda por
    debajo de cinco. Se escribe como regla del portero porque es lo único que
    la medida sostiene.
    """
    tipo = tipo or _tipo(niveles)
    # LO QUE NO PUEDE SER CRITERIO TAMPOCO CUENTA PARA LA RAREZA. Medido con un
    # defensa de Defensa 12, Pases 10 y Anotacion 9: sigue saliendo ajustado,
    # cuando contando la Anotacion se pasaria de 25. A Hattrick, un central
    # golead­or no le parece un jugador mas raro: le parece el mismo central.
    # La primera vuelta ya la trae `EXCLUIDAS`; lo que faltaba era la SEGUNDA,
    # que es la que tira la Anotacion del mediocentro con Defensa.
    segunda_vuelta = _corta(tipo, niveles)[0] - _fuera(tipo, niveles)
    plantilla = [
        h for h in PLANTILLAS[tipo] if h not in EXCLUIDAS[tipo] and h not in segunda_vuelta
    ]
    aparte = 0
    pesados = []
    for h in plantilla:
        nivel = max(0, niveles.get(h, 0))
        if h == BALON_PARADO:
            # FUERA DE LA COLA, no al final de ella: lo que suma no depende de
            # qué puesto habría ocupado.
            aparte = max(0, nivel - DESCUENTO_DEL_BALON_PARADO - DESCUENTO_DESDE_LA_TERCERA)
            continue
        if tipo == "keeper" and h == "defending" and nivel < ENTRADA_TERCERO:
            # LA DEFENSA DEL PORTERO ENTRA DESDE 5, igual que todo lo demás.
            # Medido el 2026-11-04 en el panel; ver `LA_TANDA_DEL_PANEL`.
            nivel = 0
        pesados.append(nivel)
    v = sorted(pesados, reverse=True)
    v += [0] * (HABILIDADES_QUE_CUENTAN - len(v))
    total = v[0] + v[1]
    for nivel in v[2:HABILIDADES_QUE_CUENTAN]:
        total += max(0, nivel - DESCUENTO_DESDE_LA_TERCERA)
    return total + aparte


#: EL LISTON NO ES POR TIPO: ES POR PAREJA. Se media con una sola segunda
#: habilidad por tipo y de ahi salio `UMBRAL_POR_TIPO`. El 2026-10-12 se
#: barrieron doce parejas con la primera en 16 y sale que depende de las DOS:
#:
#:   defensa     + Pases 9, Jugadas 9, Lateral 9     -> afloja en rareza 25
#:   mediocentro + Pases 11                          -> 27
#:   mediocentro + Defensa 10                        -> 26
#:   mediocentro + Lateral 9, Anotacion 9            -> 25
#:   extremo     + Pases 11                          -> 27
#:   delantero   + Pases 11, Jugadas 11              -> 27
#:   delantero   + Lateral 9                         -> 25
#:   portero     + Defensa 5                         -> 21
#:
#: Se lee como una prima de raridad de la pareja: las parejas naturales --el
#: mediocentro que pasa, el extremo que pasa, el delantero que pasa-- piden 27,
#: y las raras aflojan antes. POR QUE no se sabe, y con doce celdas no se
#: inventa la tabla entera: lo que no esta medido cae en `UMBRAL_POR_TIPO`.
UMBRAL_POR_PAREJA: dict[tuple[str, str], int] = {
    ("defending", "passing"): 25,
    ("defending", "playmaking"): 25,
    ("defending", "winger"): 25,
    ("playmaking", "passing"): 27,
    ("playmaking", "defending"): 26,
    ("playmaking", "winger"): 25,
    ("playmaking", "scoring"): 25,
    ("winger", "passing"): 27,
    # LAS TRES QUE FALTABAN DEL EXTREMO, medidas el 2026-10-13. Caian en el 27
    # por defecto y DOS NO ERAN 27. Lateral 16 con una segunda, que es rareza
    # 16 + segunda, y el dial leido por sus dos marcas --edad clavada y techos
    # en 4 para ajustado--:
    #
    #   con Jugadas    25 ajustado  26 ajustado  27 HOLGADO   -> liston 27
    #   con Defensa    25 ajustado  26 HOLGADO                -> liston 26
    #   con Anotacion  24 ajustado  25 HOLGADO                -> liston 25
    #
    # Las tres con frontera a los dos lados. La de la Anotacion se bisecto por
    # abajo hasta 22, todas ajustadas.
    ("winger", "playmaking"): 27,
    ("winger", "defending"): 26,
    ("winger", "scoring"): 25,
    ("scoring", "passing"): 27,
    ("scoring", "playmaking"): 27,
    ("scoring", "winger"): 25,
    ("keeper", "defending"): 21,
}


def es_holgado(niveles: dict[str, int], tipo: str | None = None, edad: int | None = None) -> bool:
    """Si la búsqueda sale en modo ancho.

    La segunda condición es aparte y no es redundante: una habilidad de 17 ya
    hace raro al jugador ella sola. Se vio con (17,5), que afloja con una
    rareza de sólo 22, y con (18,0), que afloja sin segunda habilidad. Vale
    también para el portero: Portería 15 sola no abre, Portería 17 sí. Y al
    portero le afloja sola, además, una tercera cosa: el balón parado de 16.

    Y las dos primeras empatadas bajan el listón a 25: un extremo con Lateral y
    Anotación a 12 y Pases 7 --rareza 25-- afloja, mientras que el mismo extremo
    con la segunda por debajo aguantaba hasta 27.

    La edad entra dos veces, y por sitios distintos: `EDAD_QUE_APRIETA_TODO`
    aprieta la búsqueda entera a los 21 y por debajo, pase lo que pase con la
    rareza, y `EDAD_QUE_ABARATA_EL_CUARTO` abarata el cuarto criterio de los 25
    en adelante. Entre las dos queda la franja de 22 a 24, donde un cuarto
    criterio de identidad baja el listón tres puntos en vez de dos.
    """
    if edad is not None and edad <= EDAD_QUE_APRIETA_TODO:
        return False
    tipo = tipo or _tipo(niveles)
    orden = _puestos(niveles, tipo)
    # EL 17 QUE AFLOJA SOLO ES EL DE LA PRIMERA, no el nivel más alto que
    # tenga el jugador. Medido el 2026-10-12 con Lateral 6, Defensa 6 y Pases
    # 20, y otra vez con Lateral 5, Defensa 5 y Pases 18, y una tercera con
    # Lateral 6 y Pases 17: los tres salen AJUSTADOS, con la edad clavada y los
    # techos en 4, pese a llevar un 17 o más. La rareza ya los explica sin esta
    # excepción --26, 23 y 23, por debajo del 27 de la pareja-- mientras que su
    # gemelo de Lateral 7, Defensa 7 y Pases 20 llega a 28 y sí afloja.
    primera = max(0, niveles.get(orden[0], 0)) if orden else 0
    # Y EL BALÓN PARADO DE 16 AFLOJA ÉL SOLO, pero sólo a quien lo tiene en la
    # plantilla, que es el portero: a un jugador de campo el balón parado no le
    # cambia ni una línea, lo tenga en 0, en 12 o en 20.
    balon_parado = max(0, niveles.get(BALON_PARADO, 0)) if BALON_PARADO in PLANTILLAS[tipo] else 0
    return (
        rareza(niveles, tipo) >= liston_de(niveles, tipo, edad)
        or primera >= PRIMERA_QUE_AFLOJA_SOLA
        or balon_parado >= BALON_PARADO_QUE_AFLOJA_SOLO
    )


def liston_de(niveles: dict[str, int], tipo: str | None = None, edad: int | None = None) -> int:
    """La rareza que hay que alcanzar para que la búsqueda afloje.

    SALIÓ DE `es_holgado` el 2026-10-27 para poder ENSEÑARLO. La pantalla del
    comparador dice ahora por qué la búsqueda salió ancha --«rareza 24 contra
    listón 22»-- y eso necesita el número, no sólo el sí o el no. Calcularlo
    otra vez en la pantalla sería tener dos definiciones del mismo listón, que
    es exactamente el error que ya costó una cifra en la comisión del agente.

    Es el umbral del par, menos la rebaja que toque. No mira la edad que aprieta
    todo --`EDAD_QUE_APRIETA_TODO`-- porque eso no es un listón más bajo o más
    alto: es que a los 21 y por debajo no se afloja pase lo que pase, y de eso
    responde `es_holgado`.
    """
    tipo = tipo or _tipo(niveles)
    # AQUI TAMBIEN CUENTAN SOLO LAS ELEGIBLES, igual que en `rareza`. Era un
    # agujero: a un mediocentro de Jugadas 14 y Porteria 13 le contaba la
    # Porteria como segunda y lo aflojaba --empate arriba y liston a 25--
    # cuando Hattrick le clava la edad. Medido con Jugadas 14, Porteria 13,
    # Lateral 9, Pases 8 y Defensa 5 a los 29 anos: sale ajustado.
    # Y EL BALON PARADO NO CUENTA AQUI TAMPOCO, por el mismo motivo que no
    # cuenta en `rareza`: no disputa puesto. `_puestos` lo deja SIEMPRE tercero
    # en el portero, asi que no puede ser una de «las dos primeras» y no puede
    # disparar la rebaja por empate arriba.
    #
    # Sin esto, un portero de Porteria 11, Defensa 9 y balon parado 11 a los 26
    # salia HOLGADO: el balon parado aportaba CERO a la rareza --11 - 11-- y aun
    # asi empataba con la Porteria, bajaba el liston de 21 a 20 y volcaba el
    # dial, mientras que el mismo portero con el balon parado a 0 salia
    # ajustado. Un numero que no entra en la cuenta no puede decidir el
    # resultado. Lo cazo una revision automatica del PR #22 el 2026-11-04; no
    # hay medida que lo toque --ninguna de las treinta y seis tiene la Porteria
    # empatada con el balon parado-- asi que se arregla por coherencia con la
    # forma que si esta medida, y se deja fijado abajo.
    elegibles = [
        h for h in PLANTILLAS[tipo] if h not in _corta(tipo, niveles)[0] and h != BALON_PARADO
    ]
    v = sorted((max(0, niveles.get(h, 0)) for h in elegibles), reverse=True)
    orden = _puestos(niveles, tipo)
    segunda = orden[1] if len(orden) > 1 else ""
    umbral = UMBRAL_POR_PAREJA.get((tipo, segunda), UMBRAL_POR_TIPO[tipo])
    # Un CUARTO criterio de identidad baja el liston un punto: un jugador con
    # cuatro habilidades de verdad encaja en menos moldes que uno con tres.
    # Medido con un delantero de Anotacion 11, Pases 10, Lateral 9 y Jugadas 8
    # --rareza 26-- que afloja, cuando el mismo tipo con solo dos habilidades
    # aguantaba hasta 27.
    # LAS DOS REBAJAS NO SE ACUMULAN: MANDA LA MAYOR. Medido el 2026-10-13 con
    # dos perfiles que tienen las dos --empate arriba Y cuarto criterio-- y que
    # salen AJUSTADOS, cuando sumando las dos rebajas aflojarian:
    #
    #   Def9 Jug9 Lat9 Pas9 a los 28  -> rareza 24, liston 27-2 = 25, ajusta
    #   Def9 Jug9 Lat8 Pas8 a los 25  -> rareza 22, liston 25-2 = 23, ajusta
    #
    # Sumando serian 24 y 22, y los dos aflojarian. Y el caso que destapo que la
    # rebaja del empate es una RESTA y no un tope en 26 --«Lat11 Ano11 Pas8
    # Jug5», rareza 24, afloja-- no tiene cuarto criterio, asi que le toca la
    # del empate sola: 25-1 = 24.
    #
    # Los dos apuntes de arriba se volvieron a medir el 2026-10-26 y siguen
    # ajustados: no se acumulan, y punto. Lo que SI cambio es el precio del
    # cuarto criterio por debajo de los 25, que es lo que explicaba que el
    # segundo de ellos ajuste a los 25 y afloje a los 24 con las mismas
    # habilidades.
    rebaja = 0
    if len(v) > 3 and v[3] >= CUARTA_QUE_BAJA_EL_LISTON:
        joven = edad is not None and edad < EDAD_QUE_ABARATA_EL_CUARTO
        rebaja = REBAJA_POR_CUARTO_CRITERIO_JOVEN if joven else REBAJA_POR_CUARTO_CRITERIO
    if len(v) > 1 and v[0] == v[1]:
        rebaja = max(rebaja, REBAJA_POR_EMPATE_ARRIBA)
    return umbral - rebaja


def _ventana_de_edad(edad: int, holgado: bool, pasador: bool = False) -> tuple[int, int]:
    """La ventana de edad.

    EL PASADOR VA POR LIBRE, otra vez. A quien lo más alto que tiene son Pases
    la edad NO se le abre a los 32: le aguanta clavada hasta los 34. Medido
    contra su gemelo: con Pases 13 y Jugadas 7 sale «= 32», «= 33» y «= 34»,
    y dándole la vuelta --Jugadas 13 y Pases 7-- sale «31-33», «32-34» y
    «33-35». Es la misma excepción que le fuerza el primer criterio, asomando
    por otro sitio.
    """
    if edad <= EDAD_QUE_APRIETA_TODO:
        return edad, edad
    if not holgado and edad >= EDAD_DEL_SUELO_ABIERTO:
        return EDAD_DEL_SUELO_ABIERTO, EDAD_MAXIMA_DE_LA_ESCALA
    if (edad >= EDAD_SIEMPRE_ABIERTA and not pasador) or holgado:
        return edad - 1, edad + 1
    return edad, edad


#: Cuántos puestos identifican al jugador. Los demás sólo le ponen tope.
#:
#: SON TRES, O CUATRO si la cuarta habilidad también pasa del umbral de entrada.
#: Se vio con un extremo de Lateral 10, Pases 9, Jugadas 6 y Defensa 6: le
#: salieron CUATRO criterios de identidad --«Lat=10 Pas 8-10 Jug 5-7 Def 5-7»--
#: en vez de tres y un techo. Es la «cuartil» que nombraba el texto de 2009.
PUESTOS_DE_IDENTIDAD = 3


def _puestos(niveles: dict[str, int], tipo: str) -> list[str]:
    """Las habilidades ordenadas como las ordena Hattrick.

    LOS TRES PRIMEROS se llenan POR VALOR descendente, y cuando dos empatan
    manda la plantilla: con Defensa 16, Jugadas 8 y Pases 8 el segundo
    criterio fue Pases, que va antes en la plantilla del defensa; con Pases 0
    en vez de 8, el segundo fue Jugadas.

    LOS TRES ÚLTIMOS van en orden de plantilla y no por valor. Se ve en
    Ebbesen, cuyos sobrantes son Lateral 1, Anotación 3 y Jugadas 2 y salen
    listados Lateral, Anotación, Jugadas --el orden de la plantilla del
    portero-- y no de mayor a menor.

    EL PORTERO no reordena nada: sus tres primeros son siempre Portería,
    Defensa y Balón parado. Con Portería 12 y balón parado 15, el balón
    parado siguió tercero en vez de adelantar.
    """
    plantilla = PLANTILLAS[tipo]
    if tipo == "keeper":
        # NO REORDENA, PERO SI EXCLUYE. Era un agujero: al portero se le
        # colaba un cuarto criterio de Lateral --Porteria 18, Defensa 15 y
        # Lateral 5 sacaba «Lateral entre debil y bueno»-- cuando Hattrick le
        # pone tope. Sus Jugadas, Lateral y Anotacion nunca son criterio.
        fuera_del_portero = _fuera(tipo, niveles)
        dentro = [h for h in plantilla if h not in fuera_del_portero]
        return dentro + [h for h in plantilla if h in fuera_del_portero]

    desempate = DESEMPATE.get(tipo) or plantilla

    def clave(h: str) -> tuple[int, int, int]:
        # ADELANTAR CUESTA. Una habilidad sólo pasa por delante de otra si le
        # saca tantos niveles como puestos las separan en la plantilla. Es un
        # ajuste que clava todo lo medido salvo la familia de FASE Q; el
        # comentario de `ORDEN_DE_IMPORTANCIA` dice por qué no es la regla.
        # Medido:
        # con Pases 7, Jugadas --que va justo detrás-- adelanta con 8, pero
        # Lateral --dos puestos más atrás-- necesita 9. Con Pases 10, Lateral
        # necesita 12. Con Pases 3, Lateral necesita 5. Siempre la distancia.
        #
        # Es la regla que flameron describió en 2009 sin dar el número, y la
        # que a mí se me escapó: barriendo un eje cada vez nunca aparece.
        pos = pesos[h]
        return (-(niveles.get(h, 0) - pos), -niveles.get(h, 0), desempate.index(h))

    def clave_de_corte(h: str) -> tuple[int, int, int]:
        # ELEGIR Y LISTAR NO DESEMPATAN IGUAL. Cuando la Defensa y la Anotacion
        # empatan y solo cabe una, Hattrick se queda con la DEFENSA; cuando
        # caben las dos, lista la ANOTACION delante. Medido tres veces de cada:
        #
        #   Lat13 Pas15 Jug13 Ano13 Def13 -> Lat, Pas, Jug, DEFENSA (Ano al tope)
        #   Lat7  Jug6  Pas6  Ano6  Def6  -> Lat, Jug, Pas, DEFENSA (Ano al tope)
        #   Lat18 Def12 Ano12             -> Lat, ANOTACION, Defensa (las dos)
        #
        # Asi que el corte usa el orden de la PLANTILLA de punta a punta --peso
        # y desempate-- y la lista usa los pesos medidos. Se probo contra todo
        # lo medido con el banco de `docs/reference/sondeo-comparador`: el
        # corte por plantilla mantiene los 177 casos y arregla uno mas, un
        # mediocentro con Pases, Defensa, Lateral y Anotacion los cuatro a 11,
        # donde Hattrick se queda con la Defensa y el LATERAL y deja fuera la
        # Anotacion. Con los pesos medidos en el corte se quedaba la Anotacion.
        pos = plantilla.index(h)
        return (-(niveles.get(h, 0) - pos), -niveles.get(h, 0), pos)

    fuera, ordenadas, cuantos = _corta(tipo, niveles)
    conjunto = ordenadas[:cuantos]
    # LA LISTA INICIAL SE ELIGE CON EL CONJUNTO YA ELEGIDO, y se puede hacer
    # porque el corte usa la plantilla y no los pesos: no hay circulo.
    pesos = ORDEN_DE_IMPORTANCIA.get(_lista_de_importancia(tipo, conjunto, niveles)) or {
        h: i for i, h in enumerate(plantilla)
    }
    cabeza = sorted(conjunto, key=clave)
    if cabeza[0] != tipo:
        if tipo in cabeza:
            cabeza.remove(tipo)
        else:
            cabeza.pop()
        cabeza.insert(0, tipo)
    # LA COLA NO VA EN ORDEN DE PLANTILLA: va en lo que sobra del mismo orden
    # del corte, y lo que no puede ser criterio al final. Encontrado el
    # 2026-10-12 con el banco, probando seis colas candidatas contra todo lo
    # medido: esta es la unica que mantiene los 177 casos y ademas arregla un
    # mediocentro de Jugadas 10 y Porteria 9 donde Hattrick lista el Lateral 4
    # antes que la Defensa 2. El orden de plantilla los daba al reves.
    #
    # Y tiene mejor pinta que lo que habia: la lista entera es UNA ordenacion,
    # no una cabeza ordenada y una cola puesta a mano.
    sobran = [h for h in ordenadas if h not in cabeza]
    resto = [h for h in plantilla if h not in cabeza and h not in sobran]
    # EL MEDIOCENTRO TIENE SU PROPIA COLA, y en ella la Defensa va AL FINAL,
    # pase lo que pase con los niveles. Medido el 2026-10-12 en cinco perfiles:
    #
    #   Jug16 Pas9 Ano10 Def 0,3,4  -> «... Lat<=5  Def<=5  Por<=5»
    #   Jug16 Pas7 Ano8  Def4       -> «... Lat<=5  Def<=5  Por<=5»
    #   Jug16 Lat8 Ano8  Def4       -> «... Pas<=5  Def<=5  Por<=5»
    #
    # El Lateral va delante con nivel 0 contra una Defensa de 4, asi que no es
    # el orden del corte ni el nivel. Y encaja tambien con el caso que hizo
    # adoptar la cola del corte --Jugadas 10, Porteria 9, Lateral 4 y Defensa 2,
    # donde el Lateral va delante-- porque ahi tambien va delante.
    #
    # Y LA DEFENSA VA DELANTE DE LA ANOTACION: «Jug12 Lat9 Pas15» a los 29
    # saca «... Def<=5 Ano<=5 Por<=5». Asi que la cola es la plantilla con el
    # Lateral y la Defensa cambiados de sitio, y las cuatro parejas medidas
    # --Lat/Def, Pas/Def, Def/Ano y Lat/Ano-- salen todas.
    cola = COLA_POR_TIPO.get(tipo)
    if cola is not None:
        atras = sorted(sobran + resto, key=cola.index)
        return cabeza + atras
    return cabeza + sobran + resto


def _techo_de_sobrante(nivel: int, holgado: bool) -> int:
    """El tope de las habilidades que no identifican al jugador.

    Hasta 4 el techo es FIJO --4 ajustado, 5 holgado-- y de 5 en adelante sigue
    al nivel. Medido en holgado con 0, 2 y 4 (todos a 5) y con 5, 8 y 12 (a 7,
    10 y 14, o sea nivel + 2). En ajustado sólo hay el tramo fijo y un punto
    suelto arriba, el perfil plano a nivel 5, que dio nivel + 1.
    """
    if nivel < ENTRADA_TERCERO:
        return 5 if holgado else 4
    return nivel + (2 if holgado else 1)


def _balon_parado(nivel: int, holgado: bool) -> Criterio:
    if nivel < ENTRADA_TERCERO:
        return Criterio(BALON_PARADO, "<=", 0, _techo_de_sobrante(nivel, holgado))
    if nivel > BP_BANDA_MAXIMA:
        return Criterio(BALON_PARADO, ">=", BP_SUELO_FIJO, MAXIMO_DE_LA_ESCALA)
    ancho = BP_SEMIANCHO_HOLGADO if holgado else BP_SEMIANCHO_AJUSTADO
    return Criterio(BALON_PARADO, "banda", max(0, nivel - ancho), nivel + ancho)


def criterios_de(edad: int, niveles: dict[str, int], dias: int = -1) -> Criterios:
    """Los criterios con los que Hattrick buscaría parecidos a este jugador.

    `niveles` lleva las seis de campo y, si se tiene, `set_pieces`. Lo que
    falte cuenta como cero. `dias` son los de su edad, que a los 17 deciden
    la mitad del año; `-1` si no se saben, y entonces va la primera mitad,
    que es lo que se hacía antes de saber que había dos.
    """
    tipo = _tipo(niveles)
    holgado = es_holgado(niveles, tipo, edad)
    fuera = _fuera(tipo, niveles)
    orden = _puestos(niveles, tipo)
    valor = {h: max(0, niveles.get(h, 0)) for h in orden}

    # El tercer puesto decide si el segundo va clavado, así que hay que
    # conocerlo antes de resolver el segundo.
    tercero = valor[orden[2]] if len(orden) > 2 else 0
    # Y si la SEGUNDA supera a la primera, la banda de la tercera se corta en
    # la primera. Lo explica el comentario de `_tercero`.
    segundo_valor = valor[orden[1]] if len(orden) > 1 else 0
    # Y el CUARTO tambien abre el segundo, asi que tambien hay que conocerlo
    # antes. Sólo cuenta si puede ser criterio: lo excluido no abre nada.
    cuarto = 0
    if len(orden) > 3 and orden[3] not in fuera and orden[3] != BALON_PARADO:
        cuarto = valor[orden[3]]
    tope_de_banda = valor[orden[0]] if segundo_valor > valor[orden[0]] else None
    # El balon parado del portero NO abre la segunda: con Porteria 14, Defensa 6
    # y balon parado 9, la Defensa sigue clavada. Por eso se anula aqui.
    if len(orden) > 2 and orden[2] == BALON_PARADO:
        tercero = 0

    salida: list[Criterio] = []
    for puesto, habilidad in enumerate(orden):
        nivel = valor[habilidad]
        if habilidad == BALON_PARADO:
            salida.append(_balon_parado(nivel, holgado))
        elif puesto == 0:
            salida.append(Criterio(habilidad, "=", nivel, nivel))
        elif puesto == 1:
            salida.append(_segundo(habilidad, nivel, valor[orden[0]], tercero, tipo, cuarto))
        elif puesto == 2:
            salida.append(_tercero(habilidad, nivel, holgado, tope_de_banda))
        # LO EXCLUIDO NO PUEDE SER EL CUARTO. Era un agujero del portero: con
        # Porteria 18, Defensa 15 y Lateral 5 le salia «Lateral entre debil y
        # bueno» cuando Hattrick le pone tope, y de rebote el Lateral abria la
        # banda de la Defensa.
        elif puesto == 3 and nivel >= ENTRADA_TERCERO and habilidad not in fuera:
            salida.append(
                _cuarto(habilidad, nivel, valor[orden[0]], tercero, holgado, tope_de_banda)
            )
        else:
            salida.append(Criterio(habilidad, "<=", 0, _techo_de_sobrante(nivel, holgado)))

    domina = min(ORDEN_LLANO, key=lambda h: (-max(0, niveles.get(h, 0)), ORDEN_LLANO.index(h)))
    minima, maxima = _ventana_de_edad(edad, holgado, pasador=domina == "passing")
    segunda = edad == EDAD_CON_TOPE_DE_DIAS and dias >= SUELO_DE_DIAS_OBSERVADO
    return Criterios(
        edad_minima=minima,
        edad_maxima=maxima,
        habilidades=tuple(salida),
        holgado=holgado,
        tope_de_dias=(
            TOPE_DE_DIAS_OBSERVADO if edad == EDAD_CON_TOPE_DE_DIAS and not segunda else None
        ),
        suelo_de_dias=SUELO_DE_DIAS_OBSERVADO if segunda else None,
    )


def _segundo(
    habilidad: str, nivel: int, primero: int, tercero: int, tipo: str, cuarto: int = 0
) -> Criterio:
    """El segundo puesto: techo si es bajísimo, clavado si es normal, banda si no.

    Lo de que el TERCERO abra al segundo no es un capricho: con Defensa 13 y
    Jugadas 9, Pases 6 deja Jugadas clavada y Pases 7 la abre. Lo decía ya el
    texto de 2009, sin dar el número.

    Y LA CUARTA TAMBIEN, si el segundo llega a 8. Eso lo decía el mismo texto
    --«if the third and fourth skills are quite high and secondary is high»-- y
    yo lo había dado por refutado midiendo con el segundo en 7, que es justo
    por debajo de la frontera. Los números están en las constantes.

    El empate con la primera también la abre, PERO SOLO DESDE 8. Tiene sentido
    --si valen lo mismo, cuál es la segunda es dudoso-- y ya no descansa en el
    (8,8,6) que lo sugirió: el 2026-10-12 se barrió el empate sin tercera que
    estorbe y sale clavada en 6 y en 7, banda en 8 y en 9. El caso original cae
    justo encima de la frontera, que es por lo que no la enseñaba.

    El portero va por libre en los dos umbrales, y por eso entra el tipo aquí.
    """
    portero = tipo == "keeper"
    entrada = ENTRADA_SEGUNDO_PORTERO if portero else ENTRADA_SEGUNDO
    con_banda = SEGUNDO_CON_BANDA_PORTERO if portero else SEGUNDO_CON_BANDA
    if nivel < entrada:
        return Criterio(habilidad, "<=", 0, entrada - 1)
    empata = nivel == primero and nivel >= EMPATE_QUE_ABRE_AL_SEGUNDO
    # LA CUARTA ABRE AL SEGUNDO SI EL SEGUNDO ES ALTO. Las dos condiciones son
    # necesarias, y cada una esta medida con la otra fija.
    por_la_cuarta = nivel >= SEGUNDO_ALTO_PARA_LA_CUARTA and cuarto >= CUARTA_QUE_ABRE_AL_SEGUNDO
    abre = nivel >= con_banda or tercero >= TERCERO_QUE_ABRE_AL_SEGUNDO or empata or por_la_cuarta
    if not abre:
        return Criterio(habilidad, "=", nivel, nivel)
    return Criterio(habilidad, "banda", max(0, nivel - 1), nivel + 1)


def _cuarto(
    habilidad: str,
    nivel: int,
    primero: int,
    tercero: int,
    holgado: bool,
    tope: int | None = None,
) -> Criterio:
    """El cuarto puesto, que sólo existe si llega al umbral de entrada.

    Barrido con Defensa 14, Jugadas 10 y Pases 8 de tercera, moviendo el
    Lateral de 5 a 11:

        Lat 5 -> 4-7    Lat 6 -> 5-8    Lat 7 -> 6-9     (estrecha, como la tercera)
        Lat 8 -> 6-11   Lat 9 -> 7-12                    (ancha)

    El salto está en OCHO, y no en alcanzar a la tercera: un cuarto puesto de 8
    recibe la banda ancha tanto con la tercera en 8 como con la tercera en 10.

    Y LA BANDA SE CORTA EN LA PRIMERA HABILIDAD, que es lo que ata todo el
    rincón. Con Defensa 9 y las otras tres a 8 sale «Lat 6-9»; subiendo sólo la
    Defensa a 10 sale «Lat 6-10». El techo no es del cuarto puesto: es el nivel
    del jugador. Tiene sentido --un cuarto puesto no puede ser mejor que lo
    mejor que tiene-- y de paso explica los perfiles planos, que parecían un
    caso aparte: cuatro habilidades a 10 dan «Def 8-10» y cuatro a 9 dan
    «Def 7-9» simplemente porque ahí el corte cae encima.
    """
    if nivel >= CUARTO_CON_BANDA_ANCHA:
        arriba = nivel + (3 if holgado else 2)
        return Criterio(habilidad, "banda", max(0, nivel - 2), min(arriba, primero))
    return _tercero(habilidad, nivel, holgado, tope)


def _tercero(habilidad: str, nivel: int, holgado: bool, tope: int | None = None) -> Criterio:
    """El tercer puesto: techo, banda o suelo según el nivel.

    UNA PRIMERA DEBIL LE QUITA SITIO, y en dos escalones. Con la primera en 5 y
    el tercero alcanzandola, el tercero no llega a ser criterio: recibe techo.
    Con la primera en 6 si es criterio, pero su banda se corta en ella. Y de 7
    en adelante la banda NO se corta, ni cuando se sale por encima de la
    primera. Barrido el 2026-10-12 con la primera y la tercera igualadas: 6
    corta («Def 5-6»), y 7 («Def 6-8»), 8 («Def 7-9»), 9 y 10 no cortan. El
    corte era incondicional y eso perdia cuatro medidas.

    `tope` llega con valor sólo cuando la segunda habilidad SUPERA a la primera,
    que es el unico caso en que el corte se ha visto. Las dos medidas que
    parecian contradecirse lo siguen explicando:

        Lat9 Jug9 Pas9 Def9   -> «Pases entre excelente y destacado» (8-10)
        Lat6 Pas7 Jug6 Def6   -> «Jugadas entre insuficiente y aceptable» (5-6)

    En el primero la segunda IGUALA a la primera --no hay tope-- y la banda se
    sale sin problema; en el segundo la supera, y la primera es justo el 6 que
    corta.
    """
    if nivel < ENTRADA_TERCERO:
        return Criterio(habilidad, "<=", 0, _techo_de_sobrante(nivel, holgado))
    # CON LA PRIMERA MUY BAJA, EL TERCERO NO LLEGA A SER CRITERIO. Un pasador
    # reclasificado de Lateral 5, Pases 13 y Defensa 5 saca «Defensa <= 5», no
    # una banda: la Defensa alcanza a la primera y la primera no pasa de 5.
    #
    # DESCANSA EN UN CASO. Se probaron cuatro candidatos en el banco contra los
    # 183 medidos: «rechazar si alcanza la primera» a secas pierde uno --el
    # extremo de Lateral 6 y Pases 7, donde la tercera iguala a la primera y SI
    # es criterio-- y este no pierde ninguno. Lo que lo separaria de verdad es
    # medir una tercera que iguale a la primera con la primera en 6 y la
    # segunda muy por encima: Lat6 Pas13 Def6 contra Lat5 Pas13 Def5. Eso
    # necesita cuota de consultas.
    if tope is not None and nivel >= tope and tope <= PRIMERA_QUE_NO_SOSTIENE_TERCERO:
        return Criterio(habilidad, "<=", 0, min(_techo_de_sobrante(nivel, holgado), tope))
    if nivel >= SUELO_DEL_TERCERO:
        return Criterio(habilidad, ">=", nivel, MAXIMO_DE_LA_ESCALA)
    arriba = nivel + (2 if holgado else 1)
    if tope is not None and tope <= PRIMERA_QUE_CORTA_AL_TERCERO:
        arriba = min(arriba, tope)
    return Criterio(habilidad, "banda", max(0, nivel - 1), arriba)
