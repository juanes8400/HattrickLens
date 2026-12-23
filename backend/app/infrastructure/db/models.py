"""SQLAlchemy models, núcleo del sync. Ver docs/02-modelo-datos.md para el modelo completo.

Nota particionado: en PostgreSQL, player_snapshots es RANGE(captured_at) con PK
física (id, captured_at), eso vive en la migración (raw SQL). El ORM mapea id
como PK lógica; con sqlite (tests) funciona el autoincrement vía variant.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    case,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

PKBigInt = BigInteger().with_variant(Integer(), "sqlite")


class UtcDateTime(TypeDecorator[datetime]):
    """Fecha con zona en la base, SIN zona (UTC) en Python.

    La aplicación entera está escrita sobre fechas ingenuas en UTC, porque es
    lo que devuelve sqlite, que es donde se desarrolló y se probó todo. En
    Postgres, `timestamptz` vuelve CON zona, y entonces cualquier resta contra
    un `datetime.now(UTC).replace(tzinfo=None)` revienta con "can't subtract
    offset-naive and offset-aware datetimes". No se ve en local, no se ve en
    los tests, y aparece en cuanto hay datos reales en producción.

    En vez de repartir conversiones por cada consulta, se normaliza una sola
    vez, en la frontera: se guarda con zona (la columna sigue siendo
    `timestamptz`, no hace falta migrar nada) y se lee sin ella.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if dialect.name == "sqlite":
            # sqlite guarda texto sin desfase; una fecha con zona lo rompería.
            return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    """Identidad = cuenta de Hattrick. No hay email/contraseña propios de HT
    Lens: conectar vía OAuth con CHPP es el único inicio de sesión, y
    `ht_user_id` (UserID de CHPP) es la clave con la que se reconoce a un
    usuario que vuelve a conectar."""

    __tablename__ = "users"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_user_id: Mapped[int | None] = mapped_column(BigInteger, unique=True, index=True)
    login_name: Mapped[str | None] = mapped_column(String(64))
    email: Mapped[str | None] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(128))
    plan: Mapped[str] = mapped_column(String(16), default="free")
    created_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Los Parámetros de Juveniles, en JSON; ver `YouthParams` en
    #: `endpoints/academy`. `None` = nunca los ha tocado. Migración 0125.
    youth_params: Mapped[str | None] = mapped_column(Text)


class CHPPToken(Base):
    __tablename__ = "chpp_tokens"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    oauth_token_enc: Mapped[bytes] = mapped_column(LargeBinary)  # Fernet
    oauth_secret_enc: Mapped[bytes] = mapped_column(LargeBinary)  # Fernet
    key_version: Mapped[int] = mapped_column(SmallInteger, default=1)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active|revoked
    ht_user_id: Mapped[int | None] = mapped_column(BigInteger)


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_team_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    # Un único dueño por ahora (MVP): multi-manager/multi-club por usuario es
    # una tabla user_teams a futuro, no necesaria mientras cada equipo tiene
    # como mucho un manager conectado.
    owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    name: Mapped[str] = mapped_column(String(128))
    # EL CLUB PRINCIPAL DEL MANAGER, dicho por Hattrick (`IsPrimaryClub`).
    # Un manager puede llevar varios clubes y de su principal sale la moneda
    # que Hattrick enseña en los que no tienen pais propio, las ligas
    # internacionales. `None` = todavia no se ha leido de Hattrick.
    is_primary_club: Mapped[bool | None] = mapped_column(Boolean)
    #: Cuándo corrió por última vez el paso del mercado comparable.
    #:
    #: YA NO DECIDE NADA (2026-10-26). Fue la puerta del paso --primero contra
    #: el disparador semanal, luego por día-- hasta que el barrido pasó a ser
    #: diario y por jugador: quién busca lo dice ahora `players.market_swept_at`,
    #: que es más fino y además resiste que un barrido se corte a la mitad.
    #: Esto se queda como lo que es: cuándo se miró el mercado de este club por
    #: última vez, que es un dato que la pantalla puede enseñar.
    market_run_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Qué dijo Hattrick la última vez que el paso del mercado no pudo correr,
    #: y cuándo. `None` las dos = la última vez salió bien.
    #:
    #: NO VIAJA AL CARTEL DE SINCRONIZACIÓN PARCIAL (2026-11-01, pedido del
    #: usuario): el fallo del mercado es cosa nuestra, no algo que el manager
    #: pueda arreglar en Hattrick, así que sale como alerta --`market.rechazado`
    #: en `insights`-- y no pegado a los errores que sí le piden algo. Se borra
    #: en cuanto un paso sale bien.
    market_error: Mapped[str | None] = mapped_column(String(300))
    market_error_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Fecha real de fundación, de teamdetails.xml. Es el límite inferior del
    # backfill de partidos: no se recorren años en los que el club no existía.
    founded_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    league_name: Mapped[str | None] = mapped_column(String(128))
    series_name: Mapped[str | None] = mapped_column(String(128))
    # LeagueID del PAÍS (de teamdetails.xml, distinto de series_ht_id)
    # 2026-08-04: clave para cruzar contra worlddetails.xml, que trae la
    # temporada/moneda/copas REALES de cada país en su propio
    # LeagueList/League, verificado en vivo que Colombia es LeagueID=19,
    # no el 50 que se usaba antes por error (esa era Grecia).
    ht_league_id: Mapped[int | None] = mapped_column(BigInteger)
    # LeagueLevelUnitID: leaguedetails.xml se pide por serie, no por equipo.
    # Sin esto no hay forma de sincronizar la clasificación de la liga.
    series_ht_id: Mapped[int | None] = mapped_column(BigInteger)
    # CHPP devuelve todos los importes en la moneda base del juego; cada país
    # tiene su tasa. Colombia = 10 (verificado contra Hattrick Control).
    currency_rate: Mapped[float] = mapped_column(Float, default=1.0)
    currency_name: Mapped[str] = mapped_column(String(16), default="")
    # Academia juvenil ACTUAL, 2026-08-15. Se puede cerrar y reabrir, y cada
    # apertura es una academia distinta con su propio id y fecha. Sin esto, el
    # ROI de la cantera mezclaba canteranos de academias anteriores con la
    # inversión de la actual. `None` hasta que se sincronice youthteamdetails.
    ht_youth_team_id: Mapped[int | None] = mapped_column(BigInteger)
    youth_team_name: Mapped[str | None] = mapped_column(String(128))
    youth_academy_created_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # El PROXIMO partido de entrenamiento de la cantera (2026-09-19). La
    # academia no entrena con la actualizacion semanal del primer equipo, sino
    # despues de cada partido suyo, y Hattrick publica esa cita. Retrocediendo
    # de siete en siete se sabe cuando fue el ultimo, sin estimar nada.
    youth_next_training_match_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # El ULTIMO partido de la cantera que de verdad se jugo (2026-11-09). La
    # fecha mas reciente de `<LastMatch>` en la plantilla juvenil: Hattrick
    # solo la pone cuando el partido ya paso, asi que dice hasta donde nos ha
    # llegado el entrenamiento. Es el ancla de «Ultimo entrenamiento»; ver la
    # migracion 0114.
    youth_last_match_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # LeagueLevel de esta serie (1 = división más alta del país) y MaxLevel
    # (divisiones totales), de leaguedetails.xml. Hacen falta para saber si
    # el 1º puede ascender (no si ya es primera) y si el 7º-8º puede
    # descender (no si ya es la última), HL-145. -1 = sin sincronizar.
    league_level: Mapped[int] = mapped_column(SmallInteger, default=-1)
    max_level: Mapped[int] = mapped_column(SmallInteger, default=-1)
    # Estado ACTUAL de Copa, de teamdetails.xml. `still_in_cup=None` significa
    # que nunca se sincronizó ese campo; False es una eliminación confirmada.
    # No se deriva del último partido: después de una eliminación, el último
    # encuentro sigue existiendo pero la Copa ya no está activa.
    still_in_cup: Mapped[bool | None] = mapped_column(Boolean)
    current_cup_id: Mapped[int | None] = mapped_column(BigInteger)
    current_cup_name: Mapped[str | None] = mapped_column(String(128))
    current_cup_league_level: Mapped[int | None] = mapped_column(SmallInteger)
    current_cup_level: Mapped[int | None] = mapped_column(SmallInteger)
    current_cup_level_index: Mapped[int | None] = mapped_column(SmallInteger)
    current_cup_match_round: Mapped[int | None] = mapped_column(SmallInteger)
    current_cup_match_rounds_left: Mapped[int | None] = mapped_column(SmallInteger)
    # HL-161 2026-08-04: <Stats> de transfersteam.xml, agregado de TODA la
    # historia del equipo (no de una página), se refresca en cada sync
    # normal (transfersteam siempre pide pageIndex=1). Fuente de los KPI de
    # "Resumen", nunca se recalculan sumando player rows, que solo cubren
    # lo que esta app ha podido reconstruir jugador por jugador.
    transfer_total_buys: Mapped[int] = mapped_column(BigInteger, default=0)
    transfer_total_sales: Mapped[int] = mapped_column(BigInteger, default=0)
    transfer_number_buys: Mapped[int] = mapped_column(Integer, default=0)
    transfer_number_sales: Mapped[int] = mapped_column(Integer, default=0)
    # HL-161 2026-08-04: marca de agua del backfill histórico de
    # transfersteam.xml paginado ("Actualizar transferencias"), el
    # ht_transfer_id más alto ya procesado. Como las páginas llegan de más
    # reciente a más vieja, un re-sync puede parar en cuanto encuentra un
    # TransferID <= esta marca en vez de volver a pedir las ~40 páginas.
    last_transfer_id_seen: Mapped[int | None] = mapped_column(BigInteger)
    # True solo cuando alguna vez se recorrio la historia ENTERA sin
    # errores. Sin esto, un primer intento que se corta a la mitad deja la
    # marca de agua apuntando a lo mas reciente y la app cree para siempre
    # que ya tiene todo, sin forma de recuperar lo anterior.
    #: Con que version de las reglas se leyo el libro. Cuando las reglas
    #: cambian --y han cambiado: antes se descartaban los movimientos sin
    #: identificador de jugador y solo se anotaba un lado de los que tenian
    #: los dos-- el libro guardado se queda corto sin que nadie lo note. Esto
    #: fuerza UNA relectura completa, y solo una: al terminar se sella con la
    #: version de hoy.
    transfers_import_version: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default="0"
    )
    #  La caza de comisiones de club anterior. Migración 0064: el dinero
    #  dice CUÁNDO merece la pena buscar, aunque no diga quién.
    commission_seen: Mapped[int] = mapped_column(BigInteger, default=0)
    commission_seen_closed: Mapped[int] = mapped_column(BigInteger, default=0)
    commission_hunting: Mapped[bool] = mapped_column(Boolean, default=False)
    commission_tried_json: Mapped[str] = mapped_column(Text, default="[]")
    # El barrido en curso, congelado al empezarlo: la cola tal como estaba, y
    # desde cuando. Es lo que deja pintar la barra como un mapa estable, ver
    # `app/domain/engines/mapa_del_barrido.py`.
    sweep_axis_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    sweep_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    transfers_history_complete: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0"
    )
    # El archivo de partidos se recorre entero una sola vez. Después esta
    # marca de agua permite pedir únicamente el tramo nuevo con un pequeño
    # solape y deduplicar por MatchID.
    matches_history_complete: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0"
    )
    matches_history_synced_until: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Con qué reglas se leyó el archivo (migración 0087). Por debajo de
    #: `VERSION_DEL_ARCHIVO` se relee entero una vez: la 1 pedía el rango de una
    #: sola vez y Hattrick sólo devolvía tres meses.
    matches_history_version: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default="0"
    )


