-- Esquema de QuizVivo. Se puede correr muchas veces: solo crea lo que falta.

CREATE TABLE IF NOT EXISTS cuestionarios (
    id           SERIAL PRIMARY KEY,
    slug         TEXT NOT NULL UNIQUE,
    titulo       TEXT NOT NULL,
    descripcion  TEXT NOT NULL,
    tema         TEXT NOT NULL,
    fuente_titulo TEXT,          -- p. ej. título del video de YouTube
    fuente_url   TEXT,
    creado_en    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS preguntas (
    id              SERIAL PRIMARY KEY,
    cuestionario_id INTEGER NOT NULL REFERENCES cuestionarios(id) ON DELETE CASCADE,
    orden           INTEGER NOT NULL,
    texto           TEXT NOT NULL,
    segundos        INTEGER NOT NULL DEFAULT 20,
    explicacion     TEXT NOT NULL,
    UNIQUE (cuestionario_id, orden)
);

CREATE TABLE IF NOT EXISTS opciones (
    id           SERIAL PRIMARY KEY,
    pregunta_id  INTEGER NOT NULL REFERENCES preguntas(id) ON DELETE CASCADE,
    orden        INTEGER NOT NULL,
    texto        TEXT NOT NULL,
    es_correcta  BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (pregunta_id, orden)
);

-- Modo solo
CREATE TABLE IF NOT EXISTS intentos (
    id               SERIAL PRIMARY KEY,
    token            TEXT NOT NULL UNIQUE,
    cuestionario_id  INTEGER NOT NULL REFERENCES cuestionarios(id) ON DELETE CASCADE,
    apodo            TEXT NOT NULL,
    pregunta_actual  INTEGER NOT NULL DEFAULT 1,
    pregunta_inicio  TIMESTAMPTZ,
    puntos           INTEGER NOT NULL DEFAULT 0,
    correctas        INTEGER NOT NULL DEFAULT 0,
    terminado        BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Modo en vivo
CREATE TABLE IF NOT EXISTS partidas (
    id               SERIAL PRIMARY KEY,
    pin              TEXT NOT NULL UNIQUE,          -- 6 dígitos
    cuestionario_id  INTEGER NOT NULL REFERENCES cuestionarios(id),
    token_anfitrion  TEXT NOT NULL,
    estado           TEXT NOT NULL DEFAULT 'sala'
                     CHECK (estado IN ('sala', 'pregunta', 'resultado', 'final')),
    pregunta_actual  INTEGER NOT NULL DEFAULT 0,
    pregunta_inicio  TIMESTAMPTZ,
    creada_en        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS jugadores (
    id          SERIAL PRIMARY KEY,
    partida_id  INTEGER NOT NULL REFERENCES partidas(id) ON DELETE CASCADE,
    apodo       TEXT NOT NULL,
    token       TEXT NOT NULL UNIQUE,
    puntos      INTEGER NOT NULL DEFAULT 0,
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (partida_id, apodo)
);

CREATE TABLE IF NOT EXISTS respuestas (
    id           SERIAL PRIMARY KEY,
    jugador_id   INTEGER NOT NULL REFERENCES jugadores(id) ON DELETE CASCADE,
    pregunta_id  INTEGER NOT NULL REFERENCES preguntas(id) ON DELETE CASCADE,
    opcion_id    INTEGER NOT NULL REFERENCES opciones(id) ON DELETE CASCADE,
    ms           INTEGER NOT NULL,
    puntos       INTEGER NOT NULL,
    creada_en    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (jugador_id, pregunta_id)   -- una sola respuesta por pregunta
);
