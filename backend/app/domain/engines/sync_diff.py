"""Diff de sync: qué cambió desde la última vez.

Esto es una de las cosas que Hattrick Control hace bien: después de cargar
datos, no te obliga a comparar de memoria. Este módulo recibe el estado viejo
y el nuevo, justo durante el sync, y devuelve los cambios detectados.

2026-08-15, corrección de raíz: antes esto devolvía SOLO frases ya
formateadas y el frontend volvía a sacar los números parseando el texto. Eso
se rompió de verdad al unificar el separador de miles: `Number("202.210")`
daba 202,21 y la UI mostraba un TSI de "202". Ahora cada cambio viaja como
`Change`, con los valores numéricos intactos; la frase sigue existiendo
(`summary`) porque es útil para el feed y el CSV, pero ya no es la única
fuente de la información.
"""

import re
from dataclasses import dataclass
from typing import Any

from app.domain.value_objects.formatting import thousands
from app.domain.value_objects.ht_constants import (
    CONFIDENCE,
    SKILL_LABELS,
    TEAM_SPIRIT,
    training_name,
)

ECONOMY_FIELDS: dict[str, str] = {
    "cash": "Caja",
    "supporters_popularity": "Popularidad con la afición",
    "fan_club_size": "Aficionados",
    "income_sum": "Ingresos totales",
    "costs_sum": "Gastos totales",
}
ECONOMY_MONEY_FIELDS = {"cash", "income_sum", "costs_sum"}


@dataclass(frozen=True)
class Change:
    """Un cambio detectado, con el dato crudo Y la frase.

    `summary` la arma quien construye el Change, porque cada tipo de cambio
    tiene su propia redacción ("subió de 10 a 11", "se vendió por X", "TSI
    A -> B") y no vale la pena forzarlas todas a una plantilla común.

    `kind` le dice al frontend CÓMO pintar el par before/after:
      - "count"  → número pelado (TSI, socios, minutos)
      - "money"  → número + moneda
      - "skill"  → nivel 0-20 de habilidad
      - "level"  → nivel con nombre propio (espíritu, confianza, lesión):
                   `before_label`/`after_label` traen el texto
      - "event"  → no hay par numérico (llegó, se vendió, se lesionó)
    """

    category: str
    summary: str
    metric: str = ""
    label: str = ""
    subject: str = ""
    before: float | None = None
    after: float | None = None
    before_label: str | None = None
    after_label: str | None = None
    kind: str = "event"
    good: bool | None = None
    currency: str = ""
    #: A qué jugador se refiere, cuando se refiere a uno. Se guarda para poder
    #: ENGANCHAR el cambio con lo que se sabe de él en otra parte --el saldo de
    #: una venta, por ejemplo-- sin tener que casar por nombre, que se repite y
    #: cambia. `None` en todo lo que no sea de un jugador concreto.
    ht_player_id: int | None = None

    def detail(self) -> dict[str, Any]:
        """Payload que se guarda como JSON junto a la frase. Se omiten las
        claves vacías para no llenar la DB de nulos."""
        raw: dict[str, Any] = {
            "metric": self.metric,
            "label": self.label,
            "subject": self.subject,
            "before": self.before,
            "after": self.after,
            "beforeLabel": self.before_label,
            "afterLabel": self.after_label,
            "kind": self.kind,
            "good": self.good,
            "currency": self.currency,
            "htPlayerId": self.ht_player_id,
        }
        return {k: v for k, v in raw.items() if v not in (None, "")}


PLAYER_LEVEL_FIELDS: dict[str, str] = {
    "form": "Forma",
    "stamina": "Resistencia",
    "experience": "Experiencia",
    # Pedido explícito 2026-08-14: de los campos de carácter, estos dos son
    # los que de verdad cambian con el tiempo (fidelidad sube con la
    # antigüedad, liderazgo con el entrenamiento correspondiente), a
    # diferencia de sociabilidad/agresividad/honestidad, que Hattrick trata
    # como rasgos fijos del jugador.
    "loyalty": "Fidelidad",
    "leadership": "Liderazgo",
}


