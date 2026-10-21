"""Импорт JSON ПР3 в SQLite: python -m db.import_json."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from db.database import BASE_DIR, DB_PATH, get_connection
from storage import validate_data


def import_inventory(source, database=DB_PATH, replace=False):
    """Проверить снимок и атомарно импортировать; без неявной перезаписи."""
    source, database = Path(source), Path(database)
    raw = json.loads(source.read_text(encoding="utf-8"))
    validate_data(raw)
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(get_connection(database)) as conn:
        conn.executescript(
            (BASE_DIR / "sql" / "schema.sql").read_text(encoding="utf-8")
        )
        with conn:
            existing = conn.execute("SELECT COUNT(*) FROM products").fetchone()
            if existing[0] and not replace:
                raise ValueError(
                    "База уже содержит данные. Для намеренной замены "
                    "передайте --replace либо выберите другой --database."
                )
            if replace:
                conn.execute("DELETE FROM stocks")
                conn.execute("DELETE FROM products")
            conn.executemany(
                "INSERT INTO products "
                "(id, name, unit, minimum_quantity, search_name) "
                "VALUES (?, ?, ?, ?, ?)",
                [(p["id"], p["name"].strip(), p["unit"].strip(),
                  p["minimum_quantity"], p["name"].strip().casefold())
                 for p in raw["products"]],
            )
            conn.executemany(
                "INSERT INTO stocks "
                "(id, product_id, quantity, expiry_date) VALUES (?, ?, ?, ?)",
                [(s["id"], s["product_id"], s["quantity"], s["expiry_date"])
                 for s in raw["stocks"]],
            )
    return len(raw["products"]), len(raw["stocks"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    personal = BASE_DIR / "data" / "inventory.json"
    default_source = personal if personal.exists() else (
        BASE_DIR / "data" / "example.json"
    )
    parser.add_argument("--source", type=Path, default=default_source)
    parser.add_argument("--database", type=Path, default=DB_PATH)
    parser.add_argument("--replace", action="store_true",
                        help="Явно заменить содержимое выбранной базы")
    args = parser.parse_args()
    try:
        products, stocks = import_inventory(
            args.source, args.database, args.replace,
        )
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Импорт не выполнен: {exc}\n")
    print(f"Импортировано продуктов: {products}, партий: {stocks}.")
    print(f"База: {args.database.resolve()}")


if __name__ == "__main__":
    main()
