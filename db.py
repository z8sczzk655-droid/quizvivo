"""Conexión a PostgreSQL y carga de los cuestionarios precargados.

La conexión sale solo de la variable de entorno DATABASE_URL.
Todo el SQL está escrito a mano (sin ORM).
"""
import json
import os
from pathlib import Path

import psycopg
from flask import g
from psycopg.rows import dict_row

RAIZ = Path(__file__).parent
ESQUEMA = RAIZ / "schema.sql"
CARPETA_CUESTIONARIOS = RAIZ / "cuestionarios"

# Número cualquiera para el candado de Postgres: evita que dos procesos de
# gunicorn creen las tablas o carguen cuestionarios al mismo tiempo.
CANDADO_INICIO = 424242


def conectar():
    """Abre una conexión nueva. Cada fila se regresa como diccionario."""
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        autocommit=True,
        row_factory=dict_row,
        prepare_threshold=None,  # compatible con el pooler de Neon
        connect_timeout=10,
    )


def obtener_bd():
    """Una conexión por petición HTTP, guardada en `g` de Flask."""
    if "bd" not in g:
        g.bd = conectar()
    return g.bd


def cerrar_bd(_error=None):
    bd = g.pop("bd", None)
    if bd is not None:
        bd.close()


def cargar_cuestionarios(conn):
    """Carga cada cuestionarios/*.json. Si el slug ya existe, no lo toca.

    Regresa cuántos cuestionarios nuevos se insertaron.
    """
    nuevos = 0
    for archivo in sorted(CARPETA_CUESTIONARIOS.glob("*.json")):
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        fuente = datos.get("fuente") or {}
        fila = conn.execute(
            """
            INSERT INTO cuestionarios (slug, titulo, descripcion, tema, fuente_titulo, fuente_url)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (slug) DO NOTHING
            RETURNING id
            """,
            (
                datos["slug"],
                datos["titulo"],
                datos["descripcion"],
                datos["tema"],
                fuente.get("titulo"),
                fuente.get("url"),
            ),
        ).fetchone()
        if fila is None:
            continue  # ya existía: no lo tocamos
        nuevos += 1
        for orden, pregunta in enumerate(datos["preguntas"], start=1):
            pregunta_id = conn.execute(
                """
                INSERT INTO preguntas (cuestionario_id, orden, texto, segundos, explicacion)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    fila["id"],
                    orden,
                    pregunta["texto"],
                    pregunta.get("segundos", 20),
                    pregunta["explicacion"],
                ),
            ).fetchone()["id"]
            for indice, texto in enumerate(pregunta["opciones"]):
                conn.execute(
                    """
                    INSERT INTO opciones (pregunta_id, orden, texto, es_correcta)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (pregunta_id, indice + 1, texto, indice == pregunta["correcta"]),
                )
    return nuevos


def inicializar(conn):
    """Crea las tablas y carga los cuestionarios, todo en una transacción."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (CANDADO_INICIO,))
        conn.execute(ESQUEMA.read_text(encoding="utf-8"))
        return cargar_cuestionarios(conn)