def diff_player_skills(
    old: dict[str, Any] | None,
    new: dict[str, Any],
    player_name: str,
    currency_rate: float = 1.0,
    currency: str = "",
) -> list[Change]:
    """Detecta cambios relevantes de jugador.

    `old is None` significa primera vez que vemos al jugador: se anuncia como
    alta de plantilla, no como una lista enorme de "subidas" desde cero.

    `currency_rate` y `currency` son para el salario, y sólo para él. El
    salario llega en la moneda base de Hattrick y hay que dividirlo por la
    tasa del país para leerlo en la del club --en Colombia la tasa es 10, así
    que sin dividir el número sale diez veces más grande--. Todas las demás
    pantallas ya dividían; ésta no, y como la frase se congela en la fila del
    cambio, el error quedaba escrito para siempre (2026-09-01).

    El TSI NO se convierte: es un índice, no dinero.
    """

    def _dinero(v: int) -> int:
        return int(round(v / currency_rate)) if currency_rate else v

    def _player(summary: str, **kw: Any) -> Change:
        return Change(category="jugadores", summary=summary, subject=player_name, **kw)

    if old is None:
        # Una sola redacción del alta, en `diff_player_arrival`. Aquí se llega
        # sin precio ni origen --quien llama desde el sync ya no pasa por este
        # camino, justamente porque el precio no se conoce todavía-- pero el
        # sueldo sí está a mano y vale la pena decirlo (2026-09-20).
        sueldo = new.get("salary")
        return [
            diff_player_arrival(
                player_name,
                salary=_dinero(sueldo) if sueldo else None,
                currency=currency,
                ht_player_id=new.get("ht_player_id"),
            )
        ]

    changes: list[Change] = []
    old_skills = old.get("skills", {}) or {}
    new_skills = new.get("skills", {}) or {}
    for skill, label in SKILL_LABELS.items():
        o, n = old_skills.get(skill), new_skills.get(skill)
        if o is not None and n is not None and o != n:
            verb = "subió" if n > o else "bajó"
            changes.append(
                _player(
                    f"{player_name}: {label} {verb} de {o} a {n}",
                    metric=skill,
                    label=label,
                    before=o,
                    after=n,
                    kind="skill",
                    good=n > o,
                )
            )

    if old.get("tsi") != new.get("tsi"):
        before, after = old.get("tsi", 0), new.get("tsi", 0)
        changes.append(
            _player(
                f"{player_name}: TSI {thousands(before)} -> {thousands(after)}",
                metric="tsi",
                label="TSI",
                before=before,
                after=after,
                kind="count",
                good=after > before,
            )
        )

    if old.get("salary") != new.get("salary"):
        before = _dinero(old.get("salary", 0))
        after = _dinero(new.get("salary", 0))
        changes.append(
            _player(
                # La moneda va en la frase, y no es adorno: es lo que
                # distingue una fila escrita ya convertida de las viejas, que
                # salían sin ella y con el número crudo.
                (
                    f"{player_name}: Salario {thousands(before)} -> {thousands(after)} {currency}"
                ).rstrip(),
                # Un salario que sube es un gasto que sube: no se marca como bueno.
                metric="salary",
                label="Salario",
                before=before,
                after=after,
                kind="money",
                currency=currency,
            )
        )

    for field_name, label in PLAYER_LEVEL_FIELDS.items():
        if old.get(field_name) != new.get(field_name):
            before, after = old.get(field_name, 0), new.get(field_name, 0)
            changes.append(
                _player(
                    f"{player_name}: {label} {before} -> {after}",
                    metric=field_name,
                    label=label,
                    before=before,
                    after=after,
                    kind="skill",
                    good=after > before,
                )
            )

    old_injury, new_injury = old.get("injury_level", -1), new.get("injury_level", -1)
    if old_injury != new_injury:
        if new_injury == -1:
            summary, good = f"{player_name}: se recuperó de la lesión", True
        elif old_injury == -1:
            summary, good = f"{player_name}: se lesionó", False
        else:
            summary = f"{player_name}: lesión de nivel {old_injury} a {new_injury}"
            good = new_injury < old_injury
        changes.append(
            _player(
                summary,
                metric="injury",
                label="Lesión",
                before=old_injury,
                after=new_injury,
                kind="level",
                good=good,
            )
        )

    if old.get("is_transfer_listed") != new.get("is_transfer_listed"):
        listed = new.get("is_transfer_listed")
        changes.append(
            _player(
                f"{player_name}: {'puesto en' if listed else 'retirado del'} mercado",
                metric="market",
                label="Mercado",
                kind="event",
                after_label="Puesto en venta" if listed else "Retirado del mercado",
            )
        )

    return changes


