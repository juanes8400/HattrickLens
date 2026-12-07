"""PlayerBalanceQueryService, HL-161.

Junta todo lo que hace falta para el saldo neto de cada jugador que ha
pasado por el club (siga o no en la plantilla): precio de compra (real o
manual), historial de salario, intentos de venta, precio de venta real, la
comisión del agente, y su parte del ingreso por reventa futura de origen
desconocido, y llama al motor de dominio (`player_balance.py`) para
calcular el resultado. Nunca inventa un valor de mercado para un jugador
que sigue sin venderse.
"""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.application.queries.weekly import season_for_datetime, season_week_for_datetime
from app.domain.engines.player_balance import (
    YOUTH_PROMOTION_COST,
    PlayerBalance,
    PlayerTransferRecord,
    SalarySnapshot,
    agent_pct_de_una_venta,
    compute_balance,
    salary_at,
    salary_payment_dates,
)
from app.domain.engines.salary_model import LecturaDeSueldo, ajustar
from app.domain.value_objects.ht_constants import (
    PLAYER_AGREEABILITY,
    SKILL_LABELS,
    SPECIALTIES,
    training_name,
    training_skill_name,
)
from app.infrastructure.db import models as m

# Habilidad más alta de un jugador en el momento de la venta, pedido
# explícitamente SIN Balón Parado (no es una habilidad "de campo" como las
# demás, y el usuario la excluyó a propósito).
_TOP_SKILL_FIELDS = ("keeper", "defending", "playmaking", "winger", "passing", "scoring")

# Cubos de edad para el desglose "por Edad", rangos exactos pedidos por el
# usuario 2026-08-04 (17 a 18 años = 17:000 a 18:111, etc.).
_AGE_BUCKETS: list[tuple[int, str]] = [
    (18, "17–18"),
    (21, "19–21"),
    (24, "22–24"),
    (28, "25–28"),
    (31, "29–31"),
]
_AGE_BUCKET_OVERFLOW = "32+"
_UNKNOWN_AGE = "Edad desconocida"
_UNKNOWN_TOP_SKILL = "?"  # pedido explícitamente 2026-08-04
_UNKNOWN_SEASON = "Temporada desconocida"
_AGE_LABELS_ORDER = [label for _, label in _AGE_BUCKETS] + [_AGE_BUCKET_OVERFLOW, _UNKNOWN_AGE]


def _age_bucket(age_years: int) -> str:
    for max_age, label in _AGE_BUCKETS:
        if age_years <= max_age:
            return label
    return _AGE_BUCKET_OVERFLOW


def _skill_val(snap: "m.PlayerSnapshot | None", field: str) -> int | str:
    """Habilidad AL ENTRAR/AL SALIR (2026-08-05, tabla Detalle de 43
    columnas), nunca reconstruida hacia atrás/adelante como la edad: a
    diferencia del tiempo, entrenar sí cambia una habilidad, así que sin un
    `player_snapshot` real cerca de la fecha no hay forma honesta de
    saberla ("?")."""
    if snap is None:
        return "?"
    v = getattr(snap, field, None)
    return v if v is not None else "?"


def _top_skill_label(snap: "m.PlayerSnapshot") -> str | None:
    values = {f: getattr(snap, f) for f in _TOP_SKILL_FIELDS if getattr(snap, f) is not None}
    if not values:
        return None
    best = max(values, key=lambda f: values[f])
    return SKILL_LABELS[best]


def _split_12h(hour: int) -> tuple[int, str]:
    period = "a.m." if hour < 12 else "p.m."
    return (hour % 12 or 12), period


def _format_hour_range(start: int, end: int) -> str:
    """ "14-16" no dice nada de un vistazo, pedido explícitamente 2026-08-03
    en formato de 12 horas ("2:00 a 4:00 p.m."). Un solo sufijo am/pm cuando
    los dos extremos caen en el mismo periodo (el caso normal); los dos
    cuando cruza el mediodía o la medianoche (ej. "10:00 a.m. a 12:00 p.m.")."""
    start_h12, start_period = _split_12h(start)
    end_h12, end_period = _split_12h(end % 24)
    if start_period == end_period:
        return f"{start_h12}:00 a {end_h12}:00 {end_period}"
    return f"{start_h12}:00 {start_period} a {end_h12}:00 {end_period}"


