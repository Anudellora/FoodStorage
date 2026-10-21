"""Изолированные данные для проверки предметной области."""

import os

import django
import pytest

from storage import deserialize_data


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "foodstorage.settings")
django.setup()


@pytest.fixture
def raw_inventory():
    return {
        "products": [
            {"id": 1, "name": "Молоко", "unit": "л", "minimum_quantity": 5},
            {"id": 2, "name": "Рис", "unit": "кг", "minimum_quantity": 1},
        ],
        "stocks": [
            {"id": 1, "product_id": 1, "quantity": 2,
             "expiry_date": "2026-09-26"},
            {"id": 2, "product_id": 1, "quantity": 10,
             "expiry_date": "2026-09-23"},
            {"id": 3, "product_id": 2, "quantity": 3,
             "expiry_date": "2027-09-24"},
        ],
    }


@pytest.fixture
def inventory(raw_inventory):
    return deserialize_data(raw_inventory)
