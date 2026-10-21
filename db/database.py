"""Подключение к SQLite и именованные запросы из sql/queries.sql."""

import os
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "foodstorage.sqlite"


def get_connection(path=None):
    """Создать соединение, включить FK и доступ к столбцам по имени."""
    if path is None:
        from django.conf import settings

        path = (settings.INVENTORY_DB_PATH if settings.configured else
                os.environ.get("FOODSTORAGE_DB", DB_PATH))
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=1)
def get_queries():
    """Читать один и тот же SQL для CLI, тестов и веб-представлений."""
    source = (BASE_DIR / "sql" / "queries.sql").read_text(encoding="utf-8")
    queries = {}
    for block in source.split("-- name: ")[1:]:
        name, sql = block.split("\n", 1)
        queries[name.strip()] = sql.strip()
    return queries


def select(name, parameters=(), path=None):
    """Выполнить известный запрос с параметрами и закрыть соединение."""
    with closing(get_connection(path)) as conn:
        return conn.execute(get_queries()[name], parameters).fetchall()