class Player(Base):
    __tablename__ = "players"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    #: El identificador no es suyo: es el de la transferencia. Pasa cuando
    #: Hattrick entrega el movimiento sin identificador de jugador. Se marca
    #: para que la interfaz lo distinga y para que nadie intente pedirle su
    #: ficha a CHPP con un numero que no le corresponde.
    ht_player_id_is_transfer: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0"
    )
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), index=True)
    first_name: Mapped[str] = mapped_column(String(64))
    last_name: Mapped[str] = mapped_column(String(64))
    left_team_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Hechos de una vez, no snapshots: de transfersteam.xml (precio real de
    # compra, HL-15x) y playerdetails.xml (club madre), no hay "sync sync_id"
    # que les corresponda, así que viven en la identidad, no en player_snapshots.
    purchase_price: Mapped[int | None] = mapped_column(Integer)
    purchased_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # HL-161: cuando ni transfersteam.xml ni transfersplayer.xml traen una
    # compra real (p. ej. el jugador llegó con el equipo antes de que
    # existiera Hattrick Manager, o CHPP no guarda tan atrás), el usuario
    # puede escribirlo a mano. Se prioriza SIEMPRE el dato real
    # (`purchase_price`) sobre el manual, nunca al revés.
    purchase_price_manual: Mapped[int | None] = mapped_column(Integer)
    #: Cuándo se le buscaron comparables por última vez. UNA VEZ POR DÍA
    #: NATURAL Y POR JUGADOR (2026-10-26, decisión del usuario), independiente
    #: de cuántas veces se sincronice ese día.
    #:
    #: ES UN SELLO Y NO SE DEDUCE, y hace falta justamente por los días en
    #: blanco: una búsqueda que no encuentra nada no deja ninguna huella en
    #: `market_sales`, así que sin esto no habría forma de distinguir «hoy ya
    #: se miró y no había» de «hoy todavía no se ha mirado». Y esa distinción
    #: es la que permite NO dar el día por hecho cuando el centinela descubre
    #: que la cuota estaba agotada.
    #:
    #: Instante y no fecha, como `resolve_asked_at`: el día se saca comparando
    #: en UTC, que es el huso en el que viven todos los sellos de esta base.
    market_swept_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    purchased_at_manual: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: `ArrivalDate` de `players.xml`: cuándo llegó al club. A un canterano
    #: no lo compró nadie, así que no tiene `purchased_at`; ésta es su única
    #: fecha de llegada, la de su ascenso (2026-12-07, caso Ireneo Rodríguez:
    #: sin ella no salía «Precio de venta vs costo»).
    arrived_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # HL-161: precio real de venta, de transfersteam.xml (TransferType="S",
    # vendedor == nosotros), mismo fichero y mecanismo que purchase_price,
    # nunca se sobrescribe una vez vendido (un jugador solo se vende una
    # vez desde este club).
    sale_price: Mapped[int | None] = mapped_column(Integer)
    # Ultimo salario que Hattrick reporto de este jugador, en moneda base.
    # playerdetails.xml lo trae aunque el jugador ya juegue en otro club
    # (verificado en vivo), y es la unica forma de saber lo que costaba
    # alguien que entro y salio entre dos sincronizaciones: sin esto su
    # coste de salarios figuraba como 0 e inflaba su saldo.
    last_known_salary: Mapped[int | None] = mapped_column(Integer)
    # Ya se pregunto por el pais del club comprador, con exito o sin el.
    # Sin esta marca, un comprador cuyo pais Hattrick no resuelve se queda
    # pendiente para siempre y el relleno por lotes nunca termina.
    destination_attempted: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    # ── El pasado de un ex-jugador ──────────────────────────────────────
    #
    # Los partidos que jugo con nosotros viven en `games_played_for_us`, unas
    # lineas mas abajo: ya existian para calcular la comision de club anterior.
    # Cerrado para siempre: ya no puede darnos nada mas, asi que no se vuelve a
    # preguntar por el nunca. Un jugador normal se cierra en cuanto lo
    # revenden (la comision es solo de la SIGUIENTE venta) o lo despiden; un
    # canterano cobra en cada venta futura, asi que solo lo cierra el despido.
    resale_closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    resale_closed_reason: Mapped[str | None] = mapped_column(String(32))
    # Cuando se le pregunto por ultima vez vive en
    # `previous_club_bonus_checked_at`, que ya existia.
    sold_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # HL-161: edad EN EL MOMENTO DE LA VENTA, reconstruida hacia atrás desde
    # la edad actual (playerdetails.xml, válido para cualquier jugador
    # aunque ya no esté en el equipo) menos los días transcurridos desde
    # `sold_at`, solo para jugadores sin un `player_snapshots` de antes de
    # su venta. La edad es una función pura del tiempo (112 días/año en
    # Hattrick), a diferencia de las habilidades, que sí dependen de
    # entrenamiento, confirmado por el usuario 2026-08-04.
    age_years_at_sale: Mapped[int | None] = mapped_column(SmallInteger)
    age_days_at_sale: Mapped[int | None] = mapped_column(SmallInteger)
    # 2026-08-05: misma reconstrucción hacia atrás que age_*_at_sale, pero
    # anclada en `purchased_at`, pedida para la tabla "Detalle" (edad de
    # compra). Solo se rellena si no hay ya un `player_snapshots` de
    # alrededor de la compra (ver `snapshot_at_or_after` en player_balance.py).
    age_years_at_purchase: Mapped[int | None] = mapped_column(SmallInteger)
    age_days_at_purchase: Mapped[int | None] = mapped_column(SmallInteger)
    # HL-161: columnas de la tabla "Detalle" que faltaban frente al Excel
    # del usuario, reconstruidas UNA vez vía playerdetails.xml, automático
    # (no hay botón: pedido explícitamente 2026-08-04, "ya voy a tener los
    # datos después de una única vez que se haga backfill"). Carácter y
    # Especialidad casi no cambian con el tiempo, así que el valor de HOY
    # es una base razonable aunque el jugador ya no esté en el equipo, a
    # diferencia de la edad, no se reconstruyen "hacia atrás" porque no son
    # función del tiempo transcurrido.
    native_country: Mapped[str | None] = mapped_column(String(64))
    agreeability: Mapped[int | None] = mapped_column(SmallInteger)  # "Carácter"
    specialty: Mapped[int | None] = mapped_column(SmallInteger)
    # 2026-08-05: "backfill de un jugador máximo una vez", pedido
    # explícitamente, se marca tras UN intento de playerdetails.xml, haya
    # o no logrado rellenar todo. Un campo que no se pudo resolver esta vez
    # (p. ej. edad reconstruida hacia atrás con resultado negativo, o
    # ErrorCode 56/64, jugador cuyo ID ya no resuelve en Hattrick) nunca va
    # a poder resolverse en un intento futuro: es una resta contra "hoy"
    # cuyo margen no cambia con el tiempo transcurrido (ver
    # `_apply_player_enrichment`). Sin este flag, `_backfill_sold_player_details`
    # volvía a pedir playerdetails.xml para el mismo jugador en CADA sync,
    # para siempre.
    enrichment_attempted: Mapped[bool] = mapped_column(Boolean, default=False)
    # 2026-08-05: mismo principio, para transfersplayer.xml, si un jugador
    # no aparece con nosotros como comprador en TODA su historia de
    # transferencias, nunca va a aparecer (el historial no cambia hacia
    # atrás). Ver `_apply_transfers_player_purchase`.
    tsi_at_purchase_attempted: Mapped[bool] = mapped_column(Boolean, default=False)
    # HL-161: TSI en el momento exacto de cada transacción, viene del
    # propio registro de transfersteam.xml/transfersplayer.xml (`<TSI>`
    # dentro de `<Transfer>`), NO de playerdetails.xml (que solo da el TSI
    # de HOY, que ya cambió). Ninguna llamada CHPP nueva: ya se pedía este
    # fichero, solo faltaba leer este campo.
    tsi_at_purchase: Mapped[int | None] = mapped_column(Integer)
    tsi_at_sale: Mapped[int | None] = mapped_column(Integer)
    # HL-161: equipo comprador (de transfersteam.xml, TransferType="S")
    # hace falta guardarlo para poder resolver el país destino después.
    buyer_team_id: Mapped[int | None] = mapped_column(BigInteger)
    destination_country: Mapped[str | None] = mapped_column(String(64))
    # La LIGA del comprador (2026-11-27, pedido del usuario). El nombre de
    # arriba viene en el idioma del usuario y no casa con la lista de países;
    # el `LeagueID` sí, y de él sale el código del país para el mapa de
    # destinos. `..._attempted`: preguntado queda preguntado.
    destination_league_id: Mapped[int | None] = mapped_column(BigInteger)
    destination_country_id: Mapped[int | None] = mapped_column(Integer)
    destination_league_attempted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0"
    )
    # HL-161: cuántas veces se ha puesto en el mercado. CHPP no da un
    # historial de esto, solo pujas ACTUALES (currentbids.xml), así que
    # se cuenta hacia adelante desde que existe esta columna, detectando
    # apariciones nuevas en cada sync. Subestima jugadores listados antes
    # de este fix.
    listing_count: Mapped[int] = mapped_column(SmallInteger, default=0)
    # Estado transitorio para detectar una NUEVA aparición en el mercado
    # (False→True) frente a seguir listado desde el sync anterior, no es
    # el dato que le interesa al usuario, solo lo que hace falta guardar
    # para poder contar `listing_count` correctamente.
    currently_listed: Mapped[bool] = mapped_column(Boolean, default=False)
    mother_club_team_name: Mapped[str | None] = mapped_column(String(128))
    # 2026-08-04, pedido explícitamente: "canterano" real = MotherClub/TeamID
    # igual al ht_team_id de este club, reemplaza el `is_academy_graduate`
    # anterior (basado en `YouthPlayer`/`FormerYouthPlayer`, que solo cubre
    # jugadores vistos por el escaneo de cantera de esta app) en
    # PlayerBalanceQueryService. Funciona para cualquier jugador, incluidos
    # los del backfill histórico de transferencias.
    mother_club_team_id: Mapped[int | None] = mapped_column(BigInteger)
    # HL-15x: NativeLeagueName de playerdetails.xml o el cruce oficial entre
    # players.xml/CountryID y worlddetails.xml/CountryID. Nunca se infiere
    # desde el nombre del jugador o el club.
    native_league_name: Mapped[str | None] = mapped_column(String(128))
    # HL-15x #93: la app SUGIERE el momento de carrera (career_stage_engine),
    # el usuario CONFIRMA, nunca se sobreescribe solo. NULL = sin confirmar
    # todavía, se muestra la sugerencia.
    confirmed_career_stage: Mapped[str | None] = mapped_column(String(32))
    confirmed_career_stage_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Su grupo en cada clasificación propia vive en `PlayerGroupMember` desde
    # el 2026-11-18 (antes, `player_group_id`, un solo grupo en total).
    # HL-161, 2026-08-14, pedido explícitamente ("guardar los transferID de
    # todos los jugadores para que, si hacemos backfilling, no se confunda"):
    # los TransferID exactos de transfersplayer.xml que delimitan ESTE stint
    # (compra→venta) con nosotros, sin ambigüedad de fechas cuando se
    # recorre el historial completo del jugador para calcular la comisión de
    # club anterior. `None` en un jugador nunca vendido, o en uno cuyo precio
    # se escribió a mano sin la transacción real detrás.
    ht_purchase_transfer_id: Mapped[int | None] = mapped_column(BigInteger)
    ht_sale_transfer_id: Mapped[int | None] = mapped_column(BigInteger)
    # Partidos REALES (RatingStars > 0, es decir que sí pisó la cancha, no
    # solo banca) que este jugador disputó con nosotros durante este stint
    # calculado UNA vez vía matchesarchive.xml + matchlineup.xml (ventana
    # purchased_at→sold_at) y cacheado aquí, porque recalcularlo implica
    # tantas llamadas a CHPP como partidos oficiales tuvo la ventana.
    games_played_for_us: Mapped[int | None] = mapped_column(SmallInteger)
    games_played_for_us_computed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # "Backfill de un jugador máximo una vez [por vuelta al sync]", igual
    # que `enrichment_attempted`/`tsi_at_purchase_attempted`: cuándo se
    # revisó por última vez transfersplayer.xml buscando una reventa nueva
    # tras nuestra venta. A diferencia de esos dos flags, SÍ puede volver a
    # dar resultado en el futuro (una reventa puede pasar en cualquier
    # momento), así que esto es una marca de tiempo para espaciar los
    # reintentos automáticos, no un "ya se intentó, nunca más".
    previous_club_bonus_checked_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Cuándo cierra la subasta en la que vimos a este ex-jugador.
    #
    # 2026-11-03, pedido por el usuario. `currentbids.xml` es la lista de
    # pujas en las que andamos metidos, y entre ellas aparecen ex-jugadores
    # nuestros que intentamos recomprar. Un ex-jugador EN EL MERCADO es una
    # reventa anunciada con fecha y hora, y de la reventa sale nuestra
    # comisión de club anterior: lo que la caza busca a ciegas entre 501
    # nombres, aquí llega dicho. Se anota el plazo al verlo, y en cuanto pasa
    # --se venda o no se venda-- el jugador salta a la cabeza de la cola de
    # vigilancia. Se borra al mirarlo, porque una pista que no se consume se
    # queda eternamente primera.
    resale_deadline: Mapped[datetime | None] = mapped_column(UtcDateTime())


