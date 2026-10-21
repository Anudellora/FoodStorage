"""Данные ПР3 для веб-представлений ПР5-ПР6."""

from django.conf import settings

from storage import load_data


def get_inventory():
    """Загрузить объекты из личного JSON или учебного примера."""
    path = settings.INVENTORY_JSON_PATH
    if not path.exists():
        path = settings.BASE_DIR / "data" / "example.json"
    return load_data(path)
