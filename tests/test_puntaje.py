from puntaje import calcular_puntos


def test_respuesta_inmediata_vale_1000():
    assert calcular_puntos(True, 0, 20) == 1000


def test_respuesta_al_limite_vale_500():
    assert calcular_puntos(True, 20_000, 20) == 500


def test_respuesta_a_la_mitad_vale_750():
    assert calcular_puntos(True, 10_000, 20) == 750


def test_incorrecta_vale_0():
    assert calcular_puntos(False, 0, 20) == 0


def test_ms_fuera_de_rango_se_limita():
    assert calcular_puntos(True, -5_000, 20) == 1000
    assert calcular_puntos(True, 99_000, 20) == 500
