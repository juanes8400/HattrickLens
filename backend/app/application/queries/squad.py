"""SquadQueryService, plantilla con ratings de posición. HL-021 y HL-022."""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.squad import (
    ComparisonWindow,
    PositionRatingDTO,
    SquadComparison,
    SquadHistoryEntry,
    SquadPlayer,
    SquadResponse,
    SquadTotals,
)
from app.application.queries.player_balance import _region_del_mapa
from app.application.queries.weekly import (
    cierre_mas_cercano,
    latest_per_iso_week,
    start_of_iso_week,
)
from app.domain.engines import htms
from app.domain.engines.position_engine import (
    best_position,
    rate,
    rate_all,
)
from app.domain.engines.position_engine import (
    positions as engine_positions,
)
from app.domain.engines.position_engine import (
    special_roles as engine_special_roles,
)
from app.domain.value_objects.ht_constants import (
    PLAYER_AGGRESSIVENESS,
    PLAYER_AGREEABILITY,
    PLAYER_HONESTY,
    SPECIALTIES,
    match_role_short_label,
    sin_habilidades_de_campo,
)
from app.infrastructure.db import models as m

SKILL_COLS = ("keeper", "defending", "playmaking", "winger", "passing", "scoring", "set_pieces")

# 2026-08-09, pedido explícitamente: "Último partido" solo debe mostrar
# dato si el partido de verdad fue reciente, caso real probado
# (Volodymyr Manakin): `LastMatch` de playerdetails.xml puede ser de hace
# más de un año, no "la semana pasada". La ventana se calcula contra AHORA
# en cada consulta (nunca una fecha fija guardada).
LAST_MATCH_RECENCY_WINDOW = timedelta(days=7)


#: Contra qué se pueden mirar las diferencias de la plantilla, y cuántas
#: semanas atrás mira cada una. `0` es «último cambio», que no elige cierre:
#: cada jugador se compara con su propio snapshot anterior. `None` es
#: «siempre», el cierre más antiguo que haya guardado.
VENTANAS_DE_COMPARACION: tuple[tuple[str, int | None], ...] = (
    ("change", 0),
    ("w1", 1),
    ("w2", 2),
    ("w4", 4),
    ("w8", 8),
    ("w16", 16),
    ("all", None),
)

#: Cuánto puede faltarle al cierre más antiguo para que una ventana siga
#: valiendo. Sin margen, un equipo con ocho semanas justas se quedaba sin la
#: ventana de ocho por unas horas de diferencia entre sincronizaciones.
MARGEN_DE_VENTANA = timedelta(days=3, hours=12)


async def veces_en_venta_en_el_club(session: AsyncSession, player_ids: list[int]) -> dict[int, int]:
    """Las veces que HT Lens vio a cada jugador en venta desde que llegó al club.

    2026-11-23, pedido del usuario: Hattrick no deja poner en venta a un
    jugador más veces que partidos ha jugado, y las dos cuentas van desde que
    llegó. `Player.listing_count` suma todos sus pasos por el club, así que
    sólo vale tal cual para quien ha estado una vez, que es casi todo el mundo
    (y además incluye lo contado antes de que existieran los intentos). Para
    quien se fue y volvió, sólo cuentan los intentos de su paso actual.
    """
    if not player_ids:
        return {}
    pasos = dict(
        (
            await session.execute(
                select(m.PlayerStint.player_id, func.count())
                .where(m.PlayerStint.player_id.in_(player_ids))
                .group_by(m.PlayerStint.player_id)
            )
        ).all()
    )
    totales = dict(
        (
            await session.execute(
                select(m.Player.id, m.Player.listing_count).where(m.Player.id.in_(player_ids))
            )
        ).all()
    )
    volvieron = [pid for pid in player_ids if pasos.get(pid, 0) > 1]
    del_paso_actual: dict[int, int] = {}
    if volvieron:
        del_paso_actual = dict(
            (
                await session.execute(
                    select(m.PlayerListingAttempt.player_id, func.count())
                    .join(m.PlayerStint, m.PlayerStint.id == m.PlayerListingAttempt.stint_id)
                    .where(
                        m.PlayerListingAttempt.player_id.in_(volvieron),
                        m.PlayerStint.left_at.is_(None),
                    )
                    .group_by(m.PlayerListingAttempt.player_id)
                )
            ).all()
        )
    return {
        pid: (del_paso_actual.get(pid, 0) if pid in volvieron else int(totales.get(pid) or 0))
        for pid in player_ids
    }