def diff_rival_purchase(
    team_name: str,
    player_name: str,
    tsi: int,
    price: int,
    competition: str,
    best_rating: float | None = None,
    currency: str = "",
) -> Change:
    """Un club al que te vas a enfrentar ha fichado, 2026-08-19.

    No es un cambio TUYO, y por eso no vive con los de plantilla: es
    información de la competencia. Lo que importa es a qué nivel compran los
    que tienes enfrente, así que la frase lleva el TSI del fichaje y, si ya ha
    jugado, su mejor nota de los últimos partidos de ese club.

    `best_rating` es `None` cuando el jugador todavía no ha aparecido en
    ninguno: un fichaje de ayer no tiene notas, y fingir un 0 lo haría parecer
    malo en vez de nuevo.
    """
    nota = (
        f", mejor nota reciente {best_rating:.2f}".replace(".", ",")
        if best_rating is not None
        else ", todavía sin jugar"
    )
    return Change(
        category="rivales",
        summary=(
            f"{team_name} ({competition}) fichó a {player_name}: "
            f"TSI {thousands(tsi)}, {thousands(price)} {currency}".strip()
            + nota
        ),
        metric="rival_purchase",
        label="Fichaje rival",
        subject=team_name,
        kind="event",
    )


def diff_player_arrival(
    player_name: str,
    salary: int | None = None,
    purchase_price: int | None = None,
    from_academy: bool = False,
    currency: str = "",
    ht_player_id: int | None = None,
) -> Change:
    """Un alta de plantilla, contada con lo que costó y lo que cuesta.

    2026-09-20, pedido explícitamente: «la llegada de un jugador al equipo
    senior debe reportarse con precio de compra (o salida de la academia o
    juveniles) y salario al llegar». Antes era una línea sin cifras --«se unió
    a la plantilla»-- que obligaba a irse a otra pantalla a mirar las dos
    cosas que de verdad se quieren saber de un fichaje.

    Las tres piezas son independientes y cualquiera puede faltar:

    - El PRECIO sólo existe si el libro de transferencias trae la compra. Un
      canterano no tiene precio, y de un fichaje recién cerrado el libro puede
      llegar en la sincronización siguiente. Se calla, no se inventa un cero.
    - `from_academy` es el otro origen posible, y es exclusivo con el precio.
    - El SUELDO viene de la propia ficha, así que casi siempre está. Llega ya
      convertido a la moneda del club, como en el resto de este módulo: aquí
      no se conoce la tasa.

    `after` se reserva para el precio, que es el par numérico que el frontend
    sabe pintar; el sueldo viaja aparte en el detalle para no competir con él.
    """
    # Las seis frases van ENTERAS y no montadas por trozos. Montarlas dejaria
    # el texto sin traducir: el traductor del servidor casa la frase completa
    # contra sus plantillas, y una frase pegada a mano no coincide con
    # ninguna. Son seis porque cada dato puede faltar por su cuenta.
    precio = f"{thousands(purchase_price)} {currency}".strip() if purchase_price else ""
    sueldo = f"{thousands(salary)} {currency}".strip() if salary else ""
    if precio and sueldo:
        frase = f"{player_name} se unió a la plantilla: comprado por {precio}, sueldo {sueldo}"
    elif precio:
        frase = f"{player_name} se unió a la plantilla: comprado por {precio}"
    elif from_academy and sueldo:
        frase = f"{player_name} se unió a la plantilla: sube de la cantera, sueldo {sueldo}"
    elif from_academy:
        frase = f"{player_name} se unió a la plantilla: sube de la cantera"
    elif sueldo:
        frase = f"{player_name} se unió a la plantilla: sueldo {sueldo}"
    else:
        frase = f"{player_name} se unió a la plantilla"
    return Change(
        category="jugadores",
        subject=player_name,
        # Sigue siendo `arrival`: lo que cambia es lo que la frase cuenta, no
        # qué clase de suceso es, y hay historial guardado con esta métrica.
        metric="arrival",
        label="Alta",
        kind="money" if purchase_price else "event",
        after=purchase_price or None,
        currency=currency if purchase_price else "",
        ht_player_id=ht_player_id,
        summary=frase,
    )


