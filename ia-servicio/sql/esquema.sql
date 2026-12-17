-- Esquema del servicio de IA (PostgreSQL 15+ con pgvector).
-- El servicio lo aplica al arrancar; también se puede correr con:
--   psql -U postgres -d asistente -f sql/esquema.sql

CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS ia;

-- Estado de indexación de cada sistema. El id es el mismo de la tabla sistemas de Laravel.
CREATE TABLE IF NOT EXISTS ia.sistemas (
    id            BIGINT PRIMARY KEY,
    origen        TEXT NOT NULL CHECK (origen IN ('git', 'local')),
    ubicacion     TEXT NOT NULL,              -- URL del repositorio o carpeta local
    rama          TEXT,
    ruta_docs     TEXT,                       -- carpeta adicional de documentos (opcional)
    modelo        TEXT,                       -- modelo de embeddings usado
    estado        TEXT NOT NULL DEFAULT 'pendiente',  -- pendiente, indexando, listo, error
    progreso      INTEGER NOT NULL DEFAULT 0,
    mensaje       TEXT,
    estadisticas  JSONB NOT NULL DEFAULT '{}',
    actualizado   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Archivos ya procesados con su hash, para indexar solo lo que cambió.
CREATE TABLE IF NOT EXISTS ia.archivos (
    sistema_id  BIGINT NOT NULL REFERENCES ia.sistemas(id) ON DELETE CASCADE,
    ruta        TEXT NOT NULL,
    tipo        TEXT NOT NULL,                -- codigo o documento
    hash        TEXT NOT NULL,
    PRIMARY KEY (sistema_id, ruta)
);

-- Fragmentos (clases, métodos, secciones de documentos) con su embedding.
-- vector(384) corresponde a paraphrase-multilingual-MiniLM-L12-v2.
CREATE TABLE IF NOT EXISTS ia.fragmentos (
    id            BIGSERIAL PRIMARY KEY,
    sistema_id    BIGINT NOT NULL REFERENCES ia.sistemas(id) ON DELETE CASCADE,
    archivo       TEXT NOT NULL,
    frag_id       TEXT NOT NULL,
    tipo          TEXT NOT NULL,
    lenguaje      TEXT,
    espacio       TEXT,                       -- namespace
    clase         TEXT,
    simbolo       TEXT,
    tipo_simbolo  TEXT,                       -- clase, metodo, funcion, archivo, seccion
    linea_inicio  INTEGER,
    linea_fin     INTEGER,
    descripcion   TEXT,
    dependencias  JSONB NOT NULL DEFAULT '[]',
    texto         TEXT NOT NULL,
    tokens        TSVECTOR,                   -- para la búsqueda léxica
    embedding     vector(384)
);

CREATE INDEX IF NOT EXISTS fragmentos_sistema ON ia.fragmentos (sistema_id, archivo);
CREATE INDEX IF NOT EXISTS fragmentos_tokens ON ia.fragmentos USING gin (tokens);
CREATE INDEX IF NOT EXISTS fragmentos_embedding ON ia.fragmentos USING hnsw (embedding vector_cosine_ops);