def cierre_de_la_ventana(history: list[SquadHistoryEntry], ventana: str) -> int | None:
    """Contra qué cierre compara una ventana, o `None` si no elige ninguno.

    LA CUENTA DE FECHAS VIVE AQUÍ Y NO EN LA PANTALLA (2026-09-20). La barra
    de Jugadores ofrece «4 semanas», no un identificador de sincronización:
    un id elegido a mano deja de existir en cuanto entra una semana nueva y
    sale la vigésima, y «cuatro semanas» sigue queriendo decir lo mismo.

    El corte se mide desde el ÚLTIMO CIERRE GUARDADO y no desde hoy, porque
    las diferencias se calculan contra esos datos. Cuál de los cierres cae
    más cerca del corte lo decide `cierre_mas_cercano`, que es la misma
    regla que usa Cambios y donde está contado por qué no vale «el último
    que ya existiera en el corte».

    `history` llega del más reciente al más antiguo, y el primero es el
    retrato de hoy: comparar contra él daría cero en todas las filas.
    """
    semanas = dict(VENTANAS_DE_COMPARACION)[ventana]
    if semanas == 0:
        return None
    anteriores = history[1:]
    if not anteriores:
        return None
    if semanas is None:
        return anteriores[-1].sync_id
    hoy = datetime.fromisoformat(history[0].captured_at)
    corte = hoy - timedelta(weeks=semanas)
    fechas = {datetime.fromisoformat(e.captured_at): e for e in anteriores}
    if min(fechas) > corte + MARGEN_DE_VENTANA:
        return None
    return fechas[cierre_mas_cercano(fechas, corte)].sync_id


class SquadQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(
        self,
        team_id: int,
        position: str | None = None,
        comparison_window: str | None = None,
    ) -> SquadResponse | None:
        team = await self._s.get(m.Team, team_id)
        if team is None:
            return None
        # Capitán y lanzador de faltas no son posiciones en cancha, pero sí
        # son decisiones comparables de la plantilla y usan el mismo motor.
        if position is not None and position not in {
            *engine_positions(),
            *engine_special_roles(),
        }:
            raise KeyError(f"posición desconocida: {position}")

        rows = await self._latest(team_id)
        history = await self._history(team_id)

        ventana = comparison_window or "change"
        if ventana not in dict(VENTANAS_DE_COMPARACION):
            raise KeyError(f"ventana de comparación desconocida: {ventana}")
        comparison_sync_id = cierre_de_la_ventana(history, ventana)
        ventanas = [
            ComparisonWindow(
                key=clave,
                available=clave == "change" or cierre_de_la_ventana(history, clave) is not None,
            )
            for clave, _ in VENTANAS_DE_COMPARACION
        ]

        baseline_at: datetime | None = None
        if comparison_sync_id is not None:
            chosen = next((item for item in history if item.sync_id == comparison_sync_id), None)
            if chosen is None:
                raise KeyError(f"snapshot {comparison_sync_id} desconocido para este equipo")
            baseline_at = datetime.fromisoformat(chosen.captured_at)
            baseline_by_player = await self._snapshots_as_of(team_id, baseline_at)
            comparison = SquadComparison(
                mode="snapshot",
                baseline_sync_id=comparison_sync_id,
                baseline_captured_at=chosen.captured_at,
            )
        else:
            baseline_by_player = {}
            comparison = SquadComparison(mode="previous_change")

        players: list[SquadPlayer] = []
        paises = (
            await self._s.execute(
                select(
                    m.WorldContext.country_id,
                    m.WorldContext.country_code,
                    m.WorldContext.ht_league_id,
                ).where(m.WorldContext.country_code != "")
            )
        ).all()
        country_codes = {
            int(country_id): str(country_code).upper() for country_id, country_code, _ in paises
        }
        zonas_del_mapa = {
            int(country_id): _region_del_mapa(str(country_code), int(league_id or 0))
            for country_id, country_code, league_id in paises
        }
        veces_en_venta = await veces_en_venta_en_el_club(self._s, [i.id for _, i in rows])
        for snap, ident in rows:
            previous = (
                (
                    baseline_by_player.get(snap.player_id)
                    or await self._primer_cierre_tras(snap, baseline_at)
                )
                if baseline_at is not None
                else await self._previous_snapshot(snap)
            )
            skills = {c: getattr(snap, c) or 0 for c in SKILL_COLS}
            # HL-020: leadership real del jugador (players.xml), no la
            # constante 0 de antes, cierra el aporte al rating de capitán.
            # specialty: 2026-08-09, pedido explícitamente, el lanzador de
            # penaltis lleva un bono si el jugador es Técnico (código 1 en
            # SPECIALTIES), así que el motor de posiciones necesita el
            # código crudo, no solo la etiqueta ya traducida de abajo.
            # 2026-08-09: "loyalty" faltaba aquí, _loyalty_bonus() en
            # position_engine.py siempre devolvía 0 para TODA la app (ningún
            # llamador la pasaba), aunque positions.yaml ya declara la
            # fidelidad como un ajuste del Manual. Bug real, corregido de
            # paso: ahora aporta a cualquier posición de campo, no solo al
            # marcaje individual que la necesita explícitamente.
            player = {
                "skills": skills,
                "form": snap.form,
                "stamina": snap.stamina,
                "experience": snap.experience,
                "leadership": snap.leadership,
                "specialty": snap.specialty,
                "loyalty": snap.loyalty,
            }
            best = best_position(player)
            valor_htms = htms.de_habilidades(
                snap.age_years,
                snap.age_days,
                **{c: skills.get(c) for c in SKILL_COLS},
            )
            here = rate(player, position) if position else None
            # 2026-08-09: SQLite puede devolver el datetime sin tzinfo aunque
            # se guardara con `.replace(tzinfo=UTC)` (mismo patrón defensivo
            # que analysis.py), sin esto, la resta con `datetime.now(UTC)`
            # lanza TypeError si el valor vuelve naive.
            last_match_is_recent = False
            if snap.last_match_played_at is not None:
                ref = (
                    snap.last_match_played_at
                    if snap.last_match_played_at.tzinfo
                    else snap.last_match_played_at.replace(tzinfo=UTC)
                )
                last_match_is_recent = datetime.now(UTC) - ref <= LAST_MATCH_RECENCY_WINDOW
            players.append(
                SquadPlayer(
                    ht_player_id=ident.ht_player_id,
                    name=f"{ident.first_name} {ident.last_name}",
                    age_years=snap.age_years,
                    age_days=snap.age_days,
                    tsi=snap.tsi,
                    form=snap.form,
                    stamina=snap.stamina,
                    experience=snap.experience,
                    salary=int(round(snap.salary / (team.currency_rate or 1.0))),
                    specialty=SPECIALTIES.get(snap.specialty, f"#{snap.specialty}"),
                    injury_level=snap.injury_level,
                    is_transfer_listed=snap.is_transfer_listed,
                    loyalty=snap.loyalty,
                    leadership=snap.leadership,
                    agreeability=snap.agreeability,
                    agreeability_label=PLAYER_AGREEABILITY.get(
                        snap.agreeability, f"#{snap.agreeability}"
                    ),
                    aggressiveness=snap.aggressiveness,
                    aggressiveness_label=PLAYER_AGGRESSIVENESS.get(
                        snap.aggressiveness, f"#{snap.aggressiveness}"
                    ),
                    honesty=snap.honesty,
                    honesty_label=PLAYER_HONESTY.get(snap.honesty, f"#{snap.honesty}"),
                    country_id=snap.country_id,
                    country_code=country_codes.get(snap.country_id),
                    map_region=zonas_del_mapa.get(snap.country_id),
                    league_goals=snap.league_goals,
                    cup_goals=snap.cup_goals,
                    friendlies_goals=snap.friendlies_goals,
                    career_goals=snap.career_goals,
                    career_hattricks=snap.career_hattricks,
                    career_assists=snap.career_assists,
                    player_trainer_skill_level=snap.player_trainer_skill_level,
                    player_trainer_type=snap.player_trainer_type,
                    mother_club_bonus=snap.mother_club_bonus,
                    mother_club_team_name=ident.mother_club_team_name,
                    native_league_name=ident.native_league_name,
                    confirmed_career_stage=ident.confirmed_career_stage,
                    confirmed_career_stage_at=(
                        ident.confirmed_career_stage_at.isoformat()
                        if ident.confirmed_career_stage_at is not None
                        else None
                    ),
                    purchase_price=(
                        int(round(ident.purchase_price / (team.currency_rate or 1.0)))
                        if ident.purchase_price is not None
                        else None
                    ),
                    purchased_at=(
                        ident.purchased_at.date().isoformat()
                        if ident.purchased_at is not None
                        else None
                    ),
                    last_match_position=(
                        match_role_short_label(
                            snap.last_match_position_code,
                            snap.last_match_behaviour_code,
                        )
                        if last_match_is_recent and snap.last_match_position_code is not None
                        else None
                    ),
                    last_match_rating=(snap.last_match_rating if last_match_is_recent else None),
                    last_match_played_minutes=(
                        snap.last_match_played_minutes if last_match_is_recent else None
                    ),
                    matches_with_club=snap.matches_current_team,
                    listings_with_club=veces_en_venta.get(ident.id, 0),
                    career_caps=snap.career_caps,
                    career_caps_u20=snap.career_caps_u20,
                    skills=skills,
                    without_field_skills=sin_habilidades_de_campo(snap.age_years, skills),
                    htms=valor_htms.ability,
                    htms28=valor_htms.potential,
                    deltas=self._deltas(snap, previous, team.currency_rate or 1.0),
                    best_position=PositionRatingDTO(
                        position=best.position,
                        label=best.label,
                        rating=best.rating,
                        confidence="config",
                    ),
                    position_rating=(
                        PositionRatingDTO(
                            position=here.position,
                            label=here.label,
                            rating=here.rating,
                            confidence="config",
                        )
                        if here
                        else None
                    ),
                )
            )

        # HL-022: si se pidió una posición, la plantilla va ordenada por ella
        if position:
            players.sort(key=lambda p: -(p.position_rating.rating if p.position_rating else 0))
        else:
            players.sort(key=lambda p: -p.tsi)

        total_tsi = sum(player.tsi for player in players)
        total_salary = sum(player.salary for player in players)
        count = len(players)
        totals = SquadTotals(
            average_age=round(
                sum(player.age_years + player.age_days / 112 for player in players) / count, 1
            )
            if count
            else 0,
            average_form=round(sum(player.form for player in players) / count, 2) if count else 0,
            average_experience=round(sum(player.experience for player in players) / count, 2)
            if count
            else 0,
            average_tsi=round(total_tsi / count) if count else 0,
            total_tsi=total_tsi,
            average_salary=round(total_salary / count) if count else 0,
            total_salary=total_salary,
        )

        return SquadResponse(
            team_id=team_id,
            team_name=team.name,
            currency=team.currency_name or "",
            position=position,
            player_count=count,
            totals=totals,
            comparison=comparison,
            comparison_windows=ventanas,
            history=history,
            players=players,
        )

    async def player_positions(self, ht_player_id: int) -> list[PositionRatingDTO] | None:
        """Las 19 variantes de un jugador, ordenadas, el panel de HC."""
        stmt = (
            select(m.PlayerSnapshot, m.Player)
            .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
            .where(m.Player.ht_player_id == ht_player_id)
            .order_by(m.PlayerSnapshot.captured_at.desc())
            .limit(1)
        )
        row = (await self._s.execute(stmt)).first()
        if row is None:
            return None
        snap = row[0]
        skills = {c: getattr(snap, c) or 0 for c in SKILL_COLS}
        player = {
            "skills": skills,
            "form": snap.form,
            "stamina": snap.stamina,
            "experience": snap.experience,
            "leadership": snap.leadership,
            "loyalty": snap.loyalty,
        }
        return [
            PositionRatingDTO(
                position=r.position, label=r.label, rating=r.rating, confidence="config"
            )
            for r in rate_all(player, include_special=True)
        ]

    async def _latest(self, team_id: int) -> list[tuple[m.PlayerSnapshot, m.Player]]:
        latest = (
            select(
                m.PlayerSnapshot.player_id.label("pid"),
                func.max(m.PlayerSnapshot.captured_at).label("mx"),
            )
            .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
            .where(m.Player.team_id == team_id, m.Player.left_team_at.is_(None))
            .group_by(m.PlayerSnapshot.player_id)
            .subquery()
        )
        stmt = (
            select(m.PlayerSnapshot, m.Player)
            .join(
                latest,
                (m.PlayerSnapshot.player_id == latest.c.pid)
                & (m.PlayerSnapshot.captured_at == latest.c.mx),
            )
            .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
        )
        return [(r[0], r[1]) for r in (await self._s.execute(stmt)).all()]

    async def _previous_snapshot(self, current: m.PlayerSnapshot) -> m.PlayerSnapshot | None:
        """El último cierre semanal anterior del jugador.

        Un diff por cada Sync aparenta precisión diaria. La tabla compara
        contra la última lectura de una semana anterior; lo intra-semanal se
        conserva en BD, pero no se presenta como una nueva tendencia.
        """
        before_week = start_of_iso_week(current.captured_at)
        anterior: m.PlayerSnapshot | None = await self._s.scalar(
            select(m.PlayerSnapshot)
            .where(
                m.PlayerSnapshot.player_id == current.player_id,
                m.PlayerSnapshot.captured_at < before_week,
            )
            .order_by(m.PlayerSnapshot.captured_at.desc(), m.PlayerSnapshot.id.desc())
            .limit(1)
        )
        return anterior

    async def _primer_cierre_tras(
        self, current: m.PlayerSnapshot, baseline_at: datetime
    ) -> m.PlayerSnapshot | None:
        """La base de quien llegó después del cierre elegido: su primera lectura.

        2026-12-01, visto por el usuario: dos jugadores nuevos subieron de
        experiencia y el +1 salía en «Último cambio» pero desaparecía en
        «Siempre». El cierre más antiguo es anterior a su llegada, no estaban
        en él, y sin base la fila se quedaba sin diferencias. Ahora se
        comparan con lo primero que se les leyó en el club: «desde que
        llegaron», que es todo lo que la ventana puede decir de ellos.

        Esa primera lectura tiene que ser de una semana anterior a la actual,
        con la misma regla de `_previous_snapshot`: un jugador que llegó esta
        misma semana no tiene todavía nada con qué compararse.
        """
        antes_de_esta_semana = start_of_iso_week(current.captured_at)
        primera: m.PlayerSnapshot | None = await self._s.scalar(
            select(m.PlayerSnapshot)
            .where(
                m.PlayerSnapshot.player_id == current.player_id,
                m.PlayerSnapshot.captured_at > baseline_at,
                m.PlayerSnapshot.captured_at < antes_de_esta_semana,
            )
            .order_by(m.PlayerSnapshot.captured_at.asc(), m.PlayerSnapshot.id.asc())
            .limit(1)
        )
        return primera

    async def _snapshots_as_of(
        self, team_id: int, captured_at: datetime
    ) -> dict[int, m.PlayerSnapshot]:
        """Último estado de cada jugador hasta un snapshot histórico elegido."""
        latest = (
            select(
                m.PlayerSnapshot.player_id.label("pid"),
                func.max(m.PlayerSnapshot.captured_at).label("mx"),
            )
            .join(m.Player, m.Player.id == m.PlayerSnapshot.player_id)
            .where(
                m.Player.team_id == team_id,
                m.PlayerSnapshot.captured_at <= captured_at,
            )
            .group_by(m.PlayerSnapshot.player_id)
            .subquery()
        )
        rows = (
            (
                await self._s.execute(
                    select(m.PlayerSnapshot).join(
                        latest,
                        (m.PlayerSnapshot.player_id == latest.c.pid)
                        & (m.PlayerSnapshot.captured_at == latest.c.mx),
                    )
                )
            )
            .scalars()
            .all()
        )
        return {row.player_id: row for row in rows}

    async def _history(self, team_id: int) -> list[SquadHistoryEntry]:
        """Snapshots de equipo disponibles para una comparación explícita.

        Sólo exponemos syncs que realmente escribieron players.xml; una fila
        de playerdetails o un sync repetido sin cambios no es un punto nuevo
        que el usuario pueda comparar.
        """
        rows = await self._s.execute(
            select(
                m.Sync.id,
                func.max(m.PlayerSnapshot.captured_at),
                func.count(m.PlayerSnapshot.id),
            )
            .join(m.PlayerSnapshot, m.PlayerSnapshot.sync_id == m.Sync.id)
            .where(m.Sync.team_id == team_id, m.Sync.kind.contains("players"))
            .group_by(m.Sync.id)
            .order_by(func.max(m.PlayerSnapshot.captured_at))
        )
        all_entries = [
            SquadHistoryEntry(
                sync_id=int(sync_id), captured_at=captured.isoformat(), snapshots=int(count)
            )
            for sync_id, captured, count in rows.all()
            if captured is not None
        ]
        weekly = latest_per_iso_week(
            all_entries, lambda entry: datetime.fromisoformat(entry.captured_at)
        )
        return list(reversed(weekly))[:20]

    @staticmethod
    def _deltas(
        current: m.PlayerSnapshot, previous: m.PlayerSnapshot | None, currency_rate: float
    ) -> dict[str, int]:
        if previous is None:
            return {}

        # TODO LO QUE LA TABLA ENSEÑA Y PUEDE CAMBIAR (2026-09-26, pedido del
        # usuario). Antes eran once campos y la tabla tiene veintiuna
        # columnas: Fidelidad se movía cada semana para todo el mundo y salía
        # sin marca, y el frontend LLEVABA TIEMPO pidiendo `deltas.loyalty`
        # contra un servidor que no lo calculaba nunca.
        #
        # El carácter, la agresividad y la honradez también se mueven en
        # Hattrick, y un gol de liga nuevo es justo la clase de noticia que se
        # viene a buscar aquí.
        fields = (
            "tsi",
            "form",
            "stamina",
            "experience",
            "loyalty",
            "leadership",
            "agreeability",
            "aggressiveness",
            "honesty",
            "league_goals",
            "cup_goals",
            "friendlies_goals",
            "career_goals",
            "career_hattricks",
            "career_assists",
            "player_trainer_skill_level",
            *SKILL_COLS,
        )
        deltas: dict[str, int] = {}
        for field in fields:
            before, after = getattr(previous, field), getattr(current, field)
            if before is None or after is None:
                continue
            delta = int(after) - int(before)
            if delta:
                deltas[field] = delta

        salary_before = int(round(previous.salary / currency_rate))
        salary_after = int(round(current.salary / currency_rate))
        if salary_after != salary_before:
            deltas["salary"] = salary_after - salary_before
        if previous.is_transfer_listed != current.is_transfer_listed:
            deltas["market"] = 1 if current.is_transfer_listed else -1
        if previous.injury_level != current.injury_level:
            deltas["injury"] = current.injury_level - previous.injury_level

        # HTMS Y HTMS28 NO SE LEEN, SE CALCULAN, así que su diferencia hay que
        # calcularla también: se vuelve a pasar la foto anterior por el mismo
        # motor. Son las dos columnas de esta tabla que no vienen de Hattrick,
        # y eran las dos que nunca decían cuánto habían cambiado, que es
        # precisamente donde más se nota (un HTMS se mueve de 200 en 200).
        antes = htms.de_habilidades(
            previous.age_years,
            previous.age_days,
            **{c: getattr(previous, c) for c in SKILL_COLS},
        )
        ahora = htms.de_habilidades(
            current.age_years,
            current.age_days,
            **{c: getattr(current, c) for c in SKILL_COLS},
        )
        if ahora.ability != antes.ability:
            deltas["htms"] = ahora.ability - antes.ability
        if ahora.potential != antes.potential:
            deltas["htms28"] = ahora.potential - antes.potential
        return deltas