class Sync(Base):
    __tablename__ = "syncs"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    kind: Mapped[str] = mapped_column(String(256))
    status: Mapped[str] = mapped_column(String(16), default="running")
    started_at: Mapped[datetime] = mapped_column(UtcDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    error: Mapped[str | None] = mapped_column(String(2000))


class UiEvent(Base):
    """Qué usa la gente: una fila por página vista y por clic.

    2026-08-26, pedido por el usuario. Se guarda en CRUDO --instante exacto,
    sesión, duración-- porque de ahí salen cosas que un contador agregado ya no
    puede dar: cuánto dura una sesión, qué se pulsa dentro de cada pantalla, a
    qué horas se usa.

    El precio es espacio y que esto SÍ son datos personales de comportamiento,
    a diferencia de un contador por módulo y día. Por eso hay poda: ver
    `podar_eventos_viejos`.

    No se guarda nunca el contenido de un campo de texto ni nada que el usuario
    escriba: sólo la etiqueta del control que pulsó.
    """

    __tablename__ = "ui_events"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    #: Identificador de la visita, generado por el navegador. Se corta por
    #: silencio, no al cerrar: cerrar no siempre avisa.
    session_id: Mapped[str] = mapped_column(String(36), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # "page" | "click"
    module: Mapped[str] = mapped_column(String(64), index=True)
    #: En un clic, la etiqueta del control. En una página, la pestaña si la hay.
    label: Mapped[str | None] = mapped_column(String(120))
    at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    #: Milisegundos con la pestaña DE VERDAD visible. Sin esto, una pestaña
    #: olvidada toda la noche diría "ocho horas en Juveniles".
    visible_ms: Mapped[int] = mapped_column(Integer, default=0)


class AuthorNotice(Base):
    """Un aviso que el autor escribe para TODOS los que usan la herramienta.

    2026-11-03, pedido por el usuario: «un módulo para comunicarle cosas a los
    usuarios de la herramienta: que yo escriba un mensaje que quiera que les
    llegue en forma de alerta y ellos lo vean».

    ES EL REVERSO DE `BugReport`, y por eso vive en el mismo sitio: allí
    escribe cualquiera y lee el autor; aquí escribe el autor y lee cualquiera.

    POR QUÉ SALE POR ALERTAS Y NO POR UN CARTEL PROPIO. Las alertas ya tienen
    todo lo que hace falta: se ven en el Panel, se ordenan por urgencia, y cada
    uno puede archivar la suya en su buzón sin que eso se la quite a nadie más.
    Un cartel nuevo habría que enseñarlo en alguna parte, y la parte donde ya se
    mira es ésa. La clave que emite es `author.notice.{id}`, así que dos avisos
    distintos se archivan por separado.

    NO SE TRADUCE, y eso hay que decirlo donde se escribe: el texto va tal cual
    a todo el mundo, en el idioma en que se teclee. El diccionario traduce el
    texto del producto, que se escribe una vez y se revisa; esto es un mensaje
    suelto y nadie puede traducirlo antes de que exista.

    RETIRADO Y NO BORRADO. Mientras un aviso está vivo se puede archivar, y la
    fila archivada apunta a esta clave; si la fila desapareciera, el archivado
    quedaría huérfano. Retirar deja de emitirlo y conserva el rastro de lo que
    se dijo y cuándo.
    """

    __tablename__ = "author_notices"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    #: Quién lo escribió. Siempre un administrador, pero se guarda igual: si
    #: mañana hay dos, hay que poder saber de quién fue.
    author_user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    #: Las tres partes de una alerta, tal como las pide `Insight`. El título es
    #: lo que se lee de un golpe; el detalle, el cuerpo; y la acción, lo que se
    #: espera de quien lo lee, que puede ser nada.
    title: Mapped[str] = mapped_column(String(160))
    detail: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text, default="")
    #: `info`, `opportunity`, `warning` o `danger`: el mismo juego que el resto
    #: de las alertas, porque van en la misma lista y se ordenan juntas.
    severity: Mapped[str] = mapped_column(String(16), default="info")
    #: Hasta cuándo se emite. Nulo = hasta que se retire a mano. Existe porque
    #: la mayoría de los avisos caducan solos («el domingo no habrá datos») y
    #: nadie se acuerda de retirarlos.
    until: Mapped[datetime | None] = mapped_column(UtcDateTime())
    retired_at: Mapped[datetime | None] = mapped_column(UtcDateTime())


class BugReport(Base):
    """Un fallo contado por quien lo sufre, desde dentro de la aplicación.

    2026-10-25, cerrando un reporte que terminaba con «I didn't see any "report
    bug" or such button on the site itself». No lo había.

    SE GUARDA AQUÍ Y NO EN GITHUB a propósito. El repositorio es público y
    tiene las incidencias abiertas, así que un enlace habría costado cero; pero
    quien usa esto es un manager de Hattrick, no un programador, y pedirle una
    cuenta de GitHub para contar que el sincronizador se le corta es casi no
    darle el botón.

    NO se guarda nada que no haya escrito: ni correo, ni IP, ni nada de la
    sesión. Para contestar está Hattrick, que es donde ya se le conoce.
    """

    __tablename__ = "bug_reports"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    #: Desde qué pantalla se escribió, rellenado solo. Es el dato que más veces
    #: falta en un reporte y el único que no hay que pedir.
    module: Mapped[str] = mapped_column(String(64), default="")
    text: Mapped[str] = mapped_column(Text)
    #: Qué navegador. Media docena de fallos de esta aplicación han sido de uno
    #: concreto, así que preguntarlo después cuesta un viaje de ida y vuelta.
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    #: Sí o no, sin estados intermedios: es para no llevar la lista de
    #: pendientes en la cabeza, no para montar un gestor de incidencias.
    atendido: Mapped[bool] = mapped_column(Boolean, default=False)


class SyncChange(Base):
    """Qué cambió en un sync respecto al anterior, HL-140. Se calcula una
    sola vez, en el momento del sync (cuando el old/new ya están en memoria),
    no reconstruido después: para `matches`/`teamdetails`, que se sobrescriben
    in-place, es la única forma de conservar el "antes"."""

    __tablename__ = "sync_changes"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    category: Mapped[str] = mapped_column(String(32))
    summary: Mapped[str] = mapped_column(String(500))
    # El mismo cambio como dato (metric/label/before/after/kind), para que el
    # frontend no tenga que sacar los números de `summary` con una regex
    # ver 0045_sync_change_detail_json.py. `None` en las filas anteriores a
    # 2026-08-15, que se siguen leyendo con el parser de compatibilidad.
    detail_json: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime())


class PlayerMatchRating(Base):
    """Histórico real de rating por partido de UN jugador, HL-15x #21.

    `player_snapshots.last_match_*` solo guarda el partido MÁS RECIENTE (se
    pisa en cada sync de playerdetails). Esta tabla es append-only: una fila
    por partido realmente distinto visto, para poder graficar una serie en
    el tiempo en vez de un único punto. `ht_match_id` deduplica: si
    playerdetails vuelve a traer el mismo último partido en el siguiente
    sync (nada nuevo jugado todavía), no se inserta una fila repetida.
    """

    __tablename__ = "player_match_ratings"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger)
    position_code: Mapped[int] = mapped_column(SmallInteger)
    played_minutes: Mapped[int] = mapped_column(SmallInteger)
    rating: Mapped[float] = mapped_column(Float)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())

    __table_args__ = (Index("ix_pmr_player_match", "player_id", "ht_match_id", unique=True),)


class PlayerListingAttempt(Base):
    """Un intento de venta detectado, HL-161, 2026-08-08, pedido
    explícitamente ("enumerar los intentos de venta").

    CHPP no da un historial de listados (`currentbids.xml` es solo una foto
    del momento), así que igual que `Player.listing_count` (que solo
    cuenta), esta tabla solo empieza a llenarse desde que existe: una fila
    por aparición NUEVA en el mercado detectada en `_persist_currentbids`
    (no se repite mientras el jugador siga listado desde el sync anterior).
    Subestima intentos anteriores a esta fecha, igual que `listing_count`.
    """

    __tablename__ = "player_listing_attempts"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    # Puja más alta en el momento de la detección, en moneda base del juego
    # (se convierte a moneda local al leer, igual que salary/purchase_price)
    # `None` si CHPP no reportó ninguna puja todavía en ese instante.
    highest_bid: Mapped[int | None] = mapped_column(BigInteger)
    detected_at: Mapped[datetime] = mapped_column(UtcDateTime())

    # ── El intento como tal, de principio a fin (2026-08-22) ────────────
    #
    # Hasta ahora una fila era solo "apareció en el mercado tal día". Un
    # intento de venta es mas que eso: tiene un plazo, un final y un
    # resultado, y es lo que de verdad se quiere estudiar -a que precio se
    # vende, en que semana, cuantas veces hubo que intentarlo-.
    ht_player_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    #: La etapa a la que pertenece: un jugador puede intentar venderse en dos
    #: pasos distintos por el club.
    stint_id: Mapped[int | None] = mapped_column(ForeignKey("player_stints.id"))
    #: Cuando cierra la puja, segun Hattrick.
    deadline: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Cuando se detecto que ya no estaba en el mercado.
    ended_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: La ultima puja vista antes de que terminara.
    last_highest_bid: Mapped[int | None] = mapped_column(BigInteger)
    #: Termino en venta, o el jugador se quedo.
    sold: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    #: Cuantas veces lo miraron mientras estaba listado. Hattrick solo lo dice
    #: en el texto de las noticias, nunca por CHPP, asi que lo teclea el
    #: usuario. `None` = todavia no lo sabemos.
    times_seen: Mapped[int | None] = mapped_column(Integer)
    #: El usuario ya decidio sobre este intento: lo respondio o lo ignoro. Sin
    #: esto el aviso volveria a salir para siempre.
    times_seen_asked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    #: El precio que se pedia. Tampoco lo da CHPP: sale del mismo mensaje que
    #: las visitas ("El precio solicitado era de 723 000 US$"), en moneda local
    #: porque lo teclea el usuario tal como lo lee.
    asking_price: Mapped[int | None] = mapped_column(BigInteger)


class TeamTransfer(Base):
    """Cada compra y cada venta del club, tal como las cuenta Hattrick.

    Hasta 2026-08-22 el libro de transferencias se leia y se tiraba: de cada
    jugador quedaba solo su ultima compra y su ultima venta, encima de la fila
    del jugador. Por eso quien volvia al club pisaba su etapa anterior.

    Guardarlas permite reconstruir las etapas hacia atras, con toda la historia
    y sin volver a pedirsela a Hattrick. `ht_transfer_id` es unico: una
    transferencia no se cuenta dos veces aunque el recorrido se repita.
    """

    __tablename__ = "team_transfers"
    # Un mismo movimiento puede ser compra Y venta a la vez: cuando el club
    # aparece en los dos lados, Hattrick lo cuenta en sus dos totales. Por eso
    # lo unico no es la transferencia sola, sino la transferencia por lado
    # que sigue impidiendo contarla dos veces por el mismo concepto.
    __table_args__ = (UniqueConstraint("ht_transfer_id", "is_buy", name="uq_transfer_por_lado"),)
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    ht_transfer_id: Mapped[int] = mapped_column(BigInteger, index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    player_name: Mapped[str] = mapped_column(String(128), default="")
    deadline: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    price: Mapped[int] = mapped_column(BigInteger, default=0)
    #: True si la compramos nosotros; False si la vendimos.
    is_buy: Mapped[bool] = mapped_column(Boolean, default=False)
    #: El otro club: quien nos lo vendio, o quien nos lo compro.
    counterpart_team_id: Mapped[int | None] = mapped_column(BigInteger)
    tsi: Mapped[int | None] = mapped_column(Integer)


class PlayerStint(Base):
    """Cada paso de un jugador por el club, con su propio saldo.

    2026-08-22, pedido explicitamente: "cada etapa, un registro". Hasta ahora
    la compra y la venta vivian en la fila del jugador, asi que quien volvia al
    club pisaba su etapa anterior. En la base del usuario ya habia un caso real
    -Humberto Granada, que salia como "comprado el 01/08/2026, vendido el
    17/07/2022"-: una fila imposible, vendido cuatro años antes de comprarlo.

    Las etapas se derivan del libro de compras y ventas, que trae cada
    movimiento con su fecha y su precio: una compra nuestra abre etapa y la
    venta siguiente la cierra. Nada se inventa, y por eso se puede reconstruir
    hacia atras toda la historia.

    Un canterano no tiene compra: su etapa se abre igual, marcada como llegada
    de cantera, porque tambien tuvo un coste (el ascenso) y tambien vendio.
    """

    __tablename__ = "player_stints"
    __table_args__ = (UniqueConstraint("player_id", "arrived_at", name="uq_stint_player_arrival"),)

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)

    arrived_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    arrival_price: Mapped[int | None] = mapped_column(Integer)
    arrival_transfer_id: Mapped[int | None] = mapped_column(BigInteger)
    #: Llego de la cantera, no de una compra.
    from_academy: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    #: Ni comprado ni de cantera: no se sabe de donde salio. Pasa con los
    #: movimientos que Hattrick entrega sin identificador de jugador, sin ese
    #: dato no hay compra que enlazar, y darlos por canteranos meteria como
    #: gratis a gente que costo dinero.
    unknown_origin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

    left_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    sale_price: Mapped[int | None] = mapped_column(Integer)
    sale_transfer_id: Mapped[int | None] = mapped_column(BigInteger)
    buyer_team_id: Mapped[int | None] = mapped_column(BigInteger)

    #: Partidos jugados de verdad en ESTA etapa. Se cuenta una vez por etapa,
    #: no una vez por jugador: por eso una segunda vuelta se cuenta aparte.
    games_played_for_us: Mapped[int | None] = mapped_column(SmallInteger)
    games_computed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())

    #: Fuera de todos los calculos de Transferencias, por decision del usuario.
    excluded: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

    #: Lo que el usuario atribuye a mano cuando Hattrick ya no lo da. Siempre
    #: cede ante el dato real si algun dia aparece.
    training_type_manual: Mapped[int | None] = mapped_column(SmallInteger)
    top_skill_manual: Mapped[str | None] = mapped_column(String(32))
    age_years_manual: Mapped[int | None] = mapped_column(SmallInteger)
    age_days_manual: Mapped[int | None] = mapped_column(SmallInteger)

    #: Habilidad que más creció en TODO el historial observado hasta esta
    #: venta. Sin máximo único, se resuelve por niveles acumulados y cantidad
    #: de jugadores de su temporada, entrenamiento actual y prioridad fija.
    #: Es un cache derivado y recalculable.
    derived_training_skill: Mapped[str | None] = mapped_column(String(32))
    derived_training_levels: Mapped[int | None] = mapped_column(SmallInteger)
    derived_training_method: Mapped[str | None] = mapped_column(String(32))
    derived_training_computed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())