def diff_youth_arrival(player_name: str, age_years: int | None = None) -> Change:
    """Un canterano nuevo en la academia (2026-12-12, pedido del usuario: «si
    un juvenil llega, eso vale la pena ponerlo en Cambios»).

    La edad va en la frase porque es lo primero que se mira de un juvenil:
    cuánto tiempo queda para entrenarlo. Las dos frases van enteras, como en
    el alta de la plantilla, para que el traductor del servidor las case.
    """
    frase = (
        f"{player_name} llegó a la cantera con {age_years} años"
        if age_years
        else f"{player_name} llegó a la cantera"
    )
    return Change(
        category="juveniles",
        subject=player_name,
        metric="youth_arrival",
        label="Llegada",
        kind="event",
        good=True,
        summary=frase,
    )


def diff_player_departure(
    player_name: str,
    sale_price: int | None,
    currency: str = "",
    ht_player_id: int | None = None,
) -> Change:
    """2026-08-12, pedido explícito: un jugador que sale de la plantilla
    (`mark_departed`) no pasaba por `diff_player_skills`, esa función sólo
    compara jugadores que SÍ vienen en el roster nuevo, así que una venta
    real quedaba invisible en "Qué cambió" pese a estar bien guardada en
    `Player.sale_price`/`sold_at`. `sale_price` ya debe venir convertido a
    moneda local (ver `conv()` en player_balance.py), este módulo no conoce
    la tasa de cambio.

    2026-08-12, corrección pedida explícitamente: NO se anuncia ganancia/
    pérdida aquí. Un delta precio_venta − precio_compra es una cifra sin la
    comisión del agente ni el bono de TSI que sí aplica "Transferencias"
    (`player_balance.py`), mostrarlo aquí como si fuera el resultado real
    de la venta es engañoso. El precio de venta solo."""
    if not sale_price:
        return Change(
            category="jugadores",
            subject=player_name,
            metric="departure",
            label="Baja",
            kind="event",
            ht_player_id=ht_player_id,
            summary=f"{player_name} salió de la plantilla",
        )
    return Change(
        category="jugadores",
        subject=player_name,
        metric="sale",
        label="Venta",
        kind="money",
        after=sale_price,
        currency=currency,
        ht_player_id=ht_player_id,
        summary=f"{player_name} se vendió por {thousands(sale_price)} {currency}".strip(),
    )


def diff_previous_club_bonus(
    player_name: str,
    resale_price: int,
    amount: int,
    games: int,
    pct: float,
    currency: str = "",
    pct_formacion: float = 0.0,
) -> Change:
    """Alguien revendio a un ex-jugador nuestro y Hattrick nos paga un %.

    2026-08-25, pedido explicitamente: la herramienta encontraba la comision,
    la calculaba al peso y la guardaba SIN DECIR NADA. Era dinero del usuario
    apareciendo en silencio.

    Los dos numeros van juntos a proposito: el precio de la reventa explica de
    donde sale la cifra, y los partidos jugados con nosotros explican por que
    el porcentaje es ese y no otro.

    `pct` es el total; `pct_formacion`, la parte que viene de haberlo formado.
    """
    anterior = pct - pct_formacion
    reventa, nuestro = thousands(resale_price), thousands(amount)
    # `:g` y no `:.0%`: la tabla tiene 0,25 % y 2,5 %, que se leian 0% y 2%.
    de_formacion, de_anterior = f"{pct_formacion * 100:g}%", f"{anterior * 100:g}%"
    # Una frase entera por caso: el traductor reconoce plantillas completas.
    if not pct_formacion:
        summary = (
            f"{player_name} fue revendido por {reventa} {currency}"
            f": te tocan {nuestro} {currency}"
            f" ({de_anterior} por {games} partidos con nosotros)"
        )
    elif anterior > 1e-9:
        summary = (
            f"{player_name} fue revendido por {reventa} {currency}"
            f": te tocan {nuestro} {currency}"
            f" ({de_formacion} por derechos de formación"
            f" y {de_anterior} por {games} partidos con nosotros)"
        )
    else:
        summary = (
            f"{player_name} fue revendido por {reventa} {currency}"
            f": te tocan {nuestro} {currency}"
            f" ({de_formacion} por derechos de formación)"
        )
    return Change(
        category="transferencias",
        subject=player_name,
        metric="previous_club_bonus",
        label="Comision de club anterior",
        kind="money",
        after=amount,
        currency=currency,
        summary=summary.replace("  ", " ").strip(),
    )


#: Como se lee cada motivo de cierre en una frase.
MOTIVOS_DE_CIERRE: dict[str, tuple[str, str]] = {
    "entrenador": ("entrenador", "entrenadores"),
    "despedido": ("despedido", "despedidos"),
    "revendido": ("revendido", "revendidos"),
    "sin_comprador": ("sin comprador", "sin comprador"),
}


