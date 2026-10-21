"""Веб-сценарии на изолированных данных, без изменения личного JSON."""

import json
import os

import django
import pytest
from django.test import Client, override_settings


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "foodstorage.settings")
django.setup()


@pytest.fixture
def browser(tmp_path, raw_inventory):
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(raw_inventory), encoding="utf-8")
    with override_settings(
        INVENTORY_JSON_PATH=path, DEBUG=False, ALLOWED_HOSTS=["testserver"],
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
])
def test_missing_objects_and_routes_return_404(browser, url):
    response = browser.get(url)
    assert response.status_code == 404
    assert "FoodStorage" in response.content.decode()


def test_empty_collections_show_helpful_messages(browser, tmp_path):
    path = tmp_path / "empty.json"
    path.write_text('{"products": [], "stocks": []}', encoding="utf-8")
    with override_settings(INVENTORY_JSON_PATH=path):
        assert "Продуктов пока нет" in browser.get(
            "/products/"
        ).content.decode()
        assert "Партий пока нет" in browser.get("/stocks/").content.decode()
