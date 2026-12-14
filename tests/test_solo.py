def _crear_intento(cliente, slug="demo-entrevista", apodo="Ana"):
    r = cliente.post(f"/solo/{slug}", data={"apodo": apodo})
    assert r.status_code == 302
    return r.headers["Location"].rstrip("/").split("/")[-1]


def _opcion(conn, token, correcta=True):
    return conn.execute(
        """
        SELECT o.id FROM intentos i
        JOIN preguntas p ON p.cuestionario_id = i.cuestionario_id AND p.orden = i.pregunta_actual
        JOIN opciones o ON o.pregunta_id = p.id
        WHERE i.token = %s AND o.es_correcta = %s
        LIMIT 1
        """,
        (token, correcta),
    ).fetchone()["id"]


def test_salud(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 200 and r.get_json() == {"estado": "ok"}


def test_inicio_muestra_cuestionarios(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert "Demo: lo que me pediste aprender" in html
    assert "Basado en:" in html


def test_completar_intento_guarda_puntos_y_aparece_en_top10(cliente, conn):
    token = _crear_intento(cliente)
    for _ in range(5):
        assert cliente.get(f"/solo/i/{token}").status_code == 200
        r = cliente.post(f"/solo/i/{token}/responder", json={"opcion_id": _opcion(conn, token)})
        assert r.status_code == 200 and r.get_json()["correcta"] is True

    intento = conn.execute("SELECT * FROM intentos WHERE token = %s", (token,)).fetchone()
    assert intento["terminado"] and intento["correctas"] == 5
    assert 2500 <= intento["puntos"] <= 5000

    html = cliente.get(f"/solo/i/{token}/final").get_data(as_text=True)
    assert "5 de 5" in html and "Ana" in html


def test_no_se_puede_responder_dos_veces(cliente, conn):
    token = _crear_intento(cliente)
    cliente.get(f"/solo/i/{token}")
    opcion = _opcion(conn, token, correcta=False)
    assert cliente.post(f"/solo/i/{token}/responder", json={"opcion_id": opcion}).status_code == 200
    r = cliente.post(f"/solo/i/{token}/responder", json={"opcion_id": opcion})
    assert r.status_code == 409


def test_opcion_de_otra_pregunta_se_rechaza(cliente, conn):
    token = _crear_intento(cliente)
    cliente.get(f"/solo/i/{token}")
    ajena = conn.execute(
        """
        SELECT o.id FROM opciones o JOIN preguntas p ON p.id = o.pregunta_id
        JOIN cuestionarios c ON c.id = p.cuestionario_id
        WHERE c.slug = 'python-basico' LIMIT 1
        """
    ).fetchone()["id"]
    r = cliente.post(f"/solo/i/{token}/responder", json={"opcion_id": ajena})
    assert r.status_code == 400


def test_la_pagina_de_pregunta_no_revela_la_correcta(cliente, conn):
    token = _crear_intento(cliente)
    html = cliente.get(f"/solo/i/{token}").get_data(as_text=True)
    explicacion = conn.execute(
        """
        SELECT p.explicacion FROM intentos i
        JOIN preguntas p ON p.cuestionario_id = i.cuestionario_id AND p.orden = i.pregunta_actual
        WHERE i.token = %s
        """,
        (token,),
    ).fetchone()["explicacion"]
    assert explicacion not in html
    assert "es_correcta" not in html