def jugador_para_el_motor(snap: m.PlayerSnapshot, ident: m.Player) -> dict[str, Any]:
    """Un jugador tal como lo piden los motores de puestos y de Alineación.

    Vivía dentro de `roster()`, en la capa de la API; el Resumen del equipo
    lo necesita también (Equipo A / Equipo B) y una segunda copia acabaría
    olvidando algún campo: sin `form` o `stamina` el motor da 0 en silencio."""
    return {
        "ht_player_id": ident.ht_player_id,
        "first_name": ident.first_name,
        "last_name": ident.last_name,
        "name": f"{ident.first_name} {ident.last_name}",
        "age_years": snap.age_years,
        "age_days": snap.age_days,
        "tsi": snap.tsi,
        "form": snap.form,
        "stamina": snap.stamina,
        "experience": snap.experience,
        "salary": snap.salary,
        # HL-15x: specialty/leadership ya vienen reales de players.xml
        # antes se ponían a 0 a mano porque no se persistían todavía.
        "specialty": snap.specialty,
        "leadership": snap.leadership,
        # 2026-08-09: bug real corregido de paso, sin esto,
        # _loyalty_bonus() en position_engine.py siempre daba 0 (ningún
        # llamador pasaba "loyalty"), pese a que positions.yaml ya
        # declara la fidelidad como ajuste del Manual.
        "loyalty": snap.loyalty,
        "injury_level": snap.injury_level,
        # 3 = sancionado. `None` en las lecturas de antes de guardarlas.
        "cards": snap.cards,
        "is_transfer_listed": snap.is_transfer_listed,
        "skills": {c: getattr(snap, c) or 0 for c in SKILL_COLS},
        # Cuándo jugó por última vez. Lo usa la alerta de forma para no
        # avisar de quien no juega (ver `_quienes_juegan`).
        "last_match_played_at": snap.last_match_played_at,
    }