def diff_expedientes_cerrados(conteo: dict[str, int]) -> Change | None:
    """Cuantos ex-jugadores dejaron de poder darnos dinero, y por que.

    2026-08-25, pedido explicitamente: en "Cambios", TODOS JUNTOS. Un barrido
    completo cierra decenas --en la cuenta real hay 113 revendidos, 87
    despedidos y 41 sin comprador-- y anunciarlos uno a uno enterraria bajo
    doscientas lineas lo que si importa, que es una comision de verdad.

    El detalle de quien fue cual va en el progreso, que es efimero y ahi no
    estorba.
    """
    total = sum(conteo.values())
    if total == 0:
        return None
    partes = []
    for motivo, cuantos in sorted(conteo.items(), key=lambda x: (-x[1], x[0])):
        singular, plural = MOTIVOS_DE_CIERRE.get(motivo, (motivo, motivo))
        partes.append(f"{cuantos} {singular if cuantos == 1 else plural}")
    return Change(
        category="transferencias",
        subject="Vigilancia de comisiones",
        metric="expedientes_cerrados",
        label="Expedientes cerrados",
        kind="count",
        after=total,
        # DOS FRASES ENTERAS, no una con la «s» del plural metida en un hueco
        # (2026-09-20). El traductor rellena los huecos POR POSICIÓN, así que
        # una plantilla con «expediente{}» acababa dando «3 cases closeds» en
        # inglés: el plural del español no cae en el mismo sitio que el del
        # inglés. Con la frase entera cada idioma la escribe a su manera.
        summary=(
            f"{total} expedientes cerrados: {', '.join(partes)}"
            if total != 1
            else f"{total} expediente cerrado: {', '.join(partes)}"
        ),
    )


def diff_economy(
    old: dict[str, Any] | None, new: dict[str, Any], currency: str = "", rate: float = 1.0
) -> list[Change]:
    """`rate`: CHPP devuelve los montos de economy.xml en la moneda base del
    juego (SEK), no en la local del equipo, corrección 2026-08-05, bug real
    encontrado en vivo: este mensaje mostraba el número crudo en SEK con la
    etiqueta de la moneda LOCAL (p. ej. "10,000 US$" cuando el cambio real,
    dividido por la tasa de Colombia = 10, era 1,000 US$). Mismo criterio
    de conversión que `conv()` en player_balance.py."""
    if old is None:
        return []
    changes: list[Change] = []
    for field_name, label in ECONOMY_FIELDS.items():
        o, n = old.get(field_name), new.get(field_name)
        if o is None or n is None or o == n:
            continue
        # La popularidad con la afición es un NIVEL, como el Espíritu: un -1
        # es "ahora mismo no se sabe", no un desplome. Anunciarlo llenaría
        # Cambios de subidas y bajadas que nunca ocurrieron.
        if field_name == "supporters_popularity" and (o < 0 or n < 0):
            continue
        if field_name in ECONOMY_MONEY_FIELDS:
            o_conv, n_conv = round(o / rate), round(n / rate)
            if o_conv == n_conv:
                continue  # el cambio crudo en SEK no llega a mover la moneda local
            changes.append(
                Change(
                    category="economía",
                    metric=field_name,
                    label=label,
                    before=o_conv,
                    after=n_conv,
                    kind="money",
                    currency=currency,
                    # "Gastos totales sube" no es bueno; "Caja sube" sí. Los gastos
                    # son el único campo monetario donde más es peor.
                    good=(n_conv < o_conv) if field_name == "costs_sum" else (n_conv > o_conv),
                    summary=(
                        f"{label}: {thousands(o_conv)} -> {thousands(n_conv)} {currency}".strip()
                    ),
                )
            )
        else:
            changes.append(
                Change(
                    category="economía",
                    metric=field_name,
                    label=label,
                    before=o,
                    after=n,
                    kind="count",
                    good=n > o,
                    summary=f"{label}: {o} -> {n}",
                )
            )
    return changes


