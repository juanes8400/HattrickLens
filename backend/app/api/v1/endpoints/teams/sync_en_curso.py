"""Lo que se sabe de la sincronización de cada club mientras corre, y después.

2027-01-01, reporte del usuario: «mientras la aplicación sincroniza yo debo
estar en la ventana; asegurarse de que sea posible que yo vaya a otra ventana y
nada se pierda». La tarea ya seguía viva en el servidor al irse, pero su
progreso y su resultado sólo viajaban por la petición que la lanzó: al cambiar
de pantalla, o al dormir el teléfono la pestaña, se perdían los dos, y el botón
volvía a ofrecer una segunda sincronización encima de la primera.

Ahora se apuntan aquí y quien vuelve pregunta cómo va.

Vive en memoria del proceso, como el límite de `rate_limit.py` y por lo mismo:
el despliegue es de un solo proceso. Si el servidor se reinicia, la
sincronización muere con él y aquí no queda nada, que es justo lo que la
pantalla necesita saber para decirlo.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

Estado = Literal["corriendo", "lista", "fallo"]


@dataclass
class SyncEnCurso:
    id: str = field(default_factory=lambda: uuid4().hex)
    estado: Estado = "corriendo"
    lineas: list[str] = field(default_factory=list)
    resultado: dict[str, Any] | None = None
    error: str | None = None
    termino: datetime | None = None

    async def anotar(self, mensaje: str) -> None:
        self.lineas.append(mensaje)

    def acabar(self, resultado: dict[str, Any]) -> None:
        self.estado, self.resultado, self.termino = "lista", resultado, datetime.now(UTC)

    def fallar(self, error: str) -> None:
        self.estado, self.error, self.termino = "fallo", error, datetime.now(UTC)


_por_equipo: dict[int, SyncEnCurso] = {}


def corriendo(team_id: int) -> SyncEnCurso | None:
    """La que está en marcha ahora mismo, si la hay."""
    actual = _por_equipo.get(team_id)
    return actual if actual is not None and actual.estado == "corriendo" else None


def abrir(team_id: int) -> SyncEnCurso:
    """Apunta una nueva, que sustituye a la anterior del mismo club."""
    nueva = _por_equipo[team_id] = SyncEnCurso()
    return nueva


def parte(team_id: int, desde: int = 0) -> dict[str, Any]:
    """Cómo va, con las líneas a partir de `desde`: quien pregunta cada poco no
    vuelve a bajarse las que ya tiene."""
    actual = _por_equipo.get(team_id)
    if actual is None:
        return {
            "id": None,
            "estado": "ninguna",
            "lineas": [],
            "resultado": None,
            "error": None,
            "terminadaHaceSegundos": None,
        }
    return {
        "id": actual.id,
        "estado": actual.estado,
        "lineas": actual.lineas[desde:],
        "resultado": actual.resultado,
        "error": actual.error,
        "terminadaHaceSegundos": (
            int((datetime.now(UTC) - actual.termino).total_seconds()) if actual.termino else None
        ),
    }


def reiniciar() -> None:
    """Olvida todo. Sólo para los tests."""
    _por_equipo.clear()
