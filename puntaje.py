"""Cálculo de puntos: función pura, sin base de datos, fácil de probar."""


def calcular_puntos(es_correcta: bool, ms: int, segundos: int) -> int:
    """Puntos de una respuesta.

    Correcta: entre 1000 (al instante) y 500 (justo al límite).
    Incorrecta: 0. `ms` se limita entre 0 y el tiempo de la pregunta.
    """
    if not es_correcta:
        return 0
    limite_ms = segundos * 1000
    ms = max(0, min(ms, limite_ms))
    return round(1000 * (1 - (ms / limite_ms) / 2))