def diff_training(old: dict[str, Any] | None, new: dict[str, Any]) -> list[Change]:
    if old is None:
        return []
    changes: list[Change] = []
    if old.get("training_type") != new.get("training_type"):
        before, after = old.get("training_type"), new.get("training_type")
        changes.append(
            Change(
                category="entrenamiento",
                metric="training_type",
                label="Tipo",
                before=before,
                after=after,
                # Un código de Hattrick, no una cantidad: «event», para que nadie
                # lo pinte como un número que sube o baja (2026-12-04).
                kind="event",
                # Con su nombre, no con el número: "tipo 10 -> 2" no lo entiende
                # nadie, y este aviso existe justo para leerse de un vistazo.
                before_label=training_name(before) if before is not None else None,
                after_label=training_name(after) if after is not None else None,
                summary=(
                    f"Entrenamiento: {training_name(before) if before is not None else '?'}"
                    f" -> {training_name(after) if after is not None else '?'}"
                ),
            )
        )
    if old.get("training_level") != new.get("training_level"):
        before, after = old.get("training_level"), new.get("training_level")
        changes.append(
            Change(
                category="entrenamiento",
                metric="training_level",
                label="Nivel de entrenamiento",
                before=before,
                after=after,
                kind="count",
                summary=f"Nivel de entrenamiento: {before} -> {after}",
            )
        )
    old_trainer, new_trainer = old.get("trainer_name", ""), new.get("trainer_name", "")
    if old_trainer != new_trainer and new_trainer:
        changes.append(
            Change(
                category="entrenamiento",
                metric="trainer",
                label="Entrenador",
                kind="event",
                after_label=new_trainer,
                summary=f"Nuevo entrenador: {new_trainer}",
            )
        )

    # -1 es un placeholder temporal de training.xml durante partidos; None es
    # la ausencia honesta usada al persistir si aún no existe una lectura
    # previa. Ninguno de los dos puede convertirse en un cambio psicológico.
    def nivel_real(value: Any) -> bool:
        return isinstance(value, int) and value >= 0

    if (
        nivel_real(old.get("morale"))
        and nivel_real(new.get("morale"))
        and old.get("morale") != new.get("morale")
    ):
        before, after = old["morale"], new["morale"]
        changes.append(
            Change(
                category="entrenamiento",
                metric="morale",
                label="Espíritu del equipo",
                before=before,
                after=after,
                kind="level",
                good=after > before,
                before_label=str(TEAM_SPIRIT.get(before, before)),
                after_label=str(TEAM_SPIRIT.get(after, after)),
                summary=(
                    f"Espíritu del equipo: {TEAM_SPIRIT.get(before, before)} -> "
                    f"{TEAM_SPIRIT.get(after, after)}"
                ),
            )
        )
    if (
        nivel_real(old.get("self_confidence"))
        and nivel_real(new.get("self_confidence"))
        and old.get("self_confidence") != new.get("self_confidence")
    ):
        before = old["self_confidence"]
        after = new["self_confidence"]
        changes.append(
            Change(
                category="entrenamiento",
                metric="self_confidence",
                label="Confianza",
                before=before,
                after=after,
                kind="level",
                good=after > before,
                before_label=str(CONFIDENCE.get(before, before)),
                after_label=str(CONFIDENCE.get(after, after)),
                summary=(
                    f"Confianza: {CONFIDENCE.get(before, before)} -> {CONFIDENCE.get(after, after)}"
                ),
            )
        )
    return changes


def diff_standing(old_position: int | None, new_position: int, team_name: str) -> Change | None:
    if old_position is None or old_position == new_position:
        return None
    subio = new_position < old_position
    # El verbo va DENTRO del literal y no en un hueco. Con «{} {} de la
    # posición {} a la {}» los dos primeros huecos quedan pegados, y el primero
    # es perezoso: con «Pulgas Arrechas subió» el segundo se quedaba «Arrechas
    # subió», que no está en ningún diccionario, así que en alemán salía «Pulgas
    # Arrechas subió von Platz 3 auf 1». Con un nombre de UNA palabra funcionaba,
    # que es por lo que no se vio antes.
    summary = (
        f"{team_name} subió de la posición {old_position} a la {new_position}"
        if subio
        else f"{team_name} bajó de la posición {old_position} a la {new_position}"
    )
    return Change(
        category="liga",
        metric="position",
        label="Posición",
        subject=team_name,
        before=old_position,
        after=new_position,
        kind="count",
        # En una tabla, bajar de número es mejorar.
        good=subio,
        summary=summary,
    )


@dataclass(frozen=True)
class MatchState:
    status: str
    home_goals: int
    away_goals: int


