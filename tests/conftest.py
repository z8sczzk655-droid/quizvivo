"""Configuración de pruebas: usan un PostgreSQL real (base quizvivo_test).

Antes de cada prueba se vacían las tablas y se vuelven a cargar los cuestionarios.
"""
import os

# Debe ir antes de importar la app: las pruebas nunca tocan la base principal.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://localhost:5432/quizvivo_test"
)
os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas")

import pytest  # noqa: E402

import db  # noqa: E402

TABLAS = "respuestas, jugadores, partidas, intentos, opciones, preguntas, cuestionarios"


@pytest.fixture
def conn():
    conexion = db.conectar()
    db.inicializar(conexion)
    conexion.execute(f"TRUNCATE {TABLAS} RESTART IDENTITY CASCADE")
    db.inicializar(conexion)
    yield conexion
    conexion.close()


@pytest.fixture
def cliente(conn):
    from app import app

    app.config["TESTING"] = True
    return app.test_client()
