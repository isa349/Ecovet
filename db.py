"""
Capa de acceso a datos con PyMySQL.
Ofrece un pool sencillo de conexiones por peticion y utilidades de consulta.
"""
import pymysql
from pymysql.cursors import DictCursor
import config


def get_connection():
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
        ssl={
            "ca": config.DB_SSL_CA
        }
    )


def query(sql, params=None, one=False):
    """Ejecuta un SELECT y devuelve dicts."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()


def execute(sql, params=None):
    """Ejecuta INSERT/UPDATE/DELETE y devuelve el lastrowid."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            last_id = cur.lastrowid
        conn.commit()
        return last_id
    finally:
        conn.close()


def execute_many(statements):
    """
    Ejecuta varias sentencias dentro de UNA transaccion.
    statements: lista de (sql, params). Devuelve el ultimo lastrowid.
    Si algo falla se hace rollback completo.
    """
    conn = get_connection()
    try:
        last_id = None
        with conn.cursor() as cur:
            for sql, params in statements:
                cur.execute(sql, params or ())
                last_id = cur.lastrowid
        conn.commit()
        return last_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
