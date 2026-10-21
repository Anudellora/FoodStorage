"""Контракты SQL, целостность импорта и расчёты на границах сроков."""

import json
import sqlite3
from contextlib import closing
from datetime import date

import pytest
from django.test import override_settings

from db.database import get_connection, get_queries, select
from db.import_json import import_inventory
from db.inventory import get_shopping_list


@pytest.fixture
def database(tmp_path, raw_inventory):
    source = tmp_path / "inventory.json"
    source.write_text(json.dumps(raw_inventory), encoding="utf-8")
    path = tmp_path / "inventory.sqlite"
    assert import_inventory(source, path) == (2, 3)
    return path


def test_import_preserves_counts_fields_and_foreign_keys(database):
    with closing(get_connection(database)) as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0] == 3
        row = conn.execute("SELECT * FROM products WHERE id = 1").fetchone()
        assert row["name"] == "Молоко"
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO stocks VALUES (?, ?, ?, ?)",
                (99, 999, 1, "2026-09-24"),
            )


def test_reimport_requires_explicit_replacement(database, tmp_path):
    source = tmp_path / "new.json"
    source.write_text('{"products": [], "stocks": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="уже содержит"):
        import_inventory(source, database)
    assert len(select("products", path=database)) == 2
    assert import_inventory(source, database, replace=True) == (0, 0)
    assert select("products", path=database) == []


def test_invalid_snapshot_cannot_replace_existing_data(
    database, tmp_path, raw_inventory,
):
    raw_inventory["stocks"][0]["product_id"] = 999
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps(raw_inventory), encoding="utf-8")
    before = database.read_bytes()
    with pytest.raises(ValueError, match="неизвестный продукт"):
        import_inventory(source, database, replace=True)
    assert database.read_bytes() == before


def test_database_error_rolls_back_replacement(
    database, tmp_path, raw_inventory, monkeypatch,
):
    # Ошибка БД после DELETE должна откатить и удаление, и вставки.
    source = tmp_path / "invalid.json"
    raw_inventory["stocks"][0]["product_id"] = 999
    source.write_text(json.dumps(raw_inventory), encoding="utf-8")
    monkeypatch.setattr("db.import_json.validate_data", lambda data: None)
    with pytest.raises(sqlite3.IntegrityError):
        import_inventory(source, database, replace=True)
    assert len(select("products", path=database)) == 2
    assert len(select("stocks", path=database)) == 3


@pytest.mark.parametrize("expiry", ["2026-02-30", "2026-13-01", "abc"])
def test_schema_rejects_invalid_dates(database, expiry):
    with closing(get_connection(database)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO stocks VALUES (?, ?, ?, ?)", (99, 1, 1, expiry),
            )


def test_availability_includes_expiry_day_and_excludes_previous_day(database):
    assert [r["id"] for r in select(
        "available", ("2026-09-26",), database,
    )] == [1, 3]
    assert [r["id"] for r in select(
        "available", ("2026-09-27",), database,
    )] == [3]


def test_grouping_keeps_products_without_batches_and_separates_units(database):
    with closing(get_connection(database)) as conn, conn:
        conn.execute(
            "INSERT INTO products "
            "(id, name, unit, minimum_quantity, search_name) "
            "VALUES (?, ?, ?, ?, ?)",
            (3, "Яйца", "шт", 10, "яйца"),
        )
    rows = select("product_totals", ("2026-09-24",), database)
    eggs = next(r for r in rows if r["id"] == 3)
    assert eggs["batch_count"] == eggs["available_quantity"] == 0
    assert {r["unit"] for r in select(
        "unit_totals", ("2026-09-24",), database,
    )} == {"л", "кг"}
    assert [r["id"] for r in select("batch_groups", (2,), database)] == [1]
    with override_settings(INVENTORY_DB_PATH=database):
        shopping = get_shopping_list(date(2026, 9, 24))
    assert {r["name"]: r["quantity"] for r in shopping} == {
        "Молоко": 3, "Яйца": 10,
    }


def test_decimal_stock_does_not_create_phantom_purchase(tmp_path):
    source = tmp_path / "decimal.json"
    source.write_text(json.dumps({
        "products": [{"id": 1, "name": "Масло", "unit": "кг",
                      "minimum_quantity": 0.8}],
        "stocks": [
            {"id": 1, "product_id": 1, "quantity": 0.1,
             "expiry_date": "2026-09-24"},
            {"id": 2, "product_id": 1, "quantity": 0.7,
             "expiry_date": "2026-09-24"},
        ],
    }), encoding="utf-8")
    path = tmp_path / "decimal.sqlite"
    import_inventory(source, path)
    with override_settings(INVENTORY_DB_PATH=path):
        assert get_shopping_list(date(2026, 9, 24)) == []
        assert get_shopping_list(date(2026, 9, 25))[0]["quantity"] == 0.8


def test_every_named_query_runs_against_real_schema(database):
    parameters = {
        "product_detail": (1,), "stock_detail": (1,),
        "product_stocks": (1,), "search_products": ("мол",),
        "available": ("2026-09-24",), "urgent": ("2026-09-27",),
        "summary": ("2026-09-24", "2026-09-24"),
        "product_totals": ("2026-09-24",),
        "unit_totals": ("2026-09-24",),
        "shopping": ("2026-09-24",), "batch_groups": (1,),
    }
    for name in get_queries():
        rows = select(name, parameters.get(name, ()), database)
        assert isinstance(rows, list), name


def test_sql_parameters_do_not_change_query_semantics(database):
    assert select("search_products", ("' OR 1=1 --",), database) == []
    assert len(select("products", path=database)) == 2
