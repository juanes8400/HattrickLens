"""Las respuestas de la API viajan comprimidas.

2026-09-20, midiendo los tiempos de carga: el listado de partidos pesaba
314.684 bytes y salia tal cual, sin una sola cabecera de compresion. Es JSON,
o sea las mismas veinte claves repetidas setecientas veces, que es el caso en
el que comprimir gana mas.

Lo que se fija aqui es lo que se puede romper sin que nadie lo note:

  1. Que la compresion sigue puesta. Quitar el middleware no rompe ninguna
     prueba funcional, y la regresion seria invisible hasta que alguien mida.
  2. Que la sincronizacion no vuelve a contar su progreso por un flujo abierto.
"""

from __future__ import annotations

from starlette.middleware.gzip import GZipMiddleware

from app.main import app


def _capas() -> list[type]:
    return [c.cls for c in app.user_middleware]


def test_la_api_comprime_sus_respuestas() -> None:
    assert GZipMiddleware in _capas(), "se cayo la compresion de las respuestas"


def test_comprimir_va_por_fuera_de_traducir() -> None:
    """El orden importa y no es simetrico.

    `add_middleware` apila de dentro hacia fuera, asi que la compresion tiene
    que anadirse DESPUES de la traduccion para quedar por fuera y comprimir el
    texto ya traducido. Al reves, la traduccion recibiria un cuerpo binario y
    la respuesta saldria en espanol para todo el mundo.
    """
    from app.i18n.middleware import TraducirRespuestas

    capas = _capas()
    assert capas.index(GZipMiddleware) < capas.index(TraducirRespuestas), (
        "la compresion quedo por dentro de la traduccion"
    )


def test_el_progreso_de_la_sincronizacion_no_es_un_chorro() -> None:
    """Hasta el 2027-01-01 el progreso viajaba por una respuesta abierta durante
    minutos, y al salir de la pantalla se perdian las lineas y el resultado.
    Ahora se lanza y se pregunta: ninguna ruta de sincronizar debe volver a
    depender de que alguien se quede mirando."""
    import inspect

    from app.api.v1.endpoints.teams import sincronizacion

    assert "StreamingResponse(" not in inspect.getsource(sincronizacion)