class PreviousClubBonus(Base):
    """Comisión de "club anterior" EXACTA, HL-161, 2026-08-14, pedido
    explícitamente ("encontré la forma de asignar exactamente el dinero").

    Reemplaza por completo el reparto heurístico que vivía en
    `resale_bonus.py`: cuando alguien revende a un ex-jugador nuestro,
    Hattrick nos paga un % de esa reventa según cuántos partidos REALES
    (`RatingStars > 0`, no banca) jugó con nosotros durante su stint, la
    tabla oficial vive en `previous_club_bonus.py`. Cada fila es una
    reventa real, identificada sin ambigüedad por `resale_transfer_id`
    (único: una reventa nunca se cuenta dos veces aunque el backfill se
    repita). `amount` viene en la moneda base del juego, igual que
    purchase_price/sale_price, se convierte a la moneda local al leer."""

    __tablename__ = "previous_club_bonuses"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    resale_transfer_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    resale_price: Mapped[int] = mapped_column(BigInteger)
    resale_deadline: Mapped[datetime] = mapped_column(UtcDateTime())
    buyer_team_id: Mapped[int] = mapped_column(BigInteger)
    seller_team_id: Mapped[int] = mapped_column(BigInteger)
    games_played_with_us: Mapped[int] = mapped_column(SmallInteger)
    pct_applied: Mapped[float] = mapped_column(Float)
    amount: Mapped[int] = mapped_column(BigInteger)
    computed_at: Mapped[datetime] = mapped_column(UtcDateTime())


class EconomySnapshot(Base):
    """Append-only. 1 fila por cambio real (diffing por content_hash)."""

    __tablename__ = "economy_snapshots"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    cash: Mapped[int] = mapped_column(BigInteger)
    expected_cash: Mapped[int] = mapped_column(BigInteger)
    sponsors_popularity: Mapped[int] = mapped_column(SmallInteger)
    # None = economy.xml devolvió el placeholder -1 y todavía no había una
    # observación válida anterior que conservar. Mismo criterio que el
    # Espíritu y la Confianza: un nivel ausente no es un nivel bajo.
    supporters_popularity: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    fan_club_size: Mapped[int] = mapped_column(Integer)
    income_spectators: Mapped[int] = mapped_column(Integer)
    income_sponsors: Mapped[int] = mapped_column(Integer)
    # CHPP 1.5 separa estas partidas; son NULL cuando la versión antigua sólo
    # entrega el agregado IncomeTemporary. Nunca se reconstruyen ni agrupan.
    income_sponsor_bonuses: Mapped[int | None] = mapped_column(BigInteger)
    income_financial: Mapped[int] = mapped_column(Integer)
    income_sold_players: Mapped[int | None] = mapped_column(BigInteger)
    income_sold_players_commission: Mapped[int | None] = mapped_column(BigInteger)
    income_temporary: Mapped[int | None] = mapped_column(BigInteger)
    income_sum: Mapped[int] = mapped_column(BigInteger)
    costs_arena: Mapped[int] = mapped_column(Integer)
    costs_players: Mapped[int] = mapped_column(Integer)
    costs_financial: Mapped[int] = mapped_column(Integer)
    costs_bought_players: Mapped[int | None] = mapped_column(BigInteger)
    costs_arena_building: Mapped[int | None] = mapped_column(BigInteger)
    costs_staff: Mapped[int] = mapped_column(Integer)
    costs_temporary: Mapped[int | None] = mapped_column(BigInteger)
    costs_youth: Mapped[int] = mapped_column(Integer)
    costs_sum: Mapped[int] = mapped_column(BigInteger)
    expected_weeks_total: Mapped[int] = mapped_column(BigInteger)
    last_income_sum: Mapped[int] = mapped_column(BigInteger)
    last_costs_sum: Mapped[int] = mapped_column(BigInteger)
    last_weeks_total: Mapped[int] = mapped_column(BigInteger)
    # Desglose por categoría de la semana YA CERRADA, CHPP solo entrega el
    # agregado (Last*Sum) en versiones antiguas; estos vienen NULL en
    # snapshots sincronizados antes de que el fichero los incluyera. Sin
    # LastIncomeSponsorBonuses: ninguna versión vista lo expone para la
    # semana cerrada, sólo para la semana en curso.
    last_income_spectators: Mapped[int | None] = mapped_column(BigInteger)
    last_income_sponsors: Mapped[int | None] = mapped_column(BigInteger)
    last_income_financial: Mapped[int | None] = mapped_column(BigInteger)
    last_income_sold_players: Mapped[int | None] = mapped_column(BigInteger)
    last_income_sold_players_commission: Mapped[int | None] = mapped_column(BigInteger)
    last_income_temporary: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_arena: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_players: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_financial: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_staff: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_youth: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_bought_players: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_arena_building: Mapped[int | None] = mapped_column(BigInteger)
    last_costs_temporary: Mapped[int | None] = mapped_column(BigInteger)
    content_hash: Mapped[bytes] = mapped_column(LargeBinary(32))

    __table_args__ = (Index("ix_es_team_time", "team_id", "captured_at"),)


class TrainingSnapshot(Base):
    """Configuración de entrenamiento observada. Append-only con diffing."""

    __tablename__ = "training_snapshots"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    training_type: Mapped[int] = mapped_column(SmallInteger)
    training_level: Mapped[int] = mapped_column(SmallInteger)
    new_training_level: Mapped[int] = mapped_column(SmallInteger)
    stamina_part: Mapped[int] = mapped_column(SmallInteger)
    last_training_type: Mapped[int] = mapped_column(SmallInteger)
    last_training_level: Mapped[int] = mapped_column(SmallInteger)
    last_stamina_part: Mapped[int] = mapped_column(SmallInteger)
    trainer_ht_id: Mapped[int] = mapped_column(BigInteger)
    trainer_name: Mapped[str] = mapped_column(String(128))
    # None = training.xml devolvió el placeholder -1 y todavía no existía una
    # observación válida anterior que conservar. No se almacena -1 como si
    # fuera un nivel real.
    morale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    self_confidence: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    formation_xp_json: Mapped[str | None] = mapped_column(String(1000))
    content_hash: Mapped[bytes] = mapped_column(LargeBinary(32))

    __table_args__ = (Index("ix_ts_team_time", "team_id", "captured_at"),)


class PlayerSnapshot(Base):
    __tablename__ = "player_snapshots"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    age_years: Mapped[int] = mapped_column(SmallInteger)
    age_days: Mapped[int] = mapped_column(SmallInteger)
    tsi: Mapped[int] = mapped_column(Integer)
    form: Mapped[int] = mapped_column(SmallInteger)
    stamina: Mapped[int] = mapped_column(SmallInteger)
    experience: Mapped[int] = mapped_column(SmallInteger)
    salary: Mapped[int] = mapped_column(Integer)
    keeper: Mapped[int | None] = mapped_column(SmallInteger)
    defending: Mapped[int | None] = mapped_column(SmallInteger)
    playmaking: Mapped[int | None] = mapped_column(SmallInteger)
    winger: Mapped[int | None] = mapped_column(SmallInteger)
    passing: Mapped[int | None] = mapped_column(SmallInteger)
    scoring: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces: Mapped[int | None] = mapped_column(SmallInteger)
    injury_level: Mapped[int] = mapped_column(SmallInteger, default=-1)
    #: `Cards` de players.xml: amarillas acumuladas, 3 = sancionado. `None` en
    #: las filas de antes del 2026-12-22, cuando no se guardaba.
    cards: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    is_transfer_listed: Mapped[bool] = mapped_column(Boolean, default=False)
    # De players.xml (2.6, ya sincronizado): parseados desde siempre en algún
    # caso (specialty) o nunca, y descartados antes de llegar aquí. Cero
    # llamadas CHPP nuevas, HL-15x.
    specialty: Mapped[int] = mapped_column(Integer, default=0)
    loyalty: Mapped[int] = mapped_column(Integer, default=0)
    leadership: Mapped[int] = mapped_column(Integer, default=0)
    agreeability: Mapped[int] = mapped_column(Integer, default=0)
    aggressiveness: Mapped[int] = mapped_column(Integer, default=0)
    honesty: Mapped[int] = mapped_column(Integer, default=0)
    mother_club_bonus: Mapped[bool] = mapped_column(Boolean, default=False)
    country_id: Mapped[int] = mapped_column(Integer, default=0)
    league_goals: Mapped[int] = mapped_column(Integer, default=0)
    cup_goals: Mapped[int] = mapped_column(Integer, default=0)
    friendlies_goals: Mapped[int] = mapped_column(Integer, default=0)
    career_goals: Mapped[int] = mapped_column(Integer, default=0)
    career_hattricks: Mapped[int] = mapped_column(Integer, default=0)
    career_assists: Mapped[int] = mapped_column(Integer, default=0)
    # Partidos con el club actual según Hattrick (`MatchesCurrentTeam` de
    # players.xml, 2026-11-23). None en las fotos de antes.
    matches_current_team: Mapped[int | None] = mapped_column(Integer)
    player_trainer_skill_level: Mapped[int] = mapped_column(Integer, default=0)
    player_trainer_type: Mapped[int] = mapped_column(Integer, default=0)
    # De playerdetails.xml (nunca llamado en el sync normal, HL-15x fase B,
    # sync aparte por jugador): última posición/rating jugado. Se actualizan
    # sobre el snapshot más reciente, no crean uno nuevo: no son un cambio de
    # habilidades.
    last_match_ht_id: Mapped[int | None] = mapped_column(BigInteger)
    last_match_position_code: Mapped[int | None] = mapped_column(SmallInteger)
    last_match_played_minutes: Mapped[int | None] = mapped_column(SmallInteger)
    last_match_rating: Mapped[float | None] = mapped_column(Float)
    # 2026-08-09, pedido explícitamente: caso real (Volodymyr Manakin) probó
    # que `LastMatch` de playerdetails.xml puede ser de hace más de un año
    # "el último partido con datos de este jugador", no "la semana
    # pasada". Sin esta fecha, "Último partido" no puede distinguir un dato
    # genuinamente reciente de uno viejo (ver `SquadQueryService`, que solo
    # muestra posición/rating si esta fecha cae dentro de los últimos 7
    # días respecto a HOY, calculado en cada consulta).
    last_match_played_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # 2026-08-09, pedido explícitamente: "Última semana" solo mostraba la
    # posición base (portero/defensa/lateral/medio/extremo/delantero) sin
    # decir si la orden individual fue Ofensivo/Defensivo/Hacia el
    # medio/Hacia la banda, ese dato NO está en `LastMatch` de
    # playerdetails.xml, solo en el `Behaviour` de matchlineup.xml para el
    # partido concreto (`last_match_ht_id`). NULL = no se pudo resolver
    # (partido de selección/torneo fuera de alcance, o matchlineup.xml
    # todavía no lo tiene), nunca se confunde con Behaviour=0 ("Normal").
    last_match_behaviour_code: Mapped[int | None] = mapped_column(SmallInteger)
    # 2026-08-05: Caps/CapsU20 de playerdetails.xml, totales de carrera con
    # la selección nacional (mayor y sub-20). NULL = todavía no se ha pedido
    # playerdetails.xml para este jugador, distinto de 0 caps reales.
    career_caps: Mapped[int | None] = mapped_column(SmallInteger)
    career_caps_u20: Mapped[int | None] = mapped_column(SmallInteger)
    content_hash: Mapped[bytes] = mapped_column(LargeBinary(32))

    __table_args__ = (Index("ix_ps_player_time", "player_id", "captured_at"),)


# ── Entities from DATABASE.md that were missing ─────────────────────────────


class Standing(Base):
    """Historical league tables. DATABASE.md: `standings`."""

    __tablename__ = "standings"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    series_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    season: Mapped[int] = mapped_column(SmallInteger)
    match_round: Mapped[int] = mapped_column(SmallInteger)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    team_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    team_name: Mapped[str] = mapped_column(String(128))
    position: Mapped[int] = mapped_column(SmallInteger)
    played: Mapped[int] = mapped_column(SmallInteger)
    won: Mapped[int] = mapped_column(SmallInteger)
    draws: Mapped[int] = mapped_column(SmallInteger)
    lost: Mapped[int] = mapped_column(SmallInteger)
    goals_for: Mapped[int] = mapped_column(SmallInteger)
    goals_against: Mapped[int] = mapped_column(SmallInteger)
    points: Mapped[int] = mapped_column(SmallInteger)

    __table_args__ = (Index("ix_standings_series_round", "series_ht_id", "season", "match_round"),)


