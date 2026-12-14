"""Modo solo: un jugador contesta un cuestionario a su ritmo.

El servidor mide el tiempo: guarda `pregunta_inicio` al mostrar la pregunta
y calcula `ms = NOW() - pregunta_inicio` al responder.
"""
import secrets

from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for

from db import obtener_bd
from puntaje import calcular_puntos

solo = Blueprint("solo", __name__)

LETRAS = "ABCD"
GRACIA_MS = 1000  # se acepta 1 segundo extra por la latencia


def _cuestionario_por_slug(slug):
    fila = obtener_bd().execute(
        "SELECT id, slug, titulo FROM cuestionarios WHERE slug = %s", (slug,)
    ).fetchone()
    if fila is None:
        abort(404)
    return fila


@solo.get("/solo/<slug>")
def pedir_apodo(slug):
    return render_template("solo_apodo.html", cuestionario=_cuestionario_por_slug(slug))


@solo.post("/solo/<slug>")
def crear_intento(slug):
    cuestionario = _cuestionario_por_slug(slug)
    apodo = request.form.get("apodo", "").strip()[:20]
    if not apodo:
        return render_template(
            "solo_apodo.html", cuestionario=cuestionario, error="Escribe un apodo."
        ), 400
    token = secrets.token_urlsafe(16)
    obtener_bd().execute(
        "INSERT INTO intentos (token, cuestionario_id, apodo) VALUES (%s, %s, %s)",
        (token, cuestionario["id"], apodo),
    )
    return redirect(url_for("solo.ver_pregunta", token=token))


@solo.get("/solo/i/<token>")
def ver_pregunta(token):
    bd = obtener_bd()
    # Marca la hora de inicio solo la primera vez (recargar no reinicia el reloj).
    bd.execute(
        """
        UPDATE intentos SET pregunta_inicio = NOW()
        WHERE token = %s AND NOT terminado AND pregunta_inicio IS NULL
        """,
        (token,),
    )
    intento = bd.execute(
        """
        SELECT i.terminado, i.pregunta_actual, i.puntos, c.titulo,
               p.id AS pregunta_id, p.texto, p.segundos,
               GREATEST(0, p.segundos * 1000
                        - EXTRACT(EPOCH FROM (NOW() - i.pregunta_inicio)) * 1000)::int
                   AS restante_ms,
               (SELECT COUNT(*) FROM preguntas WHERE cuestionario_id = i.cuestionario_id)
                   AS total
        FROM intentos i
        JOIN cuestionarios c ON c.id = i.cuestionario_id
        LEFT JOIN preguntas p
               ON p.cuestionario_id = i.cuestionario_id AND p.orden = i.pregunta_actual
        WHERE i.token = %s
        """,
        (token,),
    ).fetchone()
    if intento is None:
        abort(404)
    if intento["terminado"]:
        return redirect(url_for("solo.ver_final", token=token))
    # Nunca se manda cuál opción es la correcta.
    opciones = bd.execute(
        "SELECT id, texto FROM opciones WHERE pregunta_id = %s ORDER BY orden",
        (intento["pregunta_id"],),
    ).fetchall()
    return render_template(
        "pregunta.html", token=token, intento=intento, opciones=zip(LETRAS, opciones)
    )


@solo.post("/solo/i/<token>/responder")
def responder(token):
    datos = request.get_json(silent=True) or {}
    opcion_id = datos.get("opcion_id")  # None = se acabó el tiempo
    bd = obtener_bd()
    actual = bd.execute(
        """
        SELECT i.pregunta_actual, i.pregunta_inicio,
               (EXTRACT(EPOCH FROM (NOW() - i.pregunta_inicio)) * 1000)::int AS ms,
               p.id AS pregunta_id, p.segundos, p.explicacion,
               (SELECT COUNT(*) FROM preguntas WHERE cuestionario_id = i.cuestionario_id)
                   AS total
        FROM intentos i
        JOIN preguntas p
          ON p.cuestionario_id = i.cuestionario_id AND p.orden = i.pregunta_actual
        WHERE i.token = %s AND NOT i.terminado
        """,
        (token,),
    ).fetchone()
    if actual is None:
        abort(404)
    if actual["pregunta_inicio"] is None:
        return jsonify(error="Esta pregunta ya fue respondida."), 409

    es_correcta = False
    if opcion_id is not None:
        opcion = bd.execute(
            "SELECT es_correcta FROM opciones WHERE id = %s AND pregunta_id = %s",
            (opcion_id, actual["pregunta_id"]),
        ).fetchone()
        if opcion is None:
            return jsonify(error="Esa opción no es de esta pregunta."), 400
        es_correcta = opcion["es_correcta"]

    ms = actual["ms"]
    if ms > actual["segundos"] * 1000 + GRACIA_MS:
        es_correcta = False  # llegó tarde
    puntos = calcular_puntos(es_correcta, ms, actual["segundos"])

    # Un solo UPDATE atómico: si ya se respondió (otra pestaña), no cambia nada.
    fila = bd.execute(
        """
        UPDATE intentos
        SET puntos = puntos + %s,
            correctas = correctas + %s,
            pregunta_actual = pregunta_actual + 1,
            pregunta_inicio = NULL,
            terminado = (pregunta_actual + 1 > %s)
        WHERE token = %s AND pregunta_actual = %s AND pregunta_inicio IS NOT NULL
        RETURNING puntos, terminado
        """,
        (puntos, int(es_correcta), actual["total"], token, actual["pregunta_actual"]),
    ).fetchone()
    if fila is None:
        return jsonify(error="Esta pregunta ya fue respondida."), 409

    correcta_id = bd.execute(
        "SELECT id FROM opciones WHERE pregunta_id = %s AND es_correcta",
        (actual["pregunta_id"],),
    ).fetchone()["id"]
    siguiente = "solo.ver_final" if fila["terminado"] else "solo.ver_pregunta"
    return jsonify(
        correcta=es_correcta,
        opcion_correcta_id=correcta_id,
        explicacion=actual["explicacion"],
        puntos_ganados=puntos,
        puntos_total=fila["puntos"],
        terminado=fila["terminado"],
        siguiente_url=url_for(siguiente, token=token),
    )


@solo.get("/solo/i/<token>/final")
def ver_final(token):
    bd = obtener_bd()
    intento = bd.execute(
        """
        SELECT i.id, i.apodo, i.puntos, i.correctas, i.terminado, i.cuestionario_id,
               c.titulo, c.slug,
               (SELECT COUNT(*) FROM preguntas WHERE cuestionario_id = i.cuestionario_id)
                   AS total
        FROM intentos i JOIN cuestionarios c ON c.id = i.cuestionario_id
        WHERE i.token = %s
        """,
        (token,),
    ).fetchone()
    if intento is None:
        abort(404)
    if not intento["terminado"]:
        return redirect(url_for("solo.ver_pregunta", token=token))
    top = bd.execute(
        """
        SELECT id, apodo, puntos, correctas
        FROM intentos
        WHERE cuestionario_id = %s AND terminado
        ORDER BY puntos DESC, creado_en
        LIMIT 10
        """,
        (intento["cuestionario_id"],),
    ).fetchall()
    return render_template("final.html", intento=intento, top=top)
