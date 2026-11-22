import os

import pymysql
from pymysql.cursors import DictCursor


def get_connection():
    """Öppnar en anslutning per anrop. Enkelt framför effektivt, räcker för det här projektet."""
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "db"),
        user=os.environ.get("DB_USER", "app"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "app"),
        cursorclass=DictCursor,
        autocommit=True,
    )


def init_db() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS items ("
            "id INT AUTO_INCREMENT PRIMARY KEY, "
            "name VARCHAR(100) NOT NULL)"
        )


def add_item(name: str) -> dict:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO items (name) VALUES (%s)", (name,))
        return {"id": cur.lastrowid, "name": name}


def list_items() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, name FROM items ORDER BY id")
        return list(cur.fetchall())