class StadiumHistory(Base):
    """Attendance and gate income per match. DATABASE.md: `stadium_history`."""

    __tablename__ = "stadium_history"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    played_at: Mapped[datetime] = mapped_column(UtcDateTime())
    match_type: Mapped[int] = mapped_column(SmallInteger)
    weather: Mapped[int] = mapped_column(SmallInteger, default=-1)
    capacity_total: Mapped[int] = mapped_column(Integer)
    # Capacidad POR SECTOR. Sin esto un lleno es indetectable: si la capacidad
    # se deriva de lo vendido, la ocupación sale siempre igual y la demanda
    # censurada nunca se puede distinguir de la demanda satisfecha.
    capacity_terraces: Mapped[int | None] = mapped_column(Integer)
    capacity_basic: Mapped[int | None] = mapped_column(Integer)
    capacity_roof: Mapped[int | None] = mapped_column(Integer)
    capacity_vip: Mapped[int | None] = mapped_column(Integer)
    # DE QUIEN ES EL ESTADIO (2026-09-28, lo dijo el usuario: «los partidos de
    # visitante de Copa tambien me dan taquilla»).
    #
    # Hasta hoy aqui solo entraban partidos propios EN CASA, y varias consultas
    # lo daban por hecho sin decirlo. En Copa la taquilla se reparte 67/33
    # entre local y visitante, asi que el 33 % de un partido fuera TAMBIEN es
    # dinero del club, y para calcularlo hace falta el publico de ESE estadio.
    #
    # `False` = se jugo en el estadio del rival. Esas filas NO son historial de
    # tu estadio y la pantalla de Estadio las descarta a proposito: contarlas
    # falsearia la ocupacion, que se mide contra TU aforo.
    own_venue: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    #: El total de publico, que es lo unico de aqui que se enseña.
    sold_total: Mapped[int] = mapped_column(Integer, default=0)
    #: Taquilla que reporta Hattrick. Existe desde el principio y NUNCA se
    #: rellena: el fichero del partido no la trae. Se conserva por si algun dia
    #: llega, pero lo que se enseña sale de `taquilla_del_partido`.
    revenue: Mapped[int] = mapped_column(Integer, default=0)

    # EL DESGLOSE POR SECTOR: SE GUARDA, SE CALCULA CON EL, NO SE ENSEÑA NUNCA
    # (2026-09-28, decision del usuario, con esas palabras).
    #
    # De aqui sale la taquilla EXACTA de un partido --entradas de cada sector
    # por su precio, los cuatro verificados-- que es el unico modo de tenerla:
    # Hattrick no publica la taquilla por partido, y atribuirla por semanas
    # cerradas no funciona porque los partidos de Copa comparten semana con los
    # de liga.
    #
    # La migracion 0076 las habia borrado el 2026-09-01, por si enseñar el
    # desglose imitaba una funcion de HT Supporter. La linea queda en ENSEÑARLO:
    # estos cuatro numeros no salen por ninguna respuesta de la API, solo
    # alimentan el total. Lo fija `test_el_desglose_por_sector_no_sale_nunca`,
    # que recorre las respuestas y falla si alguno se asoma.
    #
    # `None` = ese partido se sincronizo antes de esto y le falta el desglose.
    sold_terraces: Mapped[int | None] = mapped_column(Integer)
    sold_basic: Mapped[int | None] = mapped_column(Integer)
    sold_roof: Mapped[int | None] = mapped_column(Integer)
    sold_vip: Mapped[int | None] = mapped_column(Integer)


class Match(Base):
    """Immutable match record. DATABASE.md: `matches`."""

    __tablename__ = "matches"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    played_at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    match_type: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(16))
    home_team_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    away_team_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    home_team_name: Mapped[str] = mapped_column(String(128))
    away_team_name: Mapped[str] = mapped_column(String(128))
    home_goals: Mapped[int] = mapped_column(SmallInteger, default=-1)
    away_goals: Mapped[int] = mapped_column(SmallInteger, default=-1)
    # De leaguefixtures.xml (HL-090 fix): la ÚNICA fuente que trae el
    # calendario completo de la serie, no solo los partidos del equipo
    # propio, sin esto, el simulador de temporada no puede saber qué pasa
    # en un cruce entre dos rivales. NULL en partidos sincronizados antes de
    # este fix o que no son de liga (copa, amistoso).
    series_ht_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    # La temporada a la que `leaguefixtures.xml` dice que pertenece el
    # calendario que lo trajo (2026-11-02). Una serie guarda los partidos de
    # TODAS sus temporadas bajo el mismo `series_ht_id`, así que sin esto los
    # del año pasado se contaban como de éste: al ascender, la pantalla
    # enseñaba catorce jornadas ajenas como «calendario completo». NULL en lo
    # sincronizado antes de esto y en lo que no venga de ese fichero.
    series_season: Mapped[int | None] = mapped_column(SmallInteger)
    match_round: Mapped[int | None] = mapped_column(SmallInteger)
    # Identifican qué copa concreta es (hay varias en paralelo). -1 = CHPP no
    # los trajo para este partido. No es el número de ronda: eso se ESTIMA
    # contando partidos con el mismo par, ver cup.py.
    cup_level: Mapped[int] = mapped_column(SmallInteger, default=-1)
    cup_level_index: Mapped[int] = mapped_column(SmallInteger, default=-1)
    # La serie de cada equipo AL JUGAR el partido («V.203»), de su
    # teamdetails público (2026-12-10, migración 0124). Sólo se rellena en
    # los de Copa de la temporada en curso: un partido viejo con la serie de
    # hoy diría una división que el rival no tenía entonces. NULL = no se
    # sabe.
    home_series_name: Mapped[str | None] = mapped_column(String(32))
    away_series_name: Mapped[str | None] = mapped_column(String(32))
    # `matches.xml` identifica el sistema al que pertenece el partido. Es
    # imprescindible para pedir sus órdenes: los torneos usan
    # `htointegrated`, mientras los partidos normales usan `hattrick`.
    source_system: Mapped[str | None] = mapped_column(String(32))
    # Solo se suministra para próximos partidos propios. None = CHPP no lo
    # dijo; False = todavía no se enviaron órdenes; True = órdenes enviadas.
    orders_given: Mapped[bool | None] = mapped_column(Boolean)
    # True para filas antiguas creadas por el backfill masivo. El resumen del
    # partido sí se muestra, pero el sync normal no dispara una petición
    # matchdetails por cada una. El usuario aún puede pedir esos detalles de
    # forma explícita desde la sincronización.
    history_summary_only: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    # Estado actual de las órdenes enviadas. Se sobrescribe mientras el
    # partido siga próximo porque el manager puede cambiarlas hasta el cierre;
    # después del partido queda como evidencia de la alineación elegida.
    submitted_lineup_json: Mapped[str | None] = mapped_column(String(4000))
    submitted_tactic_type: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_attitude: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_coach_modifier: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_orders_captured_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Predicción oficial de Hattrick para esas órdenes
    # (`matchorders.xml?actionType=predictratings`). Son ratings de inicio de
    # partido, no el promedio observado que después entrega matchdetails.
    submitted_tactic_skill: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_midfield: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_right_def: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_central_def: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_left_def: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_right_att: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_central_att: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_rating_left_att: Mapped[int | None] = mapped_column(SmallInteger)
    submitted_ratings_captured_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # EL ONCE QUE DE VERDAD SALIO, leido de `matchlineup.xml` v2.1 despues del
    # partido (2026-09-27, caso del usuario: el partido 770393948 del FC
    # Villainy salia con ocho jugadores y un «3-5-0» inventado).
    #
    # No es lo mismo que `submitted_lineup_json`, que son las ORDENES y solo se
    # pueden capturar mientras el partido sigue proximo: si nadie sincronizo en
    # esa ventana, ese partido se queda sin ellas para siempre. Un partido ya
    # jugado, en cambio, es un hecho publico y permanente que se puede pedir
    # cuando sea. Se pide UNA vez por partido y no se vuelve a tocar.
    #
    # Guarda el once INICIAL (`StartingLineup` cruzado con los RoleID de
    # `Lineup`), no el final: quien entro de cambio no es titular, y contarlo
    # daba formaciones de catorce jugadores.
    played_lineup_json: Mapped[str | None] = mapped_column(String(4000))
    played_lineup_captured_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # LO QUE PASO DESPUES DEL PITIDO INICIAL (2026-10-09): los cambios con su
    # minuto y quien cobraba los tiros libres. Viene del mismo `matchlineup.xml`
    # que el once, en la misma peticion, y hasta hoy se tiraba.
    #
    # Sin esto, los minutos de un jugador se leian de `playerdetails.xml`, que
    # publica UN puesto --en el que acabo-- y el TOTAL de minutos. Un usuario lo
    # reporto el 2026-10-08: su jugador 513909842 hizo 87 minutos de lateral y 3
    # de extremo, llegaba como «extremo, 90 minutos», y con entrenamiento de
    # Lateral cobraba el 100 % de la semana en vez del 51,7 % que le tocaba.
    #
    # `{"cambios": [{"minuto", "sale", "entra", "nuevo_puesto", "order_type"}],
    #   "cobrador": ht_player_id}`. El cobrador va aqui y no entre los titulares
    # porque no es un puesto sino un papel, y en Balon parado vale un 125 %.
    played_events_json: Mapped[str | None] = mapped_column(String(4000))


class MatchRating(Base):
    """Sector ratings for one team in one match."""

    __tablename__ = "match_ratings"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, index=True)
    # HL-2xx: en partidos NO oficiales (Escaleras/Duelos, MatchType 50/62)
    # matchdetails.xml reporta un TeamID efímero para AMBOS lados, incluso el
    # propio, no solo el del rival, que no coincide con ningún ht_team_id real
    # (verificado con datos reales de la cuenta: ni el equipo propio ni el
    # rival aparecen en `team_ht_id` para esos partidos). `team_ht_id` sigue
    # siendo el ht_team_id real para partidos oficiales, pero para localizar
    # la fila de un lado concreto hay que usar `is_home` (posición en el XML,
    # que sí es fiable siempre) en vez de `team_ht_id`.
    team_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    is_home: Mapped[bool] = mapped_column(Boolean)
    midfield: Mapped[int] = mapped_column(SmallInteger)
    right_def: Mapped[int] = mapped_column(SmallInteger)
    central_def: Mapped[int] = mapped_column(SmallInteger)
    left_def: Mapped[int] = mapped_column(SmallInteger)
    right_att: Mapped[int] = mapped_column(SmallInteger)
    central_att: Mapped[int] = mapped_column(SmallInteger)
    left_att: Mapped[int] = mapped_column(SmallInteger)
    #: Balón parado indirecto, defensa y ataque. `None` en las filas
    #: anteriores al 2026-09-05: estaban en el XML desde siempre pero el
    #: parser leía las siete zonas y se saltaba estas dos, así que lo ya
    #: guardado no las tiene y sólo se rellenan al volver a pedir el partido.
    set_pieces_def: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces_att: Mapped[int | None] = mapped_column(SmallInteger)
    tactic_type: Mapped[int] = mapped_column(SmallInteger, default=0)
    tactic_skill: Mapped[int] = mapped_column(SmallInteger, default=0)
    possession_first_half: Mapped[int] = mapped_column(SmallInteger, default=50)
    possession_second_half: Mapped[int] = mapped_column(SmallInteger, default=50)
    # HL-2xx: TeamAttitude ya se parseaba (parse_matchdetails) pero se
    # descartaba al persistir, se necesita para el historial de táctica del
    # módulo de rivales. NULL = fila de antes de esta columna, O lado para
    # el que CHPP no incluyó <TeamAttitude>, que es SIEMPRE el caso de un
    # rival (verificado en vivo: el propio equipo la trae siempre, un
    # rival nunca). -1 sí es un valor real cuando SÍ se leyó: "Jugar
    # relajados".
    attitude: Mapped[int | None] = mapped_column(SmallInteger)
    # HL-2xx, 2026-08-12: la suposición original de un `<Event>`/EventTypeID
    # por evento era incorrecta, matchdetails.xml real (v3.1) nunca lo
    # trae. Lo que sí trae por lado es el conteo de ocasiones por zona
    # (NrOfChances{Left,Center,Right,SpecialEvents,Other}), verificado en
    # vivo. `match_events` (la tabla vieja, siempre vacía) se eliminó.
    chances_left: Mapped[int] = mapped_column(SmallInteger, default=0)
    chances_center: Mapped[int] = mapped_column(SmallInteger, default=0)
    chances_right: Mapped[int] = mapped_column(SmallInteger, default=0)
    chances_special: Mapped[int] = mapped_column(SmallInteger, default=0)
    chances_other: Mapped[int] = mapped_column(SmallInteger, default=0)


class YouthScout(Base):
    """Un ojeador de la academia, con lo que cuesta y desde cuando.

    2026-08-26, pedido por el usuario: cada ojeador cuesta 5.000 por semana y
    se le abona lo que dieron los canteranos que EL descubrio. Para eso hace
    falta saber desde cuando esta.

    Sale de `youthteamdetails.xml` con `showScouts=true` --sin ese parametro el
    fichero no trae ojeadores en NINGUNA version; comprobado de la 1.0 a la
    1.3--.

    `gone_at` existe porque un ojeador despedido simplemente DESAPARECE de la
    lista y Hattrick no dice cuando. Se anota la ultima vez que se le vio y su
    coste se cierra ahi; el error queda acotado a lo que se tarde entre dos
    sincronizaciones.
    """

    __tablename__ = "youth_scouts"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    ht_scout_id: Mapped[int] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(String(128))
    hired_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Ultima vez que aparecio en la lista. `None` = sigue contratado.
    gone_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    last_seen_at: Mapped[datetime] = mapped_column(UtcDateTime())
    region_name: Mapped[str | None] = mapped_column(String(128))


class FormerYouthPlayer(Base):
    """Graduated or sold academy players. DATABASE.md: `former_youth_players`.

    Only current public data is stored, never a history of another club's
    player: CHPP rules allow displaying current statistics but not tracking.
    """

    __tablename__ = "former_youth_players"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    #: Cuando llego a su club ACTUAL, que casi nunca es el nuestro.
    #: Se llamaba `promoted_at` y se creia la fecha de ascenso al primer
    #: equipo; la referencia dice que `ArrivalDate` es «the date of
    #: arrival to current team» y la aritmetica lo confirmaba: los 43
    #: ex-canteranos salian vendidos ANTES de «ascender» (2026-08-31).
    arrived_at_current_team: Mapped[datetime | None] = mapped_column(UtcDateTime())
    sold_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    sold_for: Mapped[int | None] = mapped_column(Integer)
    current_team_name: Mapped[str | None] = mapped_column(String(128))
    current_tsi: Mapped[int | None] = mapped_column(Integer)
    refreshed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())