def diff_match(
    before: MatchState | None, after: MatchState, is_home: bool, opponent: str
) -> Change | None:
    """Anuncia solo resultados nuevos; no repite partidos ya conocidos."""
    if before is None or after.status != "FINISHED":
        return None
    if before.status == "FINISHED" and (
        before.home_goals == after.home_goals and before.away_goals == after.away_goals
    ):
        return None

    own_goals = after.home_goals if is_home else after.away_goals
    rival_goals = after.away_goals if is_home else after.home_goals
    if own_goals > rival_goals:
        verdict, good = "Ganaste", True
    elif own_goals < rival_goals:
        verdict, good = "Perdiste", False
    else:
        verdict, good = "Empataste", None
    return Change(
        category="partidos",
        metric="result",
        label="Resultado",
        subject=opponent,
        before=own_goals,
        after=rival_goals,
        kind="event",
        good=good,
        after_label=f"{verdict} {own_goals}-{rival_goals}",
        summary=f"{verdict} {own_goals}-{rival_goals} vs {opponent}",
    )


# ── Filas viejas: el número, sacado del español antes de traducir ───────────
# 2026-09-29, revisión de la PR del alemán. Las filas de `sync_changes`
# anteriores al 2026-08-15 no tienen `detail`, así que el frontend les saca los
# números de la FRASE con una regex de compatibilidad. El problema: la frase le
# llega ya TRADUCIDA, y esa regex sólo conoce el español y el inglés. Con la
# app en italiano --desde que entró-- o en alemán, «Pases subió de 12 a 13» le
# llegaba como «Passspiel ist von 12 auf 13 gestiegen» y no encajaba: la fila
# perdía el par formateado, la flecha, el color y el signo.
#
# La salida no es enseñarle más idiomas a esa regex, que sería empezar de nuevo
# con cada idioma que entre. Es leer la frase AQUÍ, donde todavía está en
# español, y mandar el mismo `detail` que mandan las filas nuevas. Así el
# frontend nunca tiene que entender un idioma.
#
# Sólo estas dos formas. Las demás («TSI 198.930 -> 202.210») llevan la flecha
# y los dígitos, que no se traducen, así que el frontend las sigue leyendo bien
# en cualquier idioma y no hace falta tocarlas.
_VIEJO_HABILIDAD = re.compile(
    r"^(?P<label>.+?)\s+(?P<verbo>subió|bajó)\s+de\s+(?P<antes>-?\d+)\s+a\s+(?P<despues>-?\d+)$"
)
_VIEJO_LESION = re.compile(
    r"^lesión de nivel\s+(?P<antes>-?\d+)\s+a\s+(?P<despues>-?\d+)$", re.IGNORECASE
)

#: El nombre español de cada habilidad, de vuelta a su clave. Las filas nuevas
#: guardan `metric` («passing»); las viejas sólo tienen la etiqueta.
_CLAVE_DE_ETIQUETA = {etiqueta: clave for clave, etiqueta in SKILL_LABELS.items()}


def detalle_de_resumen_viejo(summary: str) -> dict[str, Any] | None:
    """El `detail` de una fila que no lo tiene, leído de su frase española.

    `None` cuando la frase no es de las dos formas que lo necesitan: quien
    llama deja entonces `detail` en `None`, como hasta ahora.
    """
    sujeto, _, resto = summary.partition(": ")
    if not resto:
        return None
    resto = resto.strip()

    encaje = _VIEJO_HABILIDAD.match(resto)
    if encaje:
        antes, despues = int(encaje["antes"]), int(encaje["despues"])
        etiqueta = encaje["label"].strip()
        return Change(
            category="jugadores",
            summary=summary,
            metric=_CLAVE_DE_ETIQUETA.get(etiqueta, ""),
            label=etiqueta,
            subject=sujeto,
            before=antes,
            after=despues,
            kind="skill",
            # Del verbo y no de comparar los números: el propio verbo es lo que
            # dijo el sync de aquel día.
            good=encaje["verbo"] == "subió",
        ).detail()

    encaje = _VIEJO_LESION.match(resto)
    if encaje:
        antes, despues = int(encaje["antes"]), int(encaje["despues"])
        return Change(
            category="jugadores",
            summary=summary,
            metric="injury",
            label="Lesión",
            subject=sujeto,
            before=antes,
            after=despues,
            kind="level",
            # Bajar de nivel de lesión es mejorar.
            good=despues < antes,
        ).detail()

    return None