def _bid_hour_bucket(sold_at: datetime) -> str:
    """Bloques de 2 horas del día en que se cerró la puja, pedido
    explícitamente 2026-08-03. La hora es la que trae CHPP en `Deadline` tal
    cual (sin convertir zona horaria, igual que el resto de la app trata
    `sold_at`/`purchased_at`)."""
    start = (sold_at.hour // 2) * 2
    return _format_hour_range(start, start + 2)


_BID_HOUR_LABELS_ORDER = [_format_hour_range(h, h + 2) for h in range(0, 24, 2)]

# Las cuatro ligas británicas comparten el código «GB» en Hattrick; en el mapa
# de Transferencias cada una lleva su color (2026-11-27). Son los LeagueID.
_LIGAS_BRITANICAS = {2: "gb-eng", 26: "gb-sct", 61: "gb-wls", 93: "gb-nir"}
# Regla del usuario (2026-11-27): todo país de Oceanía, Australia incluida,
# cuenta como una sola zona, «Oceanía». Hattrick tiene allí Oceanía (código
# AU), Tahití y Guam; el resto de la lista es por si mañana abre otro.
_PAISES_DE_OCEANIA = frozenset(
    {"AU", "NZ", "PG", "FJ", "SB", "VU", "NC", "PF", "WS", "TO", "KI"}
    | {"FM", "MH", "PW", "NR", "TV", "GU", "MP", "AS", "CK", "NU"}
)


# Nombres con los que Hattrick llama a un país y que no salen en la lista de
# países: el de la liga en su propio idioma.
_OTROS_NOMBRES: dict[str, tuple[str, ...]] = {"MG": ("Madagasikara",)}


def _region_del_mapa(country_code: str, league_id: int) -> str | None:
    """La zona del mapa de un país de Hattrick, ver `PlayerBalanceRow`."""
    if league_id in _LIGAS_BRITANICAS:
        return _LIGAS_BRITANICAS[league_id]
    code = country_code.strip().upper()
    if not code:
        return None
    if code in _PAISES_DE_OCEANIA:
        return "oc"
    return code.lower()


def _sin_tz(v: datetime) -> datetime:
    """La misma fecha en UTC sin zona, para comparar lo que sale de SQLite
    (sin zona) con lo que sale de Postgres (con zona)."""
    return v.astimezone(UTC).replace(tzinfo=None) if v.tzinfo else v


@dataclass
class SalaryWeekSegment:
    """Tramo de pagos consecutivos con el mismo sueldo y temporada.

    `weeks` conserva el nombre de la API por compatibilidad, pero cuenta
    cobros (el inmediato y las actualizaciones), no bloques de siete días
    cumplidos desde la compra. `total` hace explícito el subtotal del tramo.
    """

    weeks: int
    salary: int
    season: str
    total: int


@dataclass
class ListingAttemptRow:
    """Un intento de venta enumerado (no solo contado), pedido
    explícitamente 2026-08-08. Solo cubre intentos detectados desde que
    existe `player_listing_attempts` (0038); anteriores a esa fecha siguen
    solo en el contador `listing_count`."""

    highest_bid: int | None
    detected_at: str


@dataclass
class PlayerBalanceRow:
    ht_player_id: int
    name: str
    is_academy_graduate: bool
    #: Ni comprado ni de cantera: el movimiento llego sin identificador de
    #: jugador, asi que no hay compra que enlazar ni cantera que suponer.
    origin_unknown: bool
    #: El identificador que se enseña es el de la transferencia, no el suyo.
    ht_player_id_is_transfer: bool
    # Lo que costó subirlo de la cantera, en moneda local. 0 para quien no vino
    # de ahí. Es el "precio de compra" de un canterano: sin él, su saldo salía
    # inflado por ese importe.
    promotion_cost: int
    is_purchase_price_manual: bool
    purchase_price: int | None
    purchased_at: str | None
    sale_price: int | None
    sold_at: str | None
    salary_total: int
    salary_breakdown: list[SalaryWeekSegment]
    listing_count: int
    listing_attempts: list[ListingAttemptRow]
    listing_cost: int
    agent_pct: float | None
    # Lo que se llevaría la casa si lo vendieras HOY, para quien sigue en el
    # club (2026-10-03, «Plantilla actual»). `None` en cuanto la venta es
    # real: entonces manda `agent_pct`, que es lo que de verdad se cobró.
    # Sale del mismo sitio que el de una venta de verdad, `agent_pct_de_una_
    # venta`, para que la simulación y la venta no digan cosas distintas.
    agent_pct_if_sold_now: float | None
    # HL-161, 2026-08-14: comisión de club anterior EXACTA, suma de
    # `PreviousClubBonus.amount` (convertida) para este jugador, si el club
    # al que se lo vendimos ya lo revendió. 0.0 si todavía no hay ninguna
    # reventa detectada (nunca una aproximación repartida entre candidatos:
    # ver `previous_club_bonus.py`, reemplaza por completo el reparto
    # heurístico que vivía en `resale_bonus.py`).
    resale_bonus_share: float
    saldo: float | None
    # Las dos mitades del saldo, expuestas por separado. Son EXACTAMENTE las
    # que usa el ROI de aquí al lado --gastos es su denominador-- y viven en
    # esta fila para que quien las quiera enseñar en otra pantalla no las
    # vuelva a derivar por su cuenta: dos definiciones de «lo que costó»
    # acaban dando dos cifras distintas para el mismo jugador. Añadidas el
    # 2026-09-09 para que Cambios pueda rotular una venta con su resultado
    # real en vez de sólo el precio.
    ingresos: float | None
    gastos: float
    is_sold: bool
    training_at_sale: str | None
    # Inferencia individual pedida el 2026-08-26: habilidad que más aumentó
    # en todo el historial hasta la venta; en empate/sin subidas, niveles,
    # jugadores, entrenamiento actual y prioridad fija de la temporada.
    derived_training_skill: str | None
    derived_training_levels: int | None
    derived_training_method: str
    derived_training_method_label: str
    # 2026-08-04: filtro general de temporadas, pedido explícitamente
    # mismo criterio que el desglose "por Temporada" (season_at).
    season_at_sale: str | None
    # La SEMANA de temporada (1-16) de cada movimiento, sin la temporada
    # delante: la cascada de Transferencias agrupa todas las semanas 05 de
    # cualquier temporada en la misma columna. `None` cuando no se puede
    # situar la fecha (sin WorldContext del país, o movimiento sin fecha).
    week_at_sale: int | None
    week_at_purchase: int | None
    # Reutilizados por el filtro de temporadas para recalcular los desgloses
    # "por habilidad más alta"/"por hora de puja" sobre el subconjunto
    # filtrado sin tener que rehacer la consulta, mismo criterio que
    # `by_top_skill` (sin Balón Parado) y `by_bid_hour`.
    top_skill_at_sale: str | None
    bid_hour_at_sale: str | None
    # HL-161: columnas de la tabla "Detalle" que faltaban frente al Excel
    # del usuario (pedido 2026-08-04), "?" en vez de None/vacío cuando de
    # verdad no hay forma de saberlo, para que se note en la tabla que es
    # un hueco y no un cero.
    native_country: str
    native_country_code: str | None
    character: str
    specialty: str
    tsi_at_purchase: int | str
    tsi_at_sale: int | str
    delta_tsi: int | str
    commission_amount: float | str
    roi_pct: float | str
    destination_country: str
    destination_country_code: str | None
    # La zona del mapa de Transferencias (2026-11-27): el código ISO en
    # minúscula, salvo las cuatro ligas británicas, que van por separado
    # («gb-eng», «gb-sct», «gb-wls», «gb-nir»), y Oceanía, que es UNA sola
    # zona aunque sean varios países («oc», regla del usuario). `None` = no se
    # sabe, y en el mapa va al círculo de «sin determinar».
    destination_region: str | None
    native_region: str | None
    # HL-161: edad en la venta como número decimal (años + días/112), para
    # graficar (color por edad, pedido 2026-08-04), no para tabla. Mismo
    # criterio que el desglose "por Edad": snapshot real si existe, si no
    # el backfill reconstruido; "?" solo si de verdad no hay ninguno.
    age_at_sale: float | str
    # 2026-08-05: tabla "Detalle" de 43 columnas, pedida explícitamente tras
    # confirmar la fórmula de ROI. Edad de compra: mismo criterio que
    # age_at_sale (snapshot real primero, backfill reconstruido después),
    # ancla en `purchased_at`.
    age_at_purchase: float | str
    # Habilidades AL ENTRAR (snapshot real más cercano a purchased_at, en o
    # después, nunca reconstruidas: a diferencia de la edad, no son función
    # pura del tiempo, entrenar sí las cambia. "?" si nunca hubo un
    # player_snapshot cerca de la compra, p. ej. jugadores del backfill
    # histórico comprados antes de que esta app existiera).
    experience_at_purchase: int | str
    leadership_at_purchase: int | str
    form_at_purchase: int | str
    stamina_at_purchase: int | str
    keeper_at_purchase: int | str
    defending_at_purchase: int | str
    playmaking_at_purchase: int | str
    winger_at_purchase: int | str
    passing_at_purchase: int | str
    scoring_at_purchase: int | str
    set_pieces_at_purchase: int | str
    # Habilidades AL SALIR (snapshot real más cercano a la venta/salida, en o
    # antes), mismo criterio, sin Liderazgo (no se pidió "al salir").
    experience_at_sale: int | str
    form_at_sale: int | str
    stamina_at_sale: int | str
    keeper_at_sale: int | str
    defending_at_sale: int | str
    playmaking_at_sale: int | str
    winger_at_sale: int | str
    passing_at_sale: int | str
    scoring_at_sale: int | str
    set_pieces_at_sale: int | str
    days_since_purchase: int | str
    saldo_per_delta_tsi: float | str
    # 2026-08-05, pedido explícitamente: un jugador que sale de la
    # plantilla SIN transferencia real en transfersteam.xml fue despedido
    # cuenta como venta a $0 (no "sigue en la plantilla" ni "desconocido").
    # Este flag distingue esa venta sintética de una venta real en la UI.
    is_departure_without_sale: bool
    # False cuando de ese jugador no se guardo NUNCA un salario: solo se
    # conoce por el historial de transferencias, asi que su coste de
    # salarios es 0 por ignorancia y el saldo sale mejor de lo que fue. La
    # tabla pone «?» en vez de un cero que parece calculado.
    # Partidos que jugo de verdad con nosotros (al menos un minuto). Sale del
    # censo del stint, que es una alineacion por partido y por eso se hace una
    # sola vez. "?" mientras no se haya hecho: no se estima con lo que haya
    # suelto, porque `player_match_ratings` solo guarda el ultimo partido de
    # cada sync y daria un numero mucho menor que el real.
    games_with_us: int | str = "?"
    salary_known: bool = True
    #: `observado` | `estimado` | `desconocido`, de donde sale `salary_total`.
    salary_source: str = "observado"
    # Identificador de la ETAPA: dos filas del mismo jugador comparten
    # ht_player_id, asi que la pantalla necesita otra cosa para
    # distinguirlas y para saber a cual apunta una edicion.
    stint_id: int | None = None
    # Lo invertido en la etapa (compra o ascenso + salarios + listados +
    # comision perdida en autotraspasos). Lo usan los desgloses por ROI para
    # sumar antes de dividir.
    total_cost: int = 0
    #: Comision perdida en los autotraspasos de la etapa (2026-11-30): los
    #: movimientos con el club en los dos lados ya no son etapas, y lo que
    #: costaron se cobra aqui.
    self_transfer_cost: int = 0


def _build_breakdowns(sold_rows: list[PlayerBalanceRow]) -> dict[str, dict[str, float]]:
    """Repartos "por Entrenamiento / Temporada / Edad / Habilidad más alta /
    Hora de puja" a partir de filas YA construidas, reutilizado tanto para
    el total (todas las temporadas) como, con el filtro general de
    temporadas activo (pedido explícitamente 2026-08-04), para el
    subconjunto de una sola temporada. Cada fila ya trae sus etiquetas
    calculadas con el mismo criterio de siempre, así que aquí solo se
    agrupa y se suma, nada de lógica de negocio duplicada."""
    by_training: dict[str, float] = {}
    by_season: dict[str, float] = {}
    by_age: dict[str, float] = {}
    by_top_skill: dict[str, float] = {}
    by_bid_hour: dict[str, float] = {}
    for r in sold_rows:
        if not r.is_sold or r.saldo is None:
            continue
        training_label = r.derived_training_skill or "Sin evidencia suficiente"
        by_training[training_label] = by_training.get(training_label, 0.0) + r.saldo
        season_label = r.season_at_sale or _UNKNOWN_SEASON
        by_season[season_label] = by_season.get(season_label, 0.0) + r.saldo
        age_label = (
            _age_bucket(int(r.age_at_sale)) if isinstance(r.age_at_sale, float) else _UNKNOWN_AGE
        )
        by_age[age_label] = by_age.get(age_label, 0.0) + r.saldo
        skill_label = r.top_skill_at_sale or _UNKNOWN_TOP_SKILL
        by_top_skill[skill_label] = by_top_skill.get(skill_label, 0.0) + r.saldo
        if r.bid_hour_at_sale:
            by_bid_hour[r.bid_hour_at_sale] = by_bid_hour.get(r.bid_hour_at_sale, 0.0) + r.saldo

    return {
        "by_training_type": {k: round(v, 2) for k, v in by_training.items()},
        "by_season": {
            k: round(by_season[k], 2)
            for k in sorted(
                by_season,
                key=lambda s: (s == _UNKNOWN_SEASON, s.removeprefix("Temporada ").zfill(6)),
            )
        },
        "by_age_bucket": {k: round(by_age[k], 2) for k in _AGE_LABELS_ORDER if k in by_age},
        "by_top_skill": {
            **{
                SKILL_LABELS[f]: round(by_top_skill[SKILL_LABELS[f]], 2)
                for f in _TOP_SKILL_FIELDS
                if SKILL_LABELS[f] in by_top_skill
            },
            **(
                {_UNKNOWN_TOP_SKILL: round(by_top_skill[_UNKNOWN_TOP_SKILL], 2)}
                if _UNKNOWN_TOP_SKILL in by_top_skill
                else {}
            ),
        },
        "by_bid_hour": {
            k: round(by_bid_hour[k], 2) for k in _BID_HOUR_LABELS_ORDER if k in by_bid_hour
        },
    }


@dataclass
class PlayerBalanceResponse:
    team_name: str
    currency: str
    players: list[PlayerBalanceRow]
    total_saldo: float
    unknown_purchase_count: int
    by_training_type: dict[str, float]
    by_season: dict[str, float]
    by_age_bucket: dict[str, float]
    by_top_skill: dict[str, float]
    by_bid_hour: dict[str, float]
    # HL-161, 2026-08-04: <Stats> de transfersteam.xml, TODA la historia
    # de compraventas del equipo (no solo lo que esta app pudo reconstruir
    # jugador por jugador), pedido explícitamente para los KPI de
    # "Resumen". Ver `Team.transfer_total_*` en sync_team.py.
    transfer_total_buys: float
    transfer_total_sales: float
    transfer_number_buys: int
    transfer_number_sales: int


@dataclass(frozen=True, slots=True)
class PuntoDeCosto:
    """Lo que llevaba costado un jugador en `momento` y la comisión que se
    habría llevado el agente si se hubiera vendido entonces."""

    momento: datetime
    costo: float
    comision: float | None


class PlayerBalanceQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._serie_pedida: int | None = None
        self._serie: list[PuntoDeCosto] = []
        self._s = session

    async def serie_de_costo(self, team_id: int, ht_player_id: int) -> list[PuntoDeCosto]:
        """El costo acumulado y la comisión del agente de un jugador, una vez
        por semana desde su llegada y hoy. Se arma en la misma pasada que el
        balance, para que la cuenta sea exactamente la de «Costo hasta ahora».
        Vacía si no está en el club."""
        self._serie_pedida = ht_player_id
        self._serie = []
        try:
            await self.get(team_id)
            return list(self._serie)
        finally:
            self._serie_pedida = None

    async def get(
        self,
        team_id: int,
        season: str | None = None,
        a_la_fecha: datetime | None = None,
        solo_activos: bool = False,
    ) -> PlayerBalanceResponse | None:
        """`season`: filtro general de temporadas, pedido explícitamente
        2026-08-04, `None`/"all" trae todo (comportamiento de siempre); un
        valor real de `by_season` (p. ej. "Temporada 83") limita "Detalle" y
        los desgloses NO-temporada a las ventas cerradas esa temporada. Los
        KPI de "Resumen" (transfer_total_*) quedan fuera a propósito: son un
        agregado de TODA la historia que entrega Hattrick, no algo que se
        pueda recortar por temporada sin datos por transacción que Hattrick
        no da.

        `a_la_fecha`: el balance de los jugadores ACTIVOS como si fuera ese
        momento, con los sueldos cobrados hasta entonces y la comisión del
        agente de entonces. Lo usan los avisos del precio de equilibrio
        (2026-11-21) para saber cuál era en la visita anterior.

        `solo_activos`: sólo los que siguen en el club (2026-11-23, pedido del
        usuario: Novedades tardaba). Los avisos del precio de equilibrio sólo
        miran a los activos, y calculaban el balance de los cientos que han
        pasado por el club --sus sueldos semana a semana-- para tirarlo. Los
        agregados de la respuesta salen entonces sólo de ellos."""
        team = await self._s.get(m.Team, team_id)
        if team is None:
            return None

        # CHPP devuelve todos los importes reales (compra, venta, salario,
        # ingreso por venta de jugadores) en la moneda base del juego, no en
        # la moneda local del equipo, hace falta dividir por la tasa del
        # país (Colombia = 10) igual que ya hace squad.py con purchase_price
        # y salary. Los precios ESCRITOS A MANO no se tocan: el usuario ya
        # los teclea en su propia moneda.
        rate = team.currency_rate or 1.0

        def conv(v: int | None) -> int | None:
            return None if v is None else int(round(v / rate))

        # Todos los que han pasado por el club, sigan o no, append-only,
        # nunca se borran (ver `Player.left_team_at`).
        # Las columnas que esta pantalla lee, no las 42 de la tabla
        # (2026-09-26). `Player` guarda también el rastro del sync --fechas de
        # comprobación, banderas de enriquecimiento, ids de transferencia-- que
        # aquí no pinta nada. Con `raiseload` para que no se cuele un uso
        # nuevo en silencio.
        players = list(
            (
                await self._s.execute(
                    select(m.Player)
                    .where(
                        m.Player.team_id == team_id,
                        *((m.Player.left_team_at.is_(None),) if solo_activos else ()),
                    )
                    .options(
                        load_only(
                            m.Player.ht_player_id,
                            m.Player.ht_player_id_is_transfer,
                            m.Player.first_name,
                            m.Player.last_name,
                            m.Player.left_team_at,
                            m.Player.purchase_price,
                            m.Player.purchase_price_manual,
                            m.Player.purchased_at,
                            m.Player.purchased_at_manual,
                            m.Player.arrived_at,
                            m.Player.sale_price,
                            m.Player.sold_at,
                            m.Player.listing_count,
                            m.Player.last_known_salary,
                            m.Player.tsi_at_purchase,
                            m.Player.tsi_at_sale,
                            m.Player.age_years_at_purchase,
                            m.Player.age_days_at_purchase,
                            m.Player.age_years_at_sale,
                            m.Player.age_days_at_sale,
                            m.Player.native_country,
                            m.Player.destination_country,
                            m.Player.destination_country_id,
                            m.Player.destination_league_id,
                            m.Player.buyer_team_id,
                            m.Player.mother_club_team_id,
                            m.Player.games_played_for_us,
                            m.Player.specialty,
                            m.Player.agreeability,
                            raiseload=True,
                        )
                    )
                )
            ).scalars()
        )
        if not players:
            return PlayerBalanceResponse(
                team_name=team.name,
                currency=team.currency_name,
                players=[],
                total_saldo=0.0,
                unknown_purchase_count=0,
                by_training_type={},
                by_season={},
                by_age_bucket={},
                by_top_skill={},
                by_bid_hour={},
                transfer_total_buys=conv(team.transfer_total_buys) or 0,
                transfer_total_sales=conv(team.transfer_total_sales) or 0,
                transfer_number_buys=team.transfer_number_buys,
                transfer_number_sales=team.transfer_number_sales,
            )

        # "Canterano" (CORRECCIÓN 2026-08-04, pedido explícitamente): antes
        # se miraba si el jugador pasó por `YouthPlayer`/`FormerYouthPlayer`
        # el escaneo de cantera de esta app, que solo cubre jugadores
        # vistos DESDE que existe esa sincronización. El backfill histórico
        # de transferencias trae ~470 jugadores que nunca pasaron por ahí,
        # así que ese criterio los daba todos por "comprados" aunque de
        # verdad fueran de tu cantera. El dato real de Hattrick es
        # `MotherClub/TeamID == este equipo` (de playerdetails.xml, ver
        # `_apply_player_enrichment`), funciona para cualquier jugador, sin
        # importar cuándo pasó por el club.

        # Historial de salario por jugador, lo que de verdad se sincronizó,
        # con huecos; el motor de dominio extrapola.
        # Una fila por ETAPA, no por jugador (2026-08-22, pedido
        # explícitamente). Quien pasó dos veces por el club tuvo dos
        # inversiones distintas, con su propio precio, su propio saldo y su
        # propio ROI; mezclarlas en una fila daba cosas imposibles, como
        # "comprado en 2026, vendido en 2022".
        etapas = list(
            (
                await self._s.execute(
                    select(m.PlayerStint)
                    .where(m.PlayerStint.team_id == team_id)
                    .order_by(m.PlayerStint.left_at, m.PlayerStint.arrived_at)
                )
            ).scalars()
        )
        jugador_por_id = {p.id: p for p in players}

        # Puente para quien todavía no ha recorrido su libro de
        # transferencias: mientras no lo haga no tiene etapas, y sin este
        # respaldo su pantalla de Transferencias saldría vacía. A cada jugador
        # sin etapa se le arma una en memoria con lo que hay en su ficha, que
        # es exactamente lo que la app usaba antes.
        #
        # Alcanza también a quien nunca se compró ni se vendió -un canterano
        # que sigue en la plantilla no deja movimiento en el libro-, para que
        # siga saliendo en la tabla con su compra en "?" como hasta ahora.
        con_etapa = {e.player_id for e in etapas}
        # La compra y la venta de la ficha pueden venir de un AUTOTRASPASO
        # (el club en los dos lados), escritas antes del 2026-11-30. Ésas no
        # son ni compra ni venta: el puente no las usa (caso Arles Blandón,
        # que sin esto volvía a salir comprado y vendido el mismo día).
        de_autotraspaso = {
            (ht_id, _sin_tz(cuando))
            for ht_id, cuando in (
                await self._s.execute(
                    select(m.TeamTransfer.ht_player_id, m.TeamTransfer.deadline).where(
                        m.TeamTransfer.team_id == team_id,
                        m.TeamTransfer.counterpart_team_id == team.ht_team_id,
                    )
                )
            ).all()
        }

        def _real(ht_id: int, cuando: datetime | None) -> bool:
            return cuando is not None and (ht_id, _sin_tz(cuando)) not in de_autotraspaso

        for p in players:
            if p.id in con_etapa:
                continue
            compra_real = _real(p.ht_player_id, p.purchased_at)
            venta_real = _real(p.ht_player_id, p.sold_at)
            etapas.append(
                m.PlayerStint(
                    player_id=p.id,
                    ht_player_id=p.ht_player_id,
                    team_id=team_id,
                    arrived_at=p.purchased_at if compra_real else None,
                    arrival_price=p.purchase_price if compra_real else None,
                    left_at=(p.sold_at if venta_real else None) or p.left_team_at,
                    sale_price=p.sale_price if venta_real else None,
                    buyer_team_id=p.buyer_team_id if venta_real else None,
                    games_played_for_us=p.games_played_for_us,
                )
            )
        # `last_known_salary` no guarda su propio instante: representa la
        # ultima etapa que conocemos del jugador. Si volvio al club, usarlo en
        # una etapa anterior sin snapshots trasladaria hacia atras el salario
        # de su paso mas reciente.
        latest_stint_by_player: dict[int, m.PlayerStint] = {}

        def stint_order_key(stint: m.PlayerStint) -> tuple[int, datetime]:
            arrived_at = stint.arrived_at
            if arrived_at is None:
                return (0, datetime.min.replace(tzinfo=UTC))
            if arrived_at.tzinfo is None:
                arrived_at = arrived_at.replace(tzinfo=UTC)
            else:
                arrived_at = arrived_at.astimezone(UTC)
            return (1, arrived_at)

        for stint in etapas:
            latest = latest_stint_by_player.get(stint.player_id)
            if latest is None or stint_order_key(stint) > stint_order_key(latest):
                latest_stint_by_player[stint.player_id] = stint

        player_ids = [p.id for p in players]
        # LAS SIETE COLUMNAS QUE SE USAN, NO LAS CUARENTA Y CINCO QUE HAY
        # (2026-09-26). Esta era la consulta más cara de toda la aplicación:
        # el 27 % de los bytes que la base entregaba, medido pantalla por
        # pantalla, y la dispara tanto Transferencias como el Panel. Traía la
        # fila entera --habilidades, goles, lesiones, el hash de 32 bytes--
        # para leer el sueldo, el TSI, la edad y el país.
        #
        # `raiseload=True` es la parte que importa: si alguien añade mañana un
        # uso de otra columna, revienta aquí con un error claro en vez de
        # pedirla por lo bajo una vez por jugador.
        snapshots = list(
            (
                await self._s.execute(
                    select(m.PlayerSnapshot)
                    .where(m.PlayerSnapshot.player_id.in_(player_ids))
                    .order_by(m.PlayerSnapshot.captured_at)
                    .options(
                        load_only(
                            m.PlayerSnapshot.player_id,
                            m.PlayerSnapshot.captured_at,
                            m.PlayerSnapshot.salary,
                            m.PlayerSnapshot.tsi,
                            m.PlayerSnapshot.age_years,
                            m.PlayerSnapshot.age_days,
                            m.PlayerSnapshot.country_id,
                            # Las once de «al entrar / al salir» y la habilidad
                            # dominante, que se leen por `getattr` y por eso no
                            # se ven buscando accesos a mano. Las encontró
                            # `raiseload`, que para eso está.
                            m.PlayerSnapshot.keeper,
                            m.PlayerSnapshot.defending,
                            m.PlayerSnapshot.playmaking,
                            m.PlayerSnapshot.winger,
                            m.PlayerSnapshot.passing,
                            m.PlayerSnapshot.scoring,
                            m.PlayerSnapshot.set_pieces,
                            m.PlayerSnapshot.stamina,
                            m.PlayerSnapshot.experience,
                            m.PlayerSnapshot.leadership,
                            m.PlayerSnapshot.form,
                            raiseload=True,
                        )
                    )
                )
            ).scalars()
        )
        salary_by_player: dict[int, list[SalarySnapshot]] = {}
        snapshots_by_player: dict[int, list[m.PlayerSnapshot]] = {}
        for snap in snapshots:
            salary_by_player.setdefault(snap.player_id, []).append(
                SalarySnapshot(captured_at=snap.captured_at, salary=conv(snap.salary) or 0)
            )
            snapshots_by_player.setdefault(snap.player_id, []).append(snap)

        # Desde cuándo la aplicación mira de verdad. Antes de esta fecha no
        # vio nada, y eso permite distinguir una fecha de salida REAL de una
        # fecha de detección (ver `salida_sellada` más abajo).
        primera_foto = snapshots[0].captured_at if snapshots else None

        # Sueldos de antes de Hattrick Lens. Hattrick no publica hacia atras lo que
        # cobraba nadie, asi que las etapas anteriores a la primera
        # sincronizacion llevan el sueldo a cero por ignorancia, contarlo asi
        # es equivocarse el 100 %. La curva se ajusta con las semanas del
        # PROPIO club en las que TSI y sueldo se conocen a la vez.
        modelo = ajustar(
            [
                LecturaDeSueldo(
                    tsi=snap.tsi,
                    edad=snap.age_years + (snap.age_days or 0) / 112,
                    salario=snap.salary,
                )
                for snap in snapshots
                if snap.tsi and snap.salary and snap.age_years is not None
            ]
        )
        # Cada jugador se sienta a una distancia estable de la curva, y esa
        # distancia se conserva a lo largo de su carrera. Una sola lectura suya
        # baja el error del 28,7 % al 5,9 %, asi que el relleno de fichas de
        # ex-jugadores no rescata un dato: rescata la etapa entera.
        anclas: dict[int, float] = {}
        if modelo is not None:
            for pid, snaps in snapshots_by_player.items():
                sesgos = sorted(
                    sesgo
                    for snap in snaps
                    if snap.tsi and snap.salary and snap.age_years is not None
                    for sesgo in [
                        modelo.ancla_de(
                            LecturaDeSueldo(
                                tsi=snap.tsi,
                                edad=snap.age_years + (snap.age_days or 0) / 112,
                                salario=snap.salary,
                            )
                        )
                    ]
                    if sesgo is not None
                )
                # La mediana y no la media: una lectura tomada justo al subir
                # de habilidad no debe arrastrar el nivel de toda la etapa.
                if sesgos:
                    anclas[pid] = sesgos[len(sesgos) // 2]

        # Intentos de venta enumerados, pedido explícitamente 2026-08-08,
        # solo cubre lo detectado desde que existe player_listing_attempts
        # (0038); `listing_count` sigue siendo el total real (puede ser
        # mayor si hubo intentos antes de esa fecha).
        listing_attempt_rows = list(
            (
                await self._s.execute(
                    select(m.PlayerListingAttempt)
                    .where(m.PlayerListingAttempt.player_id.in_(player_ids))
                    .order_by(m.PlayerListingAttempt.detected_at)
                )
            ).scalars()
        )
        listing_attempts_by_player: dict[int, list[ListingAttemptRow]] = {}
        for attempt in listing_attempt_rows:
            listing_attempts_by_player.setdefault(attempt.player_id, []).append(
                ListingAttemptRow(
                    highest_bid=conv(attempt.highest_bid),
                    detected_at=attempt.detected_at.isoformat(),
                )
            )

        def snapshot_at(player_id: int, when: datetime) -> m.PlayerSnapshot | None:
            candidates = [
                s for s in snapshots_by_player.get(player_id, []) if s.captured_at <= when
            ]
            return candidates[-1] if candidates else None

        def snapshot_at_or_after(player_id: int, when: datetime) -> m.PlayerSnapshot | None:
            """Igual que `snapshot_at` pero hacia adelante, para "al
            entrar" (compra): no puede haber `player_snapshots` de ANTES de
            la compra (el jugador no era nuestro todavía), así que el
            candidato correcto es el primero capturado en o después de
            `purchased_at` (2026-08-05, tabla Detalle de 43 columnas)."""
            candidates = [
                s for s in snapshots_by_player.get(player_id, []) if s.captured_at >= when
            ]
            return candidates[0] if candidates else None

        # Temporada de Hattrick en la semana de cada venta (para el desglose
        # "por Temporada"). `worlddetails.xml` trae la temporada
        # de TODOS los países, no una sola, cada uno tiene la SUYA (Suecia
        # 95, Colombia 83, Grecia 80, verificado en vivo). Antes se cogía
        # "la fila de WorldContext más reciente" sin más, lo cual da
        # cualquier país al azar en cuanto hay más de una fila, ahora se
        # filtra por `Team.ht_league_id` (de teamdetails.xml), el país real
        # de ESTE equipo. La fecha ya no se resta contra el instante arbitrario
        # del último sync: se convierte con la regla semanal canónica, anclada
        # en Season + MatchRound. Así funciona igual en pasado, presente y
        # futuro, y una venta posterior por minutos al sync nunca inventa la
        # temporada siguiente.
        world = (
            await self._s.scalar(
                select(m.WorldContext).where(m.WorldContext.ht_league_id == team.ht_league_id)
            )
            if team.ht_league_id is not None
            else None
        )
        country_rows = (
            await self._s.execute(
                select(
                    m.WorldContext.country_id,
                    m.WorldContext.country_code,
                    m.WorldContext.country_name,
                    m.WorldContext.ht_league_id,
                    m.WorldContext.league_name,
                ).where(m.WorldContext.country_code != "")
            )
        ).all()
        # De la LIGA del comprador al código del país (2026-11-27): casa
        # siempre, a diferencia del nombre, que llega en el idioma del usuario.
        country_codes_by_league = {
            int(league_id): str(country_code).upper()
            for _cid, country_code, _cname, league_id, _lname in country_rows
            if league_id
        }
        country_codes_by_id = {
            int(country_id): str(country_code).upper()
            for country_id, country_code, _country_name, _league, _lname in country_rows
        }
        country_names_by_id = {
            int(country_id): str(country_name)
            for country_id, _country_code, country_name, _league, _lname in country_rows
            if country_name
        }
        # EL NOMBRE, POR LOS DOS LADOS (2026-11-27). El país de nacimiento se
        # guarda a veces con el nombre del país en su idioma («Deutschland»,
        # del snapshot) y a veces con el de la LIGA en el idioma del usuario
        # («Alemania», de `NativeLeagueName`). Sólo se buscaba el primero, y en
        # producción 27 jugadores con nacionalidad a la vista acababan en el
        # círculo de «sin determinar» del mapa.
        nombres_de_pais: list[tuple[str, str, int]] = []
        for _cid, country_code, country_name, league_id, league_name in country_rows:
            for nombre in (country_name, league_name, *_OTROS_NOMBRES.get(str(country_code), ())):
                if nombre:
                    nombres_de_pais.append(
                        (str(nombre).strip().casefold(), str(country_code), int(league_id or 0))
                    )
        country_codes_by_name = {
            nombre: country_code.upper() for nombre, country_code, _league in nombres_de_pais
        }
        # La zona del mapa sale de la LIGA y no del código: las cuatro ligas
        # británicas comparten «GB» y en el mapa van cada una con su color.
        region_by_league = {
            int(league_id): _region_del_mapa(str(country_code), int(league_id))
            for _cid, country_code, _cname, league_id, _lname in country_rows
            if league_id
        }
        region_by_country_id = {
            int(country_id): region_by_league[int(league_id)]
            for country_id, _code, _cname, league_id, _lname in country_rows
            if country_id and league_id
        }
        region_by_name = {
            nombre: region_by_league[league_id]
            for nombre, _code, league_id in nombres_de_pais
            if league_id
        }

        def week_number(when: datetime | None) -> int | None:
            """El "05" de 83-05: la semana dentro de la temporada.

            Se descarta la temporada a propósito. La pregunta que responde la
            cascada es "en qué semana del calendario me va bien vender", y
            para eso una venta de 83-05 y otra de 81-05 son la misma semana.
            """
            if when is None:
                return None
            etiqueta = season_week_for_datetime(world, when)
            if not etiqueta or "-" not in etiqueta:
                return None
            try:
                return int(etiqueta.split("-")[1])
            except ValueError:
                return None

        # La misma fecha se pregunta MILES de veces: cada cobro semanal de
        # cada etapa quiere saber de qué temporada es, y los cobros caen todos
        # en las mismas fechas. Medido el 2026-10-03 con 601 etapas: 31.448
        # llamadas, y detrás de cada una un cálculo de semana ISO. Eran 450 ms
        # de los 500 que tardaba la pantalla de Transferencias en responder.
        # Con la respuesta guardada quedan unas pocas decenas de cálculos
        # reales. El diccionario vive dentro de la petición y se tira con
        # ella, así que no hay nada que invalidar.
        cache_de_temporada: dict[datetime, str] = {}

        def season_at(when: datetime | None) -> str:
            if when is None:
                return _UNKNOWN_SEASON
            guardada = cache_de_temporada.get(when)
            if guardada is not None:
                return guardada
            season = season_for_datetime(world, when)
            etiqueta = _UNKNOWN_SEASON if season is None else f"Temporada {season}"
            cache_de_temporada[when] = etiqueta
            return etiqueta

        # Comisión de club anterior EXACTA, HL-161, 2026-08-14. Reemplaza
        # por completo el reparto heurístico de "reventa futura de origen
        # desconocido" que vivía aquí (repartida proporcionalmente entre
        # candidatos, `resale_bonus.py`, ya eliminado): cada reventa real
        # de un ex-jugador nuestro es una fila propia en
        # `previous_club_bonuses`, calculada partido a partido cuando se
        # detecta (ver `_check_previous_club_bonus` en sync_team.py), no
        # una aproximación.
        #
        # A LA ETAPA, NO AL JUGADOR (2026-11-30). Se sumaba a cada etapa del
        # jugador, así que quien pasó dos veces por el club lo cobraba dos
        # veces (José Alejandro Mora, 19.200 de más). Cada reventa va a la
        # etapa cuya venta es la última anterior a ella; si no hay ninguna,
        # a la más reciente, que es lo que pasaba con una sola etapa.
        bonus_rows = (
            await self._s.execute(
                select(
                    m.PreviousClubBonus.ht_player_id,
                    m.PreviousClubBonus.amount,
                    m.PreviousClubBonus.resale_deadline,
                ).where(m.PreviousClubBonus.player_id.in_([p.id for p in players]))
            )
        ).all()
        etapas_del_jugador: dict[int, list[m.PlayerStint]] = {}
        for etapa in etapas:
            etapas_del_jugador.setdefault(etapa.ht_player_id, []).append(etapa)
        resale_por_etapa: dict[int, float] = {}
        for ht_player_id, amount, reventa in bonus_rows:
            suyas = etapas_del_jugador.get(ht_player_id, [])
            if not suyas:
                continue
            antes = [
                e
                for e in suyas
                if e.left_at is not None
                and reventa is not None
                and _sin_tz(e.left_at) <= _sin_tz(reventa)
            ]
            destino = (
                max(antes, key=lambda e: _sin_tz(e.left_at))  # type: ignore[arg-type]
                if antes
                else max(suyas, key=stint_order_key)
            )
            resale_por_etapa[id(destino)] = resale_por_etapa.get(id(destino), 0.0) + (
                conv(amount) or 0
            )

        # AUTOTRASPASOS (2026-11-30, opcion B del usuario): los movimientos del
        # libro con el club en los dos lados no son etapas; su comision
        # perdida se cobra dentro de la etapa que los contiene. Del lado de
        # la venta, que es el que paga al agente.
        autotraspasos: dict[int, list[tuple[datetime, int]]] = {}
        for ht_player_id, deadline, price in (
            await self._s.execute(
                select(
                    m.TeamTransfer.ht_player_id,
                    m.TeamTransfer.deadline,
                    m.TeamTransfer.price,
                ).where(
                    m.TeamTransfer.team_id == team_id,
                    m.TeamTransfer.is_buy.is_(False),
                    m.TeamTransfer.counterpart_team_id == team.ht_team_id,
                )
            )
        ).all():
            autotraspasos.setdefault(ht_player_id, []).append((deadline, price or 0))

        def coste_de_autotraspasos(
            ht_player_id: int,
            desde: datetime | None,
            hasta: datetime,
            academia: bool,
        ) -> int:
            total = 0
            for cuando, precio in autotraspasos.get(ht_player_id, []):
                c = _sin_tz(cuando)
                if desde is not None and c < _sin_tz(desde):
                    continue
                if c > _sin_tz(hasta):
                    continue
                pct = agent_pct_de_una_venta(
                    _sin_tz(desde) if desde is not None else c,
                    c,
                    is_academy_graduate=academia,
                )
                total += round((conv(precio) or 0) * pct)
            return total

        # Entrenamiento activo en la semana de cada venta (para agrupar
        # el saldo por tipo de entrenamiento, pedido explícitamente).
        training_rows = list(
            (
                await self._s.execute(
                    select(m.TrainingSnapshot)
                    .where(m.TrainingSnapshot.team_id == team_id)
                    .order_by(m.TrainingSnapshot.captured_at)
                )
            ).scalars()
        )

        def training_at(when: datetime | None) -> str | None:
            if when is None:
                return None
            candidates = [t for t in training_rows if t.captured_at <= when]
            if not candidates:
                return None
            return training_skill_name(candidates[-1].training_type)

        def salary_breakdown(
            purchased_at: datetime | None,
            end: datetime | None,
            economy_date: datetime | None,
            history: list[SalarySnapshot],
            fallback_salary: int,
        ) -> list[SalaryWeekSegment]:
            """Mismos pagos y carry-forward que el motor, agrupados por tramo."""
            if purchased_at is None or end is None:
                return []
            segments: list[SalaryWeekSegment] = []
            for payment_date in salary_payment_dates(purchased_at, end, economy_date):
                amount = salary_at(history, payment_date) if history else fallback_salary
                season = season_at(payment_date)
                if segments and segments[-1].salary == amount and segments[-1].season == season:
                    segments[-1].weeks += 1
                    segments[-1].total += amount
                else:
                    segments.append(
                        SalaryWeekSegment(
                            weeks=1,
                            salary=amount,
                            season=season,
                            total=amount,
                        )
                    )
            return segments

        def salary_history_for_stint(
            player_id: int,
            start: datetime | None,
            end: datetime,
        ) -> list[SalarySnapshot]:
            """Solo fotos tomadas mientras esta etapa pertenecia al club.

            El limite inferior no impide conservar el respaldo historico de
            `salary_at`: si la primera foto de ESTA etapa es posterior a la
            compra, sigue sirviendo para el cobro inmediato. Lo que no puede
            servir es una foto de una etapa posterior del mismo jugador.
            """
            if start is None:
                return []

            def utc_value(value: datetime) -> datetime:
                if value.tzinfo is None:
                    return value.replace(tzinfo=UTC)
                return value.astimezone(UTC)

            start_utc = utc_value(start)
            end_utc = utc_value(end)
            return [
                snapshot
                for snapshot in salary_by_player.get(player_id, [])
                if start_utc <= utc_value(snapshot.captured_at) <= end_utc
            ]

        rows: list[PlayerBalanceRow] = []
        total_saldo = 0.0
        unknown_count = 0

        for etapa in etapas:
            jugador = jugador_por_id.get(etapa.player_id)
            if jugador is None or etapa.excluded:
                continue
            p = jugador
            origen_desconocido = bool(getattr(etapa, "unknown_origin", False))
            # CANTERA ES DE LA ETAPA, NO DEL JUGADOR (2026-11-30, Humberto
            # Granada). El club de origen es del jugador para siempre, así que
            # quien salió de tu cantera, se vendió y volvió COMPRADO pasaba por
            # canterano también en la vuelta: su precio de compra se cambiaba
            # por el coste del ascenso (a Freddy Lemus, recomprado por 13,74 M,
            # se le contaban 2.000). Una etapa con compra no es de cantera.
            etapa_con_compra = etapa.arrival_transfer_id is not None or (
                etapa.arrival_price is not None
            )
            is_academy = (
                (not origen_desconocido)
                and not etapa_con_compra
                and (p.mother_club_team_id is not None and p.mother_club_team_id == team.ht_team_id)
            )
            # p.purchase_price viene crudo de CHPP (moneda base del juego,
            # no la local), hay que convertirlo. p.purchase_price_manual
            # es lo que el usuario tecleó a mano, ya en su propia moneda.
            purchase_price = conv(etapa.arrival_price)
            purchased_at = etapa.arrived_at
            is_manual = False
            if purchase_price is None and p.purchase_price_manual is not None:
                purchase_price = p.purchase_price_manual
                purchased_at = p.purchased_at_manual
                is_manual = True
            # EL CANTERANO LLEGÓ EL DÍA DE SU ASCENSO (2026-12-07, Ireneo
            # Rodríguez). Sin compra no había fecha de llegada, y sin ella no
            # se contaban sus sueldos desde el ascenso ni salía su «Precio de
            # venta vs costo». `ArrivalDate` es la llegada al club ACTUAL, así
            # que sólo vale para la etapa abierta.
            if purchased_at is None and is_academy and etapa.left_at is None:
                purchased_at = p.arrived_at
            sale_price = conv(etapa.sale_price)

            # 2026-08-05, edge case real encontrado en vivo (jugador
            # 461351045): se vendió en 2022, y volvió a la plantilla en
            # 2026 (recomprado), `sold_at`/`sale_price` de esa venta VIEJA
            # se quedan escritos para siempre (nunca se borran, ver
            # docstring de arriba), así que sin este chequeo el jugador
            # aparecía como "vendido" con datos de 2022 aunque estuviera
            # sentado hoy mismo en la plantilla. `left_team_at IS NULL` NO
            # sirve como señal aquí: el backfill histórico de
            # transfersteam.xml escribe `sold_at` directamente sin pasar
            # nunca por `mark_departed` (esa venta es de antes de que esta
            # app existiera), así que casi ningún vendido real tiene
            # `left_team_at` puesto, usarlo habría marcado como "activo"
            # a la mayoría de los 410 vendidos de verdad. La señal correcta
            # es un `player_snapshot` (de `players.xml`, solo trae quien
            # está HOY en la plantilla) capturado DESPUÉS de esa salida
            # si existe, es que volvió a verse en el roster desde entonces.
            # Con etapas ya no hace falta adivinar si "sigue en la
            # plantilla" mirando snapshots posteriores a una venta vieja: una
            # etapa sin fecha de salida ES la etapa en curso, y una cerrada
            # está cerrada aunque el jugador haya vuelto después en otra.
            is_currently_active = etapa.left_at is None
            # Un jugador que sale de la plantilla SIN que transfersteam.xml
            # reporte nunca una venta real fue despedido, cuenta como
            # venta a $0, no como "sigue en la plantilla" ni "desconocido".
            # Las reglas actuales de Hattrick no tienen retiro forzoso, así
            # que "salió sin venta" es en la práctica siempre un despido.
            is_departure_without_sale = etapa.left_at is not None and etapa.sale_price is None
            effective_sold_at = etapa.left_at
            effective_sale_price = (
                None if is_currently_active else sale_price if etapa.sale_price is not None else 0
            )
            # Una fecha sin zona ya es UTC (así salen de SQLite): `astimezone`
            # la tomaría por hora local.
            momento = a_la_fecha or datetime.now(UTC)
            if momento.tzinfo is not None:
                momento = momento.astimezone(UTC)
            as_of = momento.replace(tzinfo=None)
            stint_end = effective_sold_at or as_of
            stint_salary_history = salary_history_for_stint(p.id, purchased_at, stint_end)
            # El respaldo sin timestamp solo es atribuible al paso mas reciente
            # del jugador. En cualquier etapa anterior seria el sueldo de una
            # vuelta posterior disfrazado de dato historico.
            fallback_salary = (
                conv(p.last_known_salary) or 0 if latest_stint_by_player.get(p.id) is etapa else 0
            )

            # Solo se estima lo que NO se observo: donde hay lecturas, mandan
            # las lecturas.
            # Una salida SIN venta cuyo jugador no aparece en ninguna foto, y
            # con fecha posterior a la primera que guardamos, no se fue ese
            # día: se fue antes y ese día es cuando la aplicación se dio
            # cuenta. Medido 2026-09-04: las 56 salidas sin venta del club son
            # todas así --ni una tiene foto-- y 40 comparten exactamente la
            # misma fecha, la del barrido que las encontró.
            #
            # Da igual lo bueno que sea el sueldo semanal: el total lo fija el
            # número de cobros atravesados, y con una fecha de salida
            # inventada ese número también lo es. A trece de ellos se les
            # atribuían DIEZ AÑOS de plantilla. Eran 10,0 M de sueldo
            # estimado, el 27 % de todo lo estimado, sobre una duración que no
            # existe. Sin fecha creíble no se estima: se declara desconocido.
            salida_sellada = (
                is_departure_without_sale
                and not snapshots_by_player.get(p.id)
                and primera_foto is not None
                and effective_sold_at is not None
                and effective_sold_at > primera_foto
            )

            sueldo_estimado = 0
            if (
                modelo is not None
                and not stint_salary_history
                and not fallback_salary
                and not salida_sellada
            ):
                # Misma precedencia que usa la fila para la edad de venta, y
                # por el mismo motivo: los campos `*_at_sale` del JUGADOR
                # describen su salida MAS RECIENTE. En una etapa anterior de
                # alguien que volvio al club --85 de las 598-- serian el TSI y
                # la edad de otra vuelta, y el sueldo saldria de otro jugador.
                # La foto de la etapa, en cambio, siempre es suya.
                ultima = latest_stint_by_player.get(p.id) is etapa
                foto = snapshot_at(p.id, stint_end)
                if foto is not None:
                    tsi_ref: int | None = foto.tsi
                    edad_ref: float | None = foto.age_years + (foto.age_days or 0) / 112
                else:
                    tsi_ref = (p.tsi_at_sale or p.tsi_at_purchase) if ultima else None
                    if etapa.age_years_manual is not None:
                        edad_ref = etapa.age_years_manual + (etapa.age_days_manual or 0) / 112
                    elif ultima and p.age_years_at_sale is not None:
                        edad_ref = p.age_years_at_sale + (p.age_days_at_sale or 0) / 112
                    elif ultima and p.age_years_at_purchase is not None:
                        edad_ref = p.age_years_at_purchase + (p.age_days_at_purchase or 0) / 112
                    else:
                        edad_ref = None
                sueldo_estimado = (
                    conv(modelo.estimar(tsi_ref, edad_ref, ancla=anclas.get(p.id, 0.0))) or 0
                )

            record = PlayerTransferRecord(
                purchase_price=purchase_price,
                purchased_at=purchased_at,
                is_academy_graduate=is_academy,
                promotion_cost=_en_moneda(YOUTH_PROMOTION_COST, rate) if is_academy else 0,
                salary_history=stint_salary_history,
                fallback_salary=fallback_salary,
                estimated_salary=sueldo_estimado,
                listing_count=p.listing_count,
                sale_price=effective_sale_price,
                sold_at=effective_sold_at,
                economy_date=world.economy_date if world is not None else None,
                resale_bonus_share=resale_por_etapa.get(id(etapa), 0.0),
                # SQLite no conserva tzinfo en el viaje de ida y vuelta, así
                # que purchased_at/sold_at llegan naive, as_of debe serlo
                # también o la resta de fechas revienta (naive vs aware).
                as_of=as_of,
                self_transfer_cost=coste_de_autotraspasos(
                    p.ht_player_id, purchased_at, stint_end, is_academy
                ),
            )
            balance: PlayerBalance = compute_balance(record)
            # LA SERIE DE UN JUGADOR (2026-11-21, «Precio de venta vs costo» del
            # Comparador): el mismo registro, a otras fechas. Sólo su etapa
            # abierta, que es la que se puede vender.
            if (
                self._serie_pedida is not None
                and p.ht_player_id == self._serie_pedida
                and is_currently_active
                and purchased_at is not None
            ):
                # Una por semana desde su llegada, y la de hoy al final.
                llegada = (
                    purchased_at.astimezone(UTC) if purchased_at.tzinfo else purchased_at
                ).replace(tzinfo=None)
                momentos = []
                t_naive = llegada
                while t_naive < as_of:
                    momentos.append(t_naive)
                    t_naive += timedelta(days=7)
                momentos.append(as_of)
                for t_naive in momentos:
                    b = compute_balance(replace(record, as_of=t_naive))
                    self._serie.append(
                        PuntoDeCosto(
                            momento=t_naive.replace(tzinfo=UTC),
                            costo=(b.purchase_price or 0)
                            + b.salary_total
                            + b.listing_cost
                            + b.self_transfer_cost,
                            comision=agent_pct_de_una_venta(
                                purchased_at, t_naive, is_academy_graduate=is_academy
                            ),
                        )
                    )
            salary_breakdown_rows = salary_breakdown(
                purchased_at,
                effective_sold_at or record.as_of,
                record.economy_date,
                record.salary_history,
                record.fallback_salary,
            )

            training_label = training_at(effective_sold_at) if effective_sold_at else None
            # Lo que el usuario atribuyo a mano rellena huecos, nunca pisa un
            # dato real: si algun dia Hattrick devuelve el de verdad, gana el
            # de verdad. Es la regla de toda la app y aqui importa mas que en
            # ningun sitio, porque estos tres campos alimentan los desgloses.
            if training_label is None and etapa.training_type_manual is not None:
                training_label = training_name(etapa.training_type_manual)
            # Reutilizado tanto en la fila (para el filtro general de
            # temporadas, pedido explícitamente 2026-08-04) como en el
            # desglose "por Temporada" más abajo, mismo criterio, una sola
            # llamada.
            season_label_for_row = (
                season_at(effective_sold_at) if effective_sold_at is not None else None
            )
            derived_training_skill = (
                SKILL_LABELS.get(etapa.derived_training_skill, etapa.derived_training_skill)
                if etapa.derived_training_skill
                else None
            )
            derived_training_method = etapa.derived_training_method or "insufficient_evidence"
            if derived_training_method == "direct_maximum":
                derived_training_method_label = "Mayor aumento observado"
            elif derived_training_method == "season_levels":
                derived_training_method_label = (
                    f"Mayor suma de niveles en {season_label_for_row}"
                    if season_label_for_row
                    else "Mayor suma de niveles en la temporada de venta"
                )
            elif derived_training_method == "season_players":
                derived_training_method_label = "Empate en niveles · más jugadores"
            elif derived_training_method == "season_current_training":
                derived_training_method_label = "Empate · entrenamiento actual"
            elif derived_training_method == "season_skill_priority":
                derived_training_method_label = "Empate · prioridad de habilidades"
            else:
                derived_training_method_label = "Sin evidencia suficiente"

            # Edad en la venta (número decimal, años + días/112), reutilizada
            # tanto en la fila (para graficar) como en el desglose "por Edad"
            # más abajo, así que se calcula UNA vez aquí. Mismo criterio que
            # siempre: snapshot real si existe, si no el backfill.
            at_sale = (
                snapshot_at(p.id, effective_sold_at) if effective_sold_at is not None else None
            )
            age_at_sale: float | str = "?"
            if at_sale is not None:
                age_at_sale = round(at_sale.age_years + at_sale.age_days / 112, 2)
            elif (
                p.sold_at is not None
                and p.age_years_at_sale is not None
                and p.age_days_at_sale is not None
            ):
                age_at_sale = round(p.age_years_at_sale + p.age_days_at_sale / 112, 2)
            elif etapa.age_years_manual is not None:
                age_at_sale = round(etapa.age_years_manual + (etapa.age_days_manual or 0) / 112, 2)

            at_purchase = (
                snapshot_at_or_after(p.id, purchased_at) if purchased_at is not None else None
            )
            nationality_snapshot = at_sale or at_purchase
            if nationality_snapshot is None and snapshots_by_player.get(p.id):
                nationality_snapshot = snapshots_by_player[p.id][-1]
            native_country_code = (
                country_codes_by_id.get(nationality_snapshot.country_id)
                if nationality_snapshot is not None
                else None
            )
            if native_country_code is None and p.native_country:
                native_country_code = country_codes_by_name.get(p.native_country.strip().casefold())
            native_country = p.native_country or (
                country_names_by_id.get(nationality_snapshot.country_id)
                if nationality_snapshot is not None
                else None
            )
            destination_country_code = (
                (
                    country_codes_by_id.get(int(p.destination_country_id))
                    if p.destination_country_id
                    else None
                )
                or (
                    country_codes_by_league.get(int(p.destination_league_id))
                    if p.destination_league_id
                    else None
                )
                or (
                    country_codes_by_name.get(p.destination_country.strip().casefold())
                    if p.destination_country
                    else None
                )
            )
            native_region = (
                region_by_country_id.get(nationality_snapshot.country_id)
                if nationality_snapshot is not None
                else None
            ) or (
                region_by_name.get(p.native_country.strip().casefold())
                if p.native_country
                else None
            )
            destination_region = (
                (
                    region_by_country_id.get(int(p.destination_country_id))
                    if p.destination_country_id
                    else None
                )
                or (
                    region_by_league.get(int(p.destination_league_id))
                    if p.destination_league_id
                    else None
                )
                or (
                    region_by_name.get(p.destination_country.strip().casefold())
                    if p.destination_country
                    else None
                )
            )
            age_at_purchase: float | str = "?"
            if at_purchase is not None:
                age_at_purchase = round(at_purchase.age_years + at_purchase.age_days / 112, 2)
            elif p.age_years_at_purchase is not None and p.age_days_at_purchase is not None:
                age_at_purchase = round(p.age_years_at_purchase + p.age_days_at_purchase / 112, 2)

            # Igual que season_label_for_row: se calculan una vez y se
            # reutilizan tanto en la fila (filtro de temporadas) como en los
            # desgloses "por habilidad más alta"/"por hora de puja" más abajo.
            top_skill_for_row = _top_skill_label(at_sale) if at_sale is not None else None
            if top_skill_for_row is None and etapa.top_skill_manual:
                top_skill_for_row = SKILL_LABELS.get(etapa.top_skill_manual, etapa.top_skill_manual)
            # Hora de puja: solo tiene sentido si de verdad se cerró una
            # puja real, un despido (`effective_sold_at`) no cuenta.
            bid_hour_for_row = (
                _bid_hour_bucket(etapa.left_at)
                if etapa.left_at is not None and etapa.sale_price is not None
                else None
            )

            days_since_purchase: int | str = "?"
            if purchased_at is not None:
                end_for_days = effective_sold_at or datetime.now(UTC).replace(tzinfo=None)
                days_since_purchase = max((end_for_days - purchased_at).days, 0)

            # HL-161: columnas del Excel del usuario que faltaban (pedido
            # 2026-08-04), "?" cuando de verdad no hay forma de saberlo,
            # nunca 0 ni un guion que se confunda con un valor real.
            specialty_label = "?"
            if p.specialty is not None:
                specialty_label = SPECIALTIES.get(p.specialty) or "Ninguna"
            character_label = (
                PLAYER_AGREEABILITY.get(p.agreeability, "?") if p.agreeability is not None else "?"
            )
            tsi_purchase: int | str = p.tsi_at_purchase if p.tsi_at_purchase is not None else "?"
            tsi_sale: int | str = p.tsi_at_sale if p.tsi_at_sale is not None else "?"
            delta_tsi: int | str = (
                p.tsi_at_sale - p.tsi_at_purchase
                if p.tsi_at_purchase is not None and p.tsi_at_sale is not None
                else "?"
            )
            commission_amount: float | str = "?"
            if balance.is_sold and effective_sale_price is not None:
                commission_amount = round(effective_sale_price - balance.net_sale_proceeds, 2)
            # Lo invertido en esta etapa, expuesto aparte del ROI: los
            # desgloses por ROI suman PRIMERO todos los componentes de cada
            # grupo y dividen al final. Promediar los porcentajes de cada
            # etapa daria el mismo peso a uno de 10.000 que a uno de cinco
            # millones, que no es lo que se quiere saber.
            total_cost = (
                (balance.purchase_price or 0)
                + balance.salary_total
                + balance.listing_cost
                + balance.self_transfer_cost
            )
            roi_pct: float | str = "?"
            if balance.saldo is not None and total_cost > 0:
                roi_pct = round(balance.saldo / total_cost * 100, 2)
            # Ingresos por diferencia y no recalculando el neto de venta: así
            # `ingresos - gastos` da el saldo EXACTO, sin un redondeo suelto
            # que haga que las tres cifras no cuadren en pantalla.
            ingresos = None if balance.saldo is None else round(balance.saldo + total_cost, 2)
            saldo_per_delta_tsi: float | str = "?"
            if balance.saldo is not None and isinstance(delta_tsi, int) and delta_tsi != 0:
                saldo_per_delta_tsi = round(balance.saldo / delta_tsi, 2)

            rows.append(
                PlayerBalanceRow(
                    ht_player_id=p.ht_player_id,
                    stint_id=etapa.id,
                    name=f"{p.first_name} {p.last_name}".strip(),
                    is_academy_graduate=is_academy,
                    origin_unknown=origen_desconocido,
                    ht_player_id_is_transfer=bool(getattr(p, "ht_player_id_is_transfer", False)),
                    promotion_cost=_en_moneda(YOUTH_PROMOTION_COST, rate) if is_academy else 0,
                    is_purchase_price_manual=is_manual,
                    purchase_price=balance.purchase_price,
                    purchased_at=purchased_at.isoformat() if purchased_at else None,
                    sale_price=effective_sale_price,
                    sold_at=effective_sold_at.isoformat() if effective_sold_at else None,
                    salary_total=balance.salary_total,
                    salary_known=balance.salary_known,
                    salary_source=balance.salary_source,
                    games_with_us=(
                        etapa.games_played_for_us if etapa.games_played_for_us is not None else "?"
                    ),
                    salary_breakdown=salary_breakdown_rows,
                    listing_count=p.listing_count,
                    listing_attempts=listing_attempts_by_player.get(p.id, []),
                    listing_cost=balance.listing_cost,
                    agent_pct=balance.agent_pct if balance.is_sold else None,
                    # Un canterano no necesita fecha: su primera venta paga al
                    # agente un porcentaje fijo (2026-12-07, reporte del
                    # usuario: «se le debe dar tratamiento de canterano»).
                    # Casi ninguno la tiene, y sin esto el simulador decía de
                    # todos que no se sabía cuándo llegaron.
                    agent_pct_if_sold_now=(
                        None
                        if balance.is_sold or (purchased_at is None and not is_academy)
                        else agent_pct_de_una_venta(
                            # Al canterano no le cuenta: cualquier fecha vale.
                            purchased_at or as_of,
                            as_of,
                            is_academy_graduate=is_academy,
                        )
                    ),
                    resale_bonus_share=balance.resale_bonus_share,
                    saldo=balance.saldo,
                    ingresos=ingresos,
                    gastos=round(total_cost, 2),
                    is_sold=balance.is_sold,
                    training_at_sale=training_label,
                    derived_training_skill=derived_training_skill,
                    derived_training_levels=etapa.derived_training_levels,
                    derived_training_method=derived_training_method,
                    derived_training_method_label=derived_training_method_label,
                    season_at_sale=season_label_for_row,
                    week_at_sale=week_number(effective_sold_at),
                    week_at_purchase=week_number(purchased_at),
                    top_skill_at_sale=top_skill_for_row,
                    bid_hour_at_sale=bid_hour_for_row,
                    native_country=native_country or "?",
                    native_country_code=native_country_code,
                    character=character_label,
                    specialty=specialty_label,
                    tsi_at_purchase=tsi_purchase,
                    tsi_at_sale=tsi_sale,
                    delta_tsi=delta_tsi,
                    commission_amount=commission_amount,
                    roi_pct=roi_pct,
                    total_cost=total_cost,
                    self_transfer_cost=balance.self_transfer_cost,
                    destination_country=p.destination_country or "?",
                    destination_country_code=destination_country_code,
                    destination_region=destination_region,
                    native_region=native_region,
                    age_at_sale=age_at_sale,
                    age_at_purchase=age_at_purchase,
                    experience_at_purchase=_skill_val(at_purchase, "experience"),
                    leadership_at_purchase=_skill_val(at_purchase, "leadership"),
                    form_at_purchase=_skill_val(at_purchase, "form"),
                    stamina_at_purchase=_skill_val(at_purchase, "stamina"),
                    keeper_at_purchase=_skill_val(at_purchase, "keeper"),
                    defending_at_purchase=_skill_val(at_purchase, "defending"),
                    playmaking_at_purchase=_skill_val(at_purchase, "playmaking"),
                    winger_at_purchase=_skill_val(at_purchase, "winger"),
                    passing_at_purchase=_skill_val(at_purchase, "passing"),
                    scoring_at_purchase=_skill_val(at_purchase, "scoring"),
                    set_pieces_at_purchase=_skill_val(at_purchase, "set_pieces"),
                    experience_at_sale=_skill_val(at_sale, "experience"),
                    form_at_sale=_skill_val(at_sale, "form"),
                    stamina_at_sale=_skill_val(at_sale, "stamina"),
                    keeper_at_sale=_skill_val(at_sale, "keeper"),
                    defending_at_sale=_skill_val(at_sale, "defending"),
                    playmaking_at_sale=_skill_val(at_sale, "playmaking"),
                    winger_at_sale=_skill_val(at_sale, "winger"),
                    passing_at_sale=_skill_val(at_sale, "passing"),
                    scoring_at_sale=_skill_val(at_sale, "scoring"),
                    set_pieces_at_sale=_skill_val(at_sale, "set_pieces"),
                    days_since_purchase=days_since_purchase,
                    saldo_per_delta_tsi=saldo_per_delta_tsi,
                    is_departure_without_sale=is_departure_without_sale,
                )
            )
            if balance.saldo is None:
                unknown_count += 1
            else:
                total_saldo += balance.saldo

        # Filtro general de temporadas (pedido explícitamente 2026-08-04):
        # "all"/None trae todo, como siempre; un valor real de `by_season`
        # recorta "Detalle" y los desgloses NO-temporada a esa única
        # temporada, reutilizando las mismas etiquetas por fila que ya se
        # calcularon arriba, nunca recalculando nada distinto.
        season_filter_active = season is not None and season != "all"
        rows_for_response = (
            [r for r in rows if r.season_at_sale == season] if season_filter_active else rows
        )
        breakdowns = _build_breakdowns(rows_for_response)

        return PlayerBalanceResponse(
            team_name=team.name,
            currency=team.currency_name,
            players=rows_for_response,
            total_saldo=round(total_saldo, 2),
            unknown_purchase_count=unknown_count,
            by_training_type=breakdowns["by_training_type"],
            by_season=breakdowns["by_season"],
            by_age_bucket=breakdowns["by_age_bucket"],
            by_top_skill=breakdowns["by_top_skill"],
            by_bid_hour=breakdowns["by_bid_hour"],
            transfer_total_buys=conv(team.transfer_total_buys) or 0,
            transfer_total_sales=conv(team.transfer_total_sales) or 0,
            transfer_number_buys=team.transfer_number_buys,
            transfer_number_sales=team.transfer_number_sales,
        )


def _en_moneda(valor: int, rate: float) -> int:
    """Igual que el `conv` de dentro, pero para un valor que SIEMPRE existe.

    `conv` devuelve `None` solo cuando recibe `None`; usarlo con una constante
    obligaba a tratar como opcional algo que nunca falta.
    """
    return int(round(valor / rate))