class YouthPlayer(Base):
    """Identidad estable de un juvenil propio. DATABASE.md: `youth_players`.

    Sólo canteranos del propio club: las reglas de CHPP permiten mostrar datos
    actuales de terceros pero no llevar su histórico, y un juvenil ajeno ni
    siquiera es visible.
    """

    __tablename__ = "youth_players"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_youth_player_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    first_name: Mapped[str] = mapped_column(String(64))
    last_name: Mapped[str] = mapped_column(String(64))
    arrived_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    left_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: La especialidad, con los mismos códigos que la plantilla principal. Va
    #: aquí y no en el snapshot porque no cambia nunca. `0` es a la vez "sin
    #: especialidad" y "todavía no sincronizado" -- ver la migración 0077.
    specialty: Mapped[int] = mapped_column(Integer, default=0)


class YouthSnapshot(Base):
    """Append-only, igual que el resto: una fila por cambio real.

    Cada skill tiene nivel actual y techo. El techo puede ser NULL mientras el
    ojeador no lo haya revelado, y esa diferencia importa: un techo desconocido
    no es un techo bajo, y el motor de academia los trata distinto.
    """

    __tablename__ = "youth_snapshots"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    youth_player_id: Mapped[int] = mapped_column(ForeignKey("youth_players.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    age_years: Mapped[int] = mapped_column(SmallInteger)
    age_days: Mapped[int] = mapped_column(SmallInteger)
    keeper: Mapped[int | None] = mapped_column(SmallInteger)
    keeper_max: Mapped[int | None] = mapped_column(SmallInteger)
    defending: Mapped[int | None] = mapped_column(SmallInteger)
    defending_max: Mapped[int | None] = mapped_column(SmallInteger)
    playmaking: Mapped[int | None] = mapped_column(SmallInteger)
    playmaking_max: Mapped[int | None] = mapped_column(SmallInteger)
    winger: Mapped[int | None] = mapped_column(SmallInteger)
    winger_max: Mapped[int | None] = mapped_column(SmallInteger)
    passing: Mapped[int | None] = mapped_column(SmallInteger)
    passing_max: Mapped[int | None] = mapped_column(SmallInteger)
    scoring: Mapped[int | None] = mapped_column(SmallInteger)
    scoring_max: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces_max: Mapped[int | None] = mapped_column(SmallInteger)
    # `IsMaxReached` de CHPP: la habilidad ya tocó su techo y no subirá más,
    # aunque el techo siga oculto. Es un dato aparte del par nivel/techo, se
    # puede saber "ya no crece" sin saber en qué número se paró.
    keeper_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    defending_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    playmaking_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    winger_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    passing_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    scoring_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    set_pieces_max_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    minutes_last_match: Mapped[int] = mapped_column(SmallInteger, default=0)
    # `CanBePromotedIn`: días hasta poder subirlo al primer equipo. Distinto
    # del plazo para no perderlo por edad, ver la migración 0050.
    can_be_promoted_in: Mapped[int | None] = mapped_column(SmallInteger)
    content_hash: Mapped[bytes] = mapped_column(LargeBinary(32))

    __table_args__ = (Index("ix_ys_player_time", "youth_player_id", "captured_at"),)


class YouthScoutReport(Base):
    """Lo que dijo el ojeador que trajo a un canterano. Migración 0063.

    Una fila por canterano. El ojeador que lo encontró no cambia nunca;
    `MayUnlock` sí --se apaga cuando esa habilidad se revela--, así que
    `fetched_at` dice de cuándo es la lectura.

    Los comentarios se guardan con su TEXTO literal, no destilados: el dato
    (habilidad, nivel, potencial) ya vive en las fotos, y lo único que existe
    aquí es cómo lo contó el ojeador.
    """

    __tablename__ = "youth_scout_reports"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    youth_player_id: Mapped[int] = mapped_column(
        ForeignKey("youth_players.id"), unique=True, index=True
    )
    scout_id: Mapped[int | None] = mapped_column(BigInteger)
    scout_name: Mapped[str] = mapped_column(String(128), default="")
    scouting_region_id: Mapped[int | None] = mapped_column(Integer)
    comments_json: Mapped[str] = mapped_column(Text, default="[]")
    may_unlock_json: Mapped[str] = mapped_column(Text, default="{}")
    fetched_at: Mapped[datetime] = mapped_column(UtcDateTime())


class StaffSnapshot(Base):
    """Staff del club, append-only. `assistant_trainer_levels` (0–10) es la
    pieza que cierra la fórmula de entrenamiento: el nivel de ayudantes leído,
    no supuesto. El nivel del entrenador y su tipo vienen de stafflist.
    """

    __tablename__ = "staff_snapshots"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    sync_id: Mapped[int] = mapped_column(ForeignKey("syncs.id"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())
    assistant_trainer_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    form_coach_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    medic_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    sport_psychologist_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    tactical_assistant_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    financial_director_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    spokesperson_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    # Del fichero stafflist (entrenador principal)
    trainer_skill_level: Mapped[int] = mapped_column(SmallInteger, default=0)
    trainer_type: Mapped[int] = mapped_column(SmallInteger, default=2)
    trainer_leadership: Mapped[int] = mapped_column(SmallInteger, default=0)
    youth_investment: Mapped[int] = mapped_column(Integer, default=0)
    youth_level: Mapped[int] = mapped_column(SmallInteger, default=0)
    # HL-2xx, 2026-08-12: roster real de stafflist.xml (nombre/tipo/nivel de
    # cada persona), serializado, club.xml ya no trae niveles agregados por
    # puesto (verificado en vivo), así que las 7 columnas de arriba se
    # calculan sumando ESTE roster, no leyendo un campo que ya no existe.
    staff_members_json: Mapped[str | None] = mapped_column(String(4000))
    content_hash: Mapped[bytes] = mapped_column(LargeBinary(32))

    __table_args__ = (Index("ix_staff_team_time", "team_id", "captured_at"),)


class WorldContext(Base):
    """Contexto del mundo POR PAÍS/LIGA, una fila por cada `LeagueID` que
    trae `worlddetails.xml` (2026-08-04: corregido para guardar el
    `<LeagueList>` completo, no solo un país). Es la fuente de verdad de la
    moneda (fin del ×10 a mano) y de la temporada/jornada (arregla HL-007).
    Cada país tiene su PROPIA temporada, verificado en vivo: Suecia
    temporada 95, Colombia 83, Grecia 80, `season_offset` es la diferencia
    fija respecto a Suecia (la liga "reloj maestro"). Se sobrescribe: es
    estado actual, no histórico.
    """

    __tablename__ = "world_context"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_league_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    # Identidad oficial del país dentro de CHPP. `country_code` es ISO 3166-1
    # alpha-2 (CountryCode de worlddetails.xml) y alimenta las banderas de la
    # interfaz sin inferir nada a partir del nombre traducido.
    country_id: Mapped[int] = mapped_column(Integer, default=0, index=True)
    country_code: Mapped[str] = mapped_column(String(2), default="")
    league_name: Mapped[str] = mapped_column(String(128), default="")
    country_name: Mapped[str] = mapped_column(String(128), default="")
    # Las dos selecciones del pais, para saber donde mirar cuando a un jugador
    # de aqui le sube el contador de partidos internacionales. Vienen gratis
    # en worlddetails, que ya se descarga entero.
    national_team_id: Mapped[int] = mapped_column(Integer, default=0)
    u21_team_id: Mapped[int] = mapped_column(Integer, default=0)
    season: Mapped[int] = mapped_column(SmallInteger, default=0)
    # Diferencia fija de temporada respecto a Suecia, informativo (la
    # aritmética de `season_at` en player_balance.py solo necesita `season`
    # actual, no este offset), pero documenta POR QUÉ un país no comparte
    # numeración de temporada con otro.
    season_offset: Mapped[int] = mapped_column(SmallInteger, default=0)
    match_round: Mapped[int] = mapped_column(SmallInteger, default=0)
    match_rounds_left: Mapped[int] = mapped_column(SmallInteger, default=0)
    number_of_levels: Mapped[int] = mapped_column(SmallInteger, default=0)
    # 1 = masculino, 2 = femenino. Los premios Femme son 25% menores.
    league_system_id: Mapped[int] = mapped_column(SmallInteger, default=1)
    currency_name: Mapped[str] = mapped_column(String(16), default="")
    currency_rate: Mapped[float] = mapped_column(Float, default=1.0)
    training_date: Mapped[datetime | None] = mapped_column(UtcDateTime())
    # Momento oficial de la actualización económica semanal de esta liga.
    # Es el ancla para contar salarios por cruces reales, no por bloques de
    # siete días desde la compra.
    economy_date: Mapped[datetime | None] = mapped_column(UtcDateTime())
    cup_match_date: Mapped[datetime | None] = mapped_column(UtcDateTime())
    series_match_date: Mapped[datetime | None] = mapped_column(UtcDateTime())
    refreshed_at: Mapped[datetime | None] = mapped_column(UtcDateTime())


class WorldCup(Base):
    """Copas de UN país, de `worlddetails.xml` (`<League><Cups><Cup>`)
    2026-08-04, pedido explícitamente para reemplazar el `CUP_LEVEL_NAMES`
    hardcodeado de `cup.py`, que además tenía un bug real: keyeaba solo por
    `CupLevel` (1-5 supuestos) cuando Hattrick en realidad usa `CupLevel` +
    `CupLevelIndex` para distinguir las copas paralelas de un mismo nivel
    (en Colombia, nivel 2 tiene 3 copas: Esmeralda/Rubí/Zafiro, índices
    1/2/3), sin el índice, las tres colapsaban al mismo nombre. Se
    sobrescribe cada sync: estado actual, no histórico."""

    __tablename__ = "world_cups"
    __table_args__ = (
        UniqueConstraint(
            "ht_league_id",
            "cup_league_level",
            "cup_level",
            "cup_level_index",
            name="uq_world_cup_key",
        ),
    )
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_league_id: Mapped[int] = mapped_column(BigInteger, index=True)
    ht_cup_id: Mapped[int] = mapped_column(BigInteger, default=0)
    cup_name: Mapped[str] = mapped_column(String(128), default="")
    cup_league_level: Mapped[int] = mapped_column(SmallInteger, default=0)
    cup_level: Mapped[int] = mapped_column(SmallInteger)
    cup_level_index: Mapped[int] = mapped_column(SmallInteger)
    # Ronda oficial de ESTA copa y cuántas faltan, no la jornada de Liga.
    # worlddetails.xml las entrega dentro de cada <Cups><Cup>.
    match_round: Mapped[int] = mapped_column(SmallInteger, default=-1)
    match_rounds_left: Mapped[int] = mapped_column(SmallInteger, default=0)


class SkillUp(Base):
    """Subida de habilidad CONFIRMADA por Hattrick (trainingevents). A
    diferencia de detectar cruces comparando snapshots, esto es evidencia
    directa: Hattrick dice quién subió qué y cuándo. Alimenta la calibración
    de experiencia y valida la fórmula de entrenamiento.

    Único por (jugador, habilidad, nivel nuevo): un mismo pop no se cuenta dos
    veces aunque se sincronice el fichero varias veces.
    """

    __tablename__ = "skill_ups"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    skill_id: Mapped[int] = mapped_column(SmallInteger)
    old_level: Mapped[int] = mapped_column(SmallInteger)
    new_level: Mapped[int] = mapped_column(SmallInteger)
    season: Mapped[int] = mapped_column(SmallInteger)
    match_round: Mapped[int] = mapped_column(SmallInteger)
    day_number: Mapped[int] = mapped_column(SmallInteger, default=0)
    recorded_at: Mapped[datetime | None] = mapped_column(UtcDateTime())

    __table_args__ = (
        Index("ix_skillup_unique", "ht_player_id", "skill_id", "new_level", unique=True),
    )


class DismissedInsight(Base):
    """Alerta que el usuario archivó con la X, 2026-08-16.

    Las alertas no existen como filas: `domain.engines.insights` las deriva de
    los datos en cada petición. Lo que se guarda aquí es la decisión de
    archivarla, más una copia del texto archivado para que el buzón pueda
    mostrarlo aunque la condición que la disparó ya no se cumpla.

    `fingerprint` (hash de severidad+título+detalle+acción) es lo que impide
    que archivar sea silenciar: si la alerta se regenera con otro contenido
    otra cifra, otra severidad, la huella deja de coincidir y vuelve sola a
    la lista activa.
    """

    __tablename__ = "dismissed_insights"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    key: Mapped[str] = mapped_column(String(128))
    fingerprint: Mapped[str] = mapped_column(String(64))
    severity: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(String(1000))
    action: Mapped[str] = mapped_column(String(500), default="")
    module: Mapped[str] = mapped_column(String(64), default="")
    dismissed_at: Mapped[datetime] = mapped_column(UtcDateTime())

    __table_args__ = (UniqueConstraint("team_id", "key", name="uq_dismissed_insight"),)


class MatchPrediction(Base):
    """Lo que dijimos que iba a pasar, guardado ANTES de que pasara.

    2026-09-26, pedido del usuario. Las predicciones se calculaban al vuelo
    cada vez que alguien abria Liga y se tiraban, asi que despues del partido
    no habia forma honesta de decir «esto es lo que te dijimos». Se podia
    recalcular hacia atras, pero eso no es lo que dijimos: es lo que diriamos
    hoy con los datos de entonces, que no es lo mismo y a veces ni se parece.

    Una fila por partido, reescrita mientras el partido siga por jugarse: lo
    que vale es lo ultimo que el usuario llego a ver antes del pitido. En
    cuanto se juega deja de ser un cruce pendiente y nadie la vuelve a tocar.

    `engine` NO ES DECORACION. La mezcla del motor cambio el 2026-09-20 (de
    80/20 con la ordinal a 100/0). Sin saber que version dijo un numero, un
    acierto de septiembre se estaria juzgando contra un motor que no lo dijo.
    """

    __tablename__ = "match_predictions"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, index=True)
    #: DE QUIEN ES ESTE PRONOSTICO (2026-09-28, senalado en la revision de la
    #: PR). Un partido tiene dos lados, y los dos pueden estar conectados a HT
    #: Lens: la misma cuenta con sus dos clubes, o dos managers distintos. Y el
    #: pronostico NO es el mismo para los dos, porque el motor de zonas usa la
    #: alineacion que ESE manager mando. Con la clave unica solo en el partido,
    #: el segundo en abrir Liga pisaba la fila del primero, y despues del
    #: partido su parte le enseñaba una terna que nunca vio. Que es justo lo
    #: contrario de para lo que existe esta tabla.
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    #: Desde el LOCAL, igual que las pinta la pantalla.
    home_win: Mapped[float] = mapped_column(Float)
    draw: Mapped[float] = mapped_column(Float)
    away_win: Mapped[float] = mapped_column(Float)
    expected_home_goals: Mapped[float] = mapped_column(Float)
    expected_away_goals: Mapped[float] = mapped_column(Float)
    most_likely_score: Mapped[str] = mapped_column(String(16), default="")
    #: Con que se predijo: «zonas» (el motor de duelos) o «goles» (el respaldo
    #: agregado de la temporada, que ignora alineaciones y tacticas).
    source: Mapped[str] = mapped_column(String(16), default="")
    engine: Mapped[str] = mapped_column(String(32), default="")
    #: LO QUE SUPONÍAMOS (2026-11-22, para la autopsia del partido): las nueve
    #: valoraciones de cada lado y el factor de táctica con que entraron en el
    #: motor, DESDE EL LADO PROPIO. `None` en los partidos de antes y cuando
    #: se predijo con el respaldo de goles, que no usa valoraciones.
    supuesto_json: Mapped[str | None] = mapped_column(Text)
    computed_at: Mapped[datetime] = mapped_column(UtcDateTime())

    __table_args__ = (
        UniqueConstraint("ht_match_id", "team_id", name="uq_match_predictions_partido_equipo"),
    )


class MatchWeather(Base):
    """Pronóstico del clima de la región donde se juega un partido, 2026-08-18.

    Hattrick decide el clima por REGIÓN y solo lo publica a un día vista:
    `regiondetails.xml` trae el de hoy y el de mañana, y nada más. Por eso
    esta tabla guarda los dos números junto con `forecast_taken_at`, la
    `FetchedDate` del propio fichero: sin saber qué día era "hoy" cuando se
    pidió, los dos valores no se pueden situar en el calendario y un
    pronóstico de anteayer se leería como el de esta tarde.

    Una fila por partido: se reescribe en cada sync mientras el partido siga
    por jugarse, porque el pronóstico cambia de un día para otro.
    """

    __tablename__ = "match_weather"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    # El estadio donde se juega, que es de dónde sale la región: en un partido
    # de visitante es la del rival, no la propia.
    venue_ht_team_id: Mapped[int] = mapped_column(BigInteger)
    ht_region_id: Mapped[int] = mapped_column(BigInteger)
    region_name: Mapped[str] = mapped_column(String(128), default="")
    # -1 = CHPP no lo trajo. 0 lluvia, 1 nublado, 2 parcialmente nublado,
    # 3 soleado, ver `domain.engines.weather`.
    weather_today: Mapped[int] = mapped_column(SmallInteger, default=-1)
    weather_tomorrow: Mapped[int] = mapped_column(SmallInteger, default=-1)
    # Reloj del SERVIDOR de Hattrick, no el nuestro: es el que define qué día
    # es "hoy" para los dos campos de arriba.
    forecast_taken_at: Mapped[datetime] = mapped_column(UtcDateTime())
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())


class GuestbookEntry(Base):
    """Una firma del libro de visitas.

    2026-09-05, pedido por el usuario: un sitio donde la gente que usa Hattrick Lens
    deje un mensaje, y de donde salgan las funcionalidades siguientes.

    Se guarda el `user_id` de quien firma --el libro pide sesión, así que nadie
    escribe de forma anónima-- pero lo que se ENSEÑA es el nombre del club y la
    liga, no el nombre de la cuenta: en Hattrick uno se conoce por su equipo.

    El nombre del club se copia en la fila en vez de leerse del equipo cada
    vez. Un club puede cambiar de nombre, y entonces una firma de hace un año
    aparecería atribuida a un club que no existía cuando se escribió.

    `hidden` es la moderación: una firma no se borra, se esconde. Borrarla
    dejaría a quien la escribió sin saber que pasó, y a nosotros sin saber qué
    había cuando alguien pregunte.
    """

    __tablename__ = "guestbook_entries"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    #: Cómo se llamaba el club al firmar. Vacío si quien firma aún no ha
    #: sincronizado ninguno.
    team_name: Mapped[str] = mapped_column(String(120), default="")
    country: Mapped[str] = mapped_column(String(64), default="")
    message: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)


