# QuizVivo

Trivias en vivo para aprender PostgreSQL, Git/GitHub, pipelines, Docker y Python.
Contestas desde el celular, ganas más puntos mientras más rápido aciertas y compites en un top 10.

**App publicada:** _(liga de Render pendiente)_

## Cómo jugar
1. Abre la liga y elige un cuestionario.
2. Escribe tu apodo y contesta cada pregunta antes de que se acabe el tiempo.
3. Al final ves tu puntaje, tus aciertos y el top 10 histórico.

## Tecnologías
- **Python 3.12 + Flask**, plantillas Jinja, CSS propio y JavaScript sin frameworks.
- **PostgreSQL** con **psycopg 3** y SQL escrito a mano (sin ORM).
- **gunicorn** como servidor de producción.
- **pytest** contra un PostgreSQL real.
- **GitHub Actions** (pruebas en cada push), **Render** (app) y **Neon** (PostgreSQL en la nube).
- **Docker Compose** para levantar PostgreSQL en local.

## Cómo se conecta todo
```mermaid
flowchart LR
    Celular["Navegador / celular"] -- "HTTP + fetch" --> Flask["Flask + gunicorn<br/>(Render)"]
    Flask -- "SQL con psycopg" --> Neon[("PostgreSQL<br/>(Neon)")]
    Dev["git push"] --> GitHub["GitHub"]
    GitHub --> Actions["GitHub Actions<br/>pytest + postgres:16"]
    Actions -- "pruebas en verde" --> Render["Render despliega"]
    Render --> Flask
```

## Correrla en local
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # y edita DATABASE_URL y SECRET_KEY
```

**Opción A, Postgres.app (Mac):**
```bash
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb quizvivo
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb quizvivo_test
# .env → DATABASE_URL=postgresql://localhost:5432/quizvivo
```

**Opción B, Docker:** `docker-compose.yml` levanta un contenedor `postgres:16` con un volumen
(los datos sobreviven aunque apagues el contenedor) y expone el puerto 5432.
```bash
docker compose up -d
# .env → DATABASE_URL=postgresql://quizvivo:quizvivo@localhost:5432/quizvivo
```

Arrancar: `flask --app app run` o `gunicorn app:app --workers 2 --threads 4`.
Al arrancar, la app crea las tablas (`schema.sql`) y carga los cuestionarios de `cuestionarios/*.json`
(si ya existen, no los duplica).

## Pruebas y pipeline
- `pytest -v` corre contra la base `quizvivo_test` (o la de `TEST_DATABASE_URL`). Antes de cada prueba se
  vacían las tablas con `TRUNCATE … RESTART IDENTITY CASCADE` y se recargan los cuestionarios.
- Se prueba: el cálculo de puntos, la carga de cuestionarios (sin duplicados, una correcta por pregunta),
  el modo solo completo, que no se pueda responder dos veces, que se rechacen opciones de otra pregunta y
  que la respuesta correcta no viaje al navegador antes de tiempo.
- `.github/workflows/ci.yml` corre en cada push y pull request a `main`: levanta un `postgres:16`
  de prueba, instala dependencias y corre `pytest`. Render solo despliega si el pipeline sale en verde.

## Decisiones técnicas
- **El tiempo lo mide el servidor:** al mostrar una pregunta se guarda `pregunta_inicio` en PostgreSQL; al
  responder, `ms = NOW() - pregunta_inicio`. Cambiar la hora del celular no sirve para hacer trampa.
- **La respuesta correcta no se envía antes de tiempo:** la página de la pregunta solo trae textos e ids;
  la correcta y la explicación llegan después de responder.
- **Una respuesta por pregunta:** un solo `UPDATE … WHERE pregunta_actual = X AND pregunta_inicio IS NOT NULL`
  avanza la pregunta de forma atómica; un segundo intento no cambia nada.
- **Polling en lugar de WebSockets** (para el modo en vivo): el navegador pide el estado cada segundo con
  `fetch`. Es más simple y funciona bien en el plan gratis de Render.
- **Secretos fuera del código:** `DATABASE_URL` y `SECRET_KEY` vienen de variables de entorno; `.env` está
  en `.gitignore`.

## Próximos pasos
- Modo en vivo con PIN, código QR y ranking en tiempo real (el esquema ya tiene las tablas).
- Generar cuestionarios con IA a partir de un video de YouTube o un artículo (API de Claude).
- WebSockets para el tiempo real.
- Cuentas para crear cuestionarios propios.
