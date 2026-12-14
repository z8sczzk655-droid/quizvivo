import db


def test_carga_todos_los_json(conn):
    archivos = list(db.CARPETA_CUESTIONARIOS.glob("*.json"))
    total = conn.execute("SELECT COUNT(*) AS n FROM cuestionarios").fetchone()["n"]
    assert total == len(archivos) == 7


def test_cargar_dos_veces_no_duplica(conn):
    def conteos():
        return conn.execute(
            """
            SELECT (SELECT COUNT(*) FROM cuestionarios) AS c,
                   (SELECT COUNT(*) FROM preguntas) AS p,
                   (SELECT COUNT(*) FROM opciones) AS o
            """
        ).fetchone()

    antes = conteos()
    assert db.inicializar(conn) == 0
    assert db.cargar_cuestionarios(conn) == 0
    assert conteos() == antes


def test_cada_pregunta_tiene_exactamente_una_correcta(conn):
    filas = conn.execute(
        """
        SELECT p.id,
               COUNT(o.id) AS opciones,
               COUNT(o.id) FILTER (WHERE o.es_correcta) AS correctas
        FROM preguntas p
        JOIN opciones o ON o.pregunta_id = p.id
        GROUP BY p.id
        """
    ).fetchall()
    assert len(filas) > 0
    assert all(f["correctas"] == 1 and f["opciones"] == 4 for f in filas)


def test_fuente_del_video_se_guarda(conn):
    fila = conn.execute(
        "SELECT fuente_titulo, fuente_url FROM cuestionarios WHERE slug = 'video-github-actions'"
    ).fetchone()
    assert fila["fuente_titulo"] and fila["fuente_url"].startswith("https://")