class TrainingMatch(Base):
    """Un partido ajeno, recogido UNA vez para entrenar el modelo de predicción.

    2026-09-05. Vive en su propia tabla y no en `matches` por dos motivos que
    no son de gusto:

    - `matches` son TUS partidos, y se reescriben en cada sincronización. Estos
      no se vuelven a pedir: son material de entrenamiento, no estado del club.
    - Se recogen una vez y se refrescan como mucho una vez al año, avisando al
      autor. Mezclarlos obligaría a distinguirlos en cada consulta que ya
      existe.

    Se guarda PLANO --los dos lados en la misma fila-- porque es una tabla de
    modelado: cada fila es una observación y las columnas son sus variables.
    Normalizarla en dos filas obligaría a unirla consigo misma para todo.

    Sólo entran partidos oficiales (liga, promoción y copa). Un torneo o un
    amistoso se juegan con suplentes y no dicen nada de la fuerza del equipo.
    """

    __tablename__ = "training_matches"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    match_type: Mapped[int] = mapped_column(SmallInteger, index=True)
    played_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), index=True)

    home_team_id: Mapped[int] = mapped_column(BigInteger, index=True)
    away_team_id: Mapped[int] = mapped_column(BigInteger, index=True)
    home_goals: Mapped[int] = mapped_column(SmallInteger)
    away_goals: Mapped[int] = mapped_column(SmallInteger)

    home_midfield: Mapped[int] = mapped_column(SmallInteger)
    home_left_def: Mapped[int] = mapped_column(SmallInteger)
    home_central_def: Mapped[int] = mapped_column(SmallInteger)
    home_right_def: Mapped[int] = mapped_column(SmallInteger)
    home_left_att: Mapped[int] = mapped_column(SmallInteger)
    home_central_att: Mapped[int] = mapped_column(SmallInteger)
    home_right_att: Mapped[int] = mapped_column(SmallInteger)
    home_sp_def: Mapped[int] = mapped_column(SmallInteger)
    home_sp_att: Mapped[int] = mapped_column(SmallInteger)
    home_tactic_type: Mapped[int] = mapped_column(SmallInteger, default=0)
    home_tactic_skill: Mapped[int] = mapped_column(SmallInteger, default=0)

    away_midfield: Mapped[int] = mapped_column(SmallInteger)
    away_left_def: Mapped[int] = mapped_column(SmallInteger)
    away_central_def: Mapped[int] = mapped_column(SmallInteger)
    away_right_def: Mapped[int] = mapped_column(SmallInteger)
    away_left_att: Mapped[int] = mapped_column(SmallInteger)
    away_central_att: Mapped[int] = mapped_column(SmallInteger)
    away_right_att: Mapped[int] = mapped_column(SmallInteger)
    away_sp_def: Mapped[int] = mapped_column(SmallInteger)
    away_sp_att: Mapped[int] = mapped_column(SmallInteger)
    away_tactic_type: Mapped[int] = mapped_column(SmallInteger, default=0)
    away_tactic_skill: Mapped[int] = mapped_column(SmallInteger, default=0)

    #: Cuándo se recogió. De aquí sale el aviso anual de refresco.
    collected_at: Mapped[datetime] = mapped_column(UtcDateTime())


class RivalMatch(Base):
    """Un partido ya jugado de un equipo AJENO, guardado para no repedirlo.

    2026-09-09, pedido del usuario: «me dice que ya llamé muchísimas veces la
    info de rivales y sus partidos, y es verdad».

    QUÉ PROBLEMA RESUELVE. Abrir la ficha de un rival costaba una llamada de
    alineación y otra de detalle POR PARTIDO mirado, cada vez, para siempre.
    Un partido terminado no cambia nunca, así que pagarlo más de una vez es
    tirar cuota de Hattrick. El sync guarda aquí los últimos cinco oficiales
    de cada contrincante de liga y del de copa, y la ficha lee de aquí.

    POR QUÉ NO EN `matches` + `match_ratings`. Aquellas son las tablas del
    CLUB: `matches` se reescribe entera en cada sincronización y toda consulta
    que ya existe da por hecho que sus filas son partidos propios o del
    calendario de la serie. Meter aquí partidos de un equipo ajeno contra un
    tercero obligaría a filtrarlos en cada una de esas consultas, y la que se
    olvidara empezaría a contar partidos que no son del usuario.

    UNA FILA POR (RIVAL, PARTIDO), y guarda el lado DEL RIVAL. El mismo
    partido puede acabar aquí dos veces si los dos equipos son contrincantes
    de liga, cada fila con los ratings de uno: es lo que hace que leerla sea
    un `WHERE team_ht_id = ...` sin tener que decidir de qué lado mirar.

    VENTANA DESLIZANTE DE CINCO. Al entrar el sexto se borra el más viejo
    (`PARTIDOS_GUARDADOS_POR_RIVAL`). No es un archivo histórico: es la
    muestra que la ficha necesita, y una muestra vieja describe a un equipo
    que ya no existe.
    """

    __tablename__ = "rival_matches"
    __table_args__ = (
        UniqueConstraint("team_ht_id", "ht_match_id", name="uq_rival_match_por_equipo"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    #: De qué equipo es esta lectura. NO es necesariamente el local.
    team_ht_id: Mapped[int] = mapped_column(BigInteger, index=True)
    ht_match_id: Mapped[int] = mapped_column(BigInteger, index=True)
    match_type: Mapped[int] = mapped_column(SmallInteger)
    played_at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)

    #: El marcador entero, para poder escribir «Equipo A 1 - 0 Equipo B» sin
    #: volver a pedir nada (2026-09-09, pedido del usuario para la etiqueta de
    #: «Último partido»).
    home_team_ht_id: Mapped[int] = mapped_column(BigInteger)
    away_team_ht_id: Mapped[int] = mapped_column(BigInteger)
    home_team_name: Mapped[str] = mapped_column(String(128))
    away_team_name: Mapped[str] = mapped_column(String(128))
    home_goals: Mapped[int] = mapped_column(SmallInteger, default=-1)
    away_goals: Mapped[int] = mapped_column(SmallInteger, default=-1)

    #: Los nueve ratings DEL RIVAL en ese partido. `None` cuando el detalle no
    #: se pudo leer: la alineación sirve igual para nombres y posiciones.
    midfield: Mapped[int | None] = mapped_column(SmallInteger)
    left_def: Mapped[int | None] = mapped_column(SmallInteger)
    central_def: Mapped[int | None] = mapped_column(SmallInteger)
    right_def: Mapped[int | None] = mapped_column(SmallInteger)
    left_att: Mapped[int | None] = mapped_column(SmallInteger)
    central_att: Mapped[int | None] = mapped_column(SmallInteger)
    right_att: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces_def: Mapped[int | None] = mapped_column(SmallInteger)
    set_pieces_att: Mapped[int | None] = mapped_column(SmallInteger)
    tactic_type: Mapped[int] = mapped_column(SmallInteger, default=0)
    tactic_skill: Mapped[int] = mapped_column(SmallInteger, default=0)
    formation: Mapped[str | None] = mapped_column(String(16))

    #: La alineación tal cual la devuelve el lector, en JSON. Se guarda entera
    #: y no normalizada en filas porque se lee siempre entera y nunca se
    #: consulta por jugador: partirla serían once filas por partido para
    #: volver a juntarlas en cada lectura.
    lineup_json: Mapped[str] = mapped_column(Text, default="[]")

    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())


def orden_del_club_principal() -> tuple[Any, ...]:
    """Cómo se ordenan los clubes de un manager para elegir «el suyo».

    Vive AQUÍ y no en cada consulta porque se usa en dos sitios que deciden
    cosas distintas con la misma regla --la moneda que hereda un club de liga
    internacional, y el país al que se atribuye a una persona-- y la primera
    vez que se escribió dos veces, una de las dos copias se arregló y la otra
    no. Un tercer sitio que la necesite tiene que llamar a esto.

    Tres escalones, y el de en medio es el que importa:

    1. El que Hattrick marca como principal (`IsPrimaryClub`).
    2. Los que NO CONSTA si lo son (`NULL`).
    3. Los marcados explícitamente como NO principales.

    `NULL` no es «no es el principal», es «todavía no se ha leído de Hattrick»,
    y un club dado de alta antes de que se guardara ese dato no puede quedar
    por detrás de uno del que sí consta que no lo es. Dejar `NULL` y `False`
    empatados fue justo el fallo que señaló la revisión de la PR #7: empatados,
    desempata la fecha de fundación, y el principal puede perfectamente no
    tenerla --los clubes nacen sin fecha al conectar la cuenta y sólo la
    reciben al sincronizarse uno a uno--, así que ganaba el secundario.

    Al final, la fecha y el id: para las cuentas antiguas, de cuando nada de
    esto se guardaba, donde los tres escalones empatan.
    """
    return (
        case(
            (Team.is_primary_club.is_(True), 0),
            (Team.is_primary_club.is_(None), 1),
            else_=2,
        ),
        Team.founded_at.asc().nulls_last(),
        Team.id.asc(),
    )


