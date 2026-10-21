"""Веб-сценарии на изолированных данных, без изменения личного JSON."""

import json
from datetime import date

import pytest
from django.test import Client, override_settings

from db.import_json import import_inventory


@pytest.fixture
def browser(tmp_path, raw_inventory, monkeypatch):
    monkeypatch.setattr("django.utils.timezone.localdate",
                        lambda: date(2026, 9, 24))
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(raw_inventory), encoding="utf-8")
    database = tmp_path / "inventory.sqlite"
    import_inventory(path, database)
    with override_settings(
        INVENTORY_JSON_PATH=path, DEBUG=False, ALLOWED_HOSTS=["testserver"],
        INVENTORY_DB_PATH=database,
    ):
        yield Client()


@pytest.mark.parametrize("url, text", [
    ("/", "Всё нужное"),
    ("/products/", "Молоко"),
    ("/products/1/", "Остаток и запас"),
    ("/stocks/", "Партии продуктов"),
    ("/stocks/1/", "Информация о партии"),
])
def test_main_pages_render_real_data(browser, url, text):
    response = browser.get(url)
    assert response.status_code == 200
    html = response.content.decode()
    assert text in html
    assert "FoodStorage" in html
    assert "homepage/css/style.css" in html
    assert "homepage/js/main.js" in html
    assert "homepage/img/logo.svg" in html


@pytest.mark.parametrize("url", [
    "/products/9999/", "/stocks/9999/", "/missing/", "/products/abc/",
    "/products/999999999999999999999999/",
    "/stocks/999999999999999999999999/",
])
def test_missing_objects_and_routes_return_404(browser, url):
    response = browser.get(url)
    assert response.status_code == 404
    assert "FoodStorage" in response.content.decode()


def test_empty_collections_show_helpful_messages(browser, tmp_path):
    path = tmp_path / "empty.json"
    path.write_text('{"products": [], "stocks": []}', encoding="utf-8")
    database = tmp_path / "empty.sqlite"
    import_inventory(path, database)
    with override_settings(INVENTORY_DB_PATH=database):
        assert "Продуктов пока нет" in browser.get(
            "/products/"
        ).content.decode()
        assert "Партий пока нет" in browser.get("/stocks/").content.decode()


@pytest.mark.parametrize("url, text", [
    ("/stocks/available/", "Что останется свежим?"),
    ("/stocks/available/?date=2026-09-24", "Подходящие партии"),
    ("/stocks/expiring/", "Обратите внимание"),
    ("/shopping/", "Молоко"),
    ("/statistics/", "Кладовая в цифрах"),
])
def test_sql_scenarios_are_available_in_browser(browser, url, text):
    response = browser.get(url)
    assert response.status_code == 200
    assert text in response.content.decode()


def test_cyrillic_search_and_sql_injection(browser):
    html = browser.get("/products/", {"q": "МОЛ"}).content.decode()
    assert "Молоко" in html and "Рис" not in html
    html = browser.get("/products/", {"q": "' OR 1=1 --"}).content.decode()
    assert "Ничего не найдено" in html
    assert "Молоко" in browser.get("/products/").content.decode()


@pytest.mark.parametrize("value", ["2026-02-30", "2026-13-01", "abc"])
def test_invalid_date_returns_friendly_error(browser, value):
    response = browser.get("/stocks/available/", {"date": value})
    assert response.status_code == 400
    assert "Укажите дату" in response.content.decode()


def test_no_available_stock_is_not_a_server_error(browser):
    response = browser.get("/stocks/available/", {"date": "2099-01-01"})
    assert response.status_code == 200
    assert "Подходящих партий нет" in response.content.decode()


@pytest.mark.parametrize("value", ["-1", "abc", "1.5", "100001"])
def test_invalid_statistics_threshold_returns_400(browser, value):
    response = browser.get("/statistics/", {"min_batches": value})
    assert response.status_code == 400


def test_html_is_escaped_and_database_changes_reach_pages(browser):
    from db.database import get_connection

    with get_connection() as conn:
        conn.execute("UPDATE products SET name = ? WHERE id = ?",
                     ('<script>alert("x")</script>', 1))
    conn.close()
    html = browser.get("/products/").content.decode()
    assert "&lt;script&gt;" in html
    assert '<script>alert("x")</script>' not in html
