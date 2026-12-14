"""QuizVivo: app Flask. Arranque: gunicorn app:app --workers 2 --threads 4"""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()  # lee .env en local; en Render las variables ya vienen del entorno

from flask import Flask, jsonify, render_template  # noqa: E402

import db  # noqa: E402
from solo import solo  # noqa: E402


def crear_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app.teardown_appcontext(db.cerrar_bd)

    # Al arrancar: crea las tablas y carga los cuestionarios (seguro repetirlo).
    conexion = db.conectar()
    try:
        db.inicializar(conexion)
    finally:
        conexion.close()

    app.register_blueprint(solo)

    @app.get("/")
    def inicio():
        cuestionarios = db.obtener_bd().execute(
            """
            SELECT c.slug, c.titulo, c.descripcion, c.tema,
                   c.fuente_titulo, c.fuente_url, COUNT(p.id) AS num_preguntas
            FROM cuestionarios c
            LEFT JOIN preguntas p ON p.cuestionario_id = c.id
            GROUP BY c.id
            ORDER BY c.slug
            """
        ).fetchall()
        return render_template("inicio.html", cuestionarios=cuestionarios)

    @app.get("/salud")
    def salud():
        db.obtener_bd().execute("SELECT 1").fetchone()
        return jsonify(estado="ok")

    return app


app = crear_app()
