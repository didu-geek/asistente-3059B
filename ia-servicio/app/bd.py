import psycopg
from pgvector.psycopg import register_vector

from .config import DATABASE_URL, RAIZ


def conectar():
    con = psycopg.connect(DATABASE_URL, autocommit=True)
    register_vector(con)
    return con


def crear_esquema():
    # La extensión se crea antes de registrar el tipo vector en la conexión
    with psycopg.connect(DATABASE_URL, autocommit=True) as con:
        con.execute((RAIZ / "sql" / "esquema.sql").read_text(encoding="utf-8"))


def dimension_embedding() -> int:
    with conectar() as con:
        fila = con.execute(
            "SELECT atttypmod FROM pg_attribute WHERE attrelid = 'ia.fragmentos'::regclass AND attname = 'embedding'"
        ).fetchone()
    return fila[0] if fila else 0