class MarketEstimate(Base):
    """Una lectura del precio por comparables, para poder dibujar la serie.

    POR QUE HACE FALTA UNA TABLA. `market_sales` sabe como esta el fondo
    AHORA, no como estuvo: cuando una venta se resuelve, su puja se pisa con
    el precio de cierre y el valor anterior desaparece. Sin guardar la
    lectura no hay forma de reconstruir que decia el numero la semana pasada.

    UNA FILA POR CAMBIO, no por fecha. Se anota cuando la estimacion de ese
    jugador cambia de verdad --porque le toco turno y entraron ventas, o
    porque una subasta cerro y paso a precio real-- y no cuando pasa el
    tiempo. Asi la serie cuenta tambien el ritmo: tramos planos donde no
    ocurrio nada y escalones donde entro un dato.

    `prices_json` lleva los precios que formaron ESA lectura, con su estado,
    porque la grafica enseña la nube entera y no solo la media: la dispersion
    es la mitad de lo que hay que juzgar. Son unas pocas decenas de numeros
    por fila.
    """

    __tablename__ = "market_estimates"
    __table_args__ = (Index("ix_market_estimates_serie", "team_id", "ht_player_id", "captured_at"),)

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    #: El jugador TUYO al que se le estimo el precio.
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    captured_at: Mapped[datetime] = mapped_column(UtcDateTime())

    #: En moneda base del juego, como todo lo que viene de CHPP. Nulos
    #: mientras no hubiera bastantes ventas para dar numero.
    mean_price: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    median_price: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    n: Mapped[int] = mapped_column(Integer, default=0)
    min_weight: Mapped[int] = mapped_column(Integer, default=0)
    provisional: Mapped[int] = mapped_column(Integer, default=0)
    #: `[{"precio": 1234, "firme": false}, ...]`, los puntos de la nube.
    prices_json: Mapped[str] = mapped_column(Text, default="[]")
    #: CON QUE SE LE COMPARABA ESE DIA: la ventana que de verdad salio por el
    #: cable, en una cadena (`clave_de_criterios`). Cuando cambia, la grafica
    #: SIGUE y marca esa semana con lo que cambio (2026-11-15, decision del
    #: usuario; hasta entonces volvia a empezar).
    #:
    #: Los criterios son del jugador y Hattrick los recalcula con el: al cumplir
    #: años cambia su ventana de edad, y al subir una habilidad cambia cual lo
    #: identifica. Desde ese momento el barrido pregunta por OTRA gente, y por
    #: eso se marca: un salto ahi puede ser del jugador y no del mercado.
    #:
    #: Vacia en las filas anteriores a la columna, y la vacia no coincide con
    #: ninguna ventana: el primer punto nuevo abre tramo. Ver la migracion 0107.
    criteria_key: Mapped[str] = mapped_column(String(120), default="", server_default="")
    #: LA SEMANA DE HATTRICK a la que pertenece este punto, «TT-ss»
    #: (2026-11-08, decisión del usuario). Una fila por semana y jugador, no
    #: una por cambio.
    #:
    #: La semana la decide la FECHA DE CIERRE de las ventas, no cuándo nos
    #: enteramos: «todo lo que haya sido finalizado en la semana TT-ss pasa a
    #: ser parte del Promedio de la semana». Una subasta que cierra el domingo
    #: a las 23:00 y se resuelve el lunes cuenta en la semana del domingo, y
    #: por eso una semana pasada puede volver a escribirse mientras le quede
    #: alguna venta sin resolver.
    #:
    #: VACÍA en las filas anteriores a la migración 0113, que son las de la
    #: regla vieja --una por cambio--. La gráfica no las dibuja: la serie
    #: empieza limpia, decisión suya del mismo día.
    season_week: Mapped[str] = mapped_column(String(8), default="", server_default="")


class MarketSale(Base):
    """Una venta del mercado que sirve de comparable, 2026-10-06.

    EL FONDO ES DEL EQUIPO, no del jugador. Por eso cada fila guarda el perfil
    del jugador VENDIDO (su edad y sus tres habilidades que cuentan) y no el
    peso: el peso es relativo a quien pregunta, y guardándolo esta venta sólo
    serviría para aquel para quien se buscó. Con el perfil se vuelve a medir
    contra cualquiera, que es lo que el usuario pidió.

    UNA FILA ES TAMBIÉN LA COLA DE PENDIENTES. Mientras `is_final` sea falso,
    `price` es la puja en curso y hay que volver a preguntar por el precio de
    verdad cuando pase `deadline`; cuando se resuelve, `price` pasa a ser lo
    que se pagó. No son dos tablas porque son dos estados de la misma cosa.

    Por qué importa resolver: el 2026-10-05 Valerio Cataldi tenía 65.000.000
    de puja y cerró en 77.720.000, un 16% más. La puja no sólo es incierta, se
    queda corta.
    """

    __tablename__ = "market_sales"
    __table_args__ = (
        # UNA FILA ES UNA SUBASTA, no un jugador (2026-10-26). El mismo jugador
        # puede tener dos ventas, y Hattrick cuenta las dos: el 490357848 sale
        # dos veces en su propio Comparador, a 215.220 y a 125.000. Y el mismo
        # anuncio aparece días seguidos en el barrido diario, que con esta clave
        # sigue siendo una fila. Ver la migración 0105.
        UniqueConstraint("team_id", "ht_player_id", "deadline", name="uq_market_sale_por_subasta"),
        Index("ix_market_sales_pendientes", "team_id", "is_final", "deadline"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    #: El jugador VENDIDO, que no es de tu equipo.
    ht_player_id: Mapped[int] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(String(128), default="")
    #: En la moneda base del juego, como todo lo que viene de CHPP.
    price: Mapped[int] = mapped_column(BigInteger, default=0)
    #: Falso mientras `price` sea una puja en curso.
    is_final: Mapped[bool] = mapped_column(Boolean, default=False)
    #: La puja con la que entró, que NO se pisa al resolver. `price` pasa a
    #: ser el precio de cierre; ésta se queda, y la diferencia entre las dos
    #: es cuánto se quedaba corta la puja.
    bid_price: Mapped[int] = mapped_column(BigInteger, default=0)
    #: Cuándo cierra la subasta. Pasada esa fecha se puede preguntar el precio.
    deadline: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: Cuándo se encontró. Gobierna la caducidad: `VIDA`, veinticuatro
    #: semanas desde el 2026-11-07 (antes siete).
    seen_at: Mapped[datetime] = mapped_column(UtcDateTime())
    #: Cuántas veces se ha intentado resolver sin encontrar la venta.
    resolve_attempts: Mapped[int] = mapped_column(Integer, default=0)
    #: Cuándo se preguntó por última vez. UN INTENTO AL DÍA POR VENTA
    #: (2026-10-09, decisión del usuario).
    #:
    #: Hace falta desde que se pregunta en cuanto pasa el plazo, sin margen.
    #: La resolución corre en CADA sincronización, y la aplicación permite seis
    #: por hora: sin esto, las cinco oportunidades de una venta se gastaban en
    #: la primera hora tras el cierre --todas posteriores al cierre, todas
    #: legítimas-- y la venta se abandonaba antes de que Hattrick llegara a
    #: publicar el traspaso. Con el sello, cinco intentos son cinco días.
    resolve_asked_at: Mapped[datetime | None] = mapped_column(UtcDateTime())
    #: El `TransferID` de Hattrick, en cuanto se resuelve. Cero mientras sea
    #: una puja: el fichero del mercado no publica ese id, así que hasta que
    #: la venta no ocurre no existe.
    ht_transfer_id: Mapped[int] = mapped_column(BigInteger, default=0)

    # ── Su perfil al venderse, que es lo que lo hace comparable ─────────
    age_years: Mapped[int] = mapped_column(Integer, default=0)
    #: Los DIAS de su edad, para el tope de los 17 anos --«Dias <= 24»--, que
    #: es la ultima parte de la regla de Hattrick que faltaba por aplicar.
    #: `-1` significa «no los sabemos»: las ventas guardadas antes de esta
    #: columna, a las que el tope no se les aplica. Lo explica la migracion 0103.
    age_days: Mapped[int] = mapped_column(Integer, default=-1)
    primary_skill: Mapped[str] = mapped_column(String(24), default="")
    primary_level: Mapped[int] = mapped_column(Integer, default=0)
    secondary_skill: Mapped[str] = mapped_column(String(24), default="")
    secondary_level: Mapped[int] = mapped_column(Integer, default=0)
    tertiary_skill: Mapped[str] = mapped_column(String(24), default="")
    tertiary_level: Mapped[int] = mapped_column(Integer, default=0)
    specialty: Mapped[int] = mapped_column(Integer, default=0)
    #: Su TSI al encontrarlo. No decide el parecido; se enseña.
    tsi: Mapped[int] = mapped_column(Integer, default=0)
    #: Su FORMA al encontrarlo, de 1 a 8. Columna del comparador que el usuario
    #: pidió el 2026-11-07; el parser del mercado ya la traía y se tiraba.
    #: `-1` es «no la sabemos», que son todas las ventas guardadas antes.
    form: Mapped[int] = mapped_column(Integer, default=-1)
    #: Lo que PEDÍA el vendedor cuando se abrió esta fila, y sólo entonces:
    #: volver a ver el anuncio no lo pisa, porque los vendedores lo bajan y lo
    #: que se quiere guardar es el precio INICIAL. Cero es «no lo sabemos».
    asking_price: Mapped[int] = mapped_column(BigInteger, default=0)
    #: El pais de nacimiento, para la bandera de la tabla.
    country_id: Mapped[int] = mapped_column(Integer, default=0)
    #: Las SIETE habilidades, en JSON (2026-10-10). Las tres de arriba bastan
    #: para nuestra escalera, pero no para la regla del propio Hattrick, que
    #: mira tambien la cuarta y pone tope a las demas. Nulo en las ventas
    #: anteriores a esta columna: esas no pueden llevar el sello del juego, y
    #: se miden con nuestra escalera como siempre.
    skills_json: Mapped[str | None] = mapped_column(String(512), nullable=True)
    #: `[[momento ISO, puja], ...]`, una entrada cada vez que la puja cambia
    #: (0118). Sirve para saber cuánto iba la puja en la visita anterior.
    bid_history_json: Mapped[str] = mapped_column(Text, default="[]", server_default="[]")


class PlayerClassification(Base):
    """Una clasificación propia del usuario, con sus grupos (2026-11-18).

    «Mercado» con Vender / Mantener / Duda, «Rol» con Capitán / Lanzador…
    Dentro de cada una, un jugador está en un solo grupo, como en las de la
    app; en dos clasificaciones distintas, en uno de cada una.
    """

    __tablename__ = "player_classifications"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime())


class PlayerGroup(Base):
    """Un grupo de una clasificación propia (Clasificación de jugadores →
    Personalizar).

    2026-11-16: «Creas grupos y pones a cada jugador donde quieras». Él les
    pone nombre y color. Desde el 2026-11-18 cada grupo pertenece a una
    clasificación propia, y quién va en cada uno lo guarda
    `PlayerGroupMember`. Borrar un grupo devuelve a sus jugadores a «Sin
    grupo» en esa clasificación.
    """

    __tablename__ = "player_groups"
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    #: Nulo sólo en filas anteriores a la 0116, que la migración rellena.
    classification_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(String(40))
    #: Uno de los colores de la paleta de la pantalla («blue», «red»…).
    color: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime())


class PlayerGroupMember(Base):
    """En qué grupo está un jugador dentro de una clasificación propia.

    Una fila por jugador y clasificación, y la restricción única lo impone:
    dentro de una clasificación, un jugador en un solo grupo. Sin fila es
    «Sin grupo».
    """

    __tablename__ = "player_group_members"
    __table_args__ = (
        UniqueConstraint(
            "team_id", "ht_player_id", "classification_id", name="uq_un_grupo_por_clasificacion"
        ),
    )
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    ht_player_id: Mapped[int] = mapped_column(BigInteger)
    classification_id: Mapped[int] = mapped_column(BigInteger)
    group_id: Mapped[int] = mapped_column(BigInteger)


class PlayerClassReading(Base):
    """Las clases de un jugador en una lectura (2026-11-18).

    Para que Cambios diga quién cambió de clase desde la sincronización
    anterior. Una lectura es la sincronización de la que salen las fotos de
    la plantilla, y se escribe la primera vez que se miran las clases después
    de ella. Sólo las tres de la app; las propias las mueve el usuario y no
    son noticia.
    """

    __tablename__ = "player_class_readings"
    __table_args__ = (
        UniqueConstraint("team_id", "sync_id", "ht_player_id", name="uq_una_lectura_por_jugador"),
        Index("ix_player_class_readings_team_sync", "team_id", "sync_id"),
    )
    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"))
    sync_id: Mapped[int] = mapped_column(BigInteger)
    ht_player_id: Mapped[int] = mapped_column(BigInteger)
    titularidad: Mapped[str] = mapped_column(String(16))
    rentabilidad: Mapped[str] = mapped_column(String(16))
    etapa: Mapped[str] = mapped_column(String(16))
    #: Dimensión económica (2026-12-09); vacía en las lecturas de antes.
    economica: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime())
