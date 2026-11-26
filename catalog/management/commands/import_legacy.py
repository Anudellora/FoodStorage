"""Однократный перенос ПР7: исходная SQLite открывается только для чтения."""
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Product
from pantry.models import Stock


class Command(BaseCommand):
    help = "Перенести продукты и партии ПР7 в пустые ORM-таблицы."

    def add_arguments(self, parser):
        parser.add_argument("--source", type=Path,
                            default=settings.INVENTORY_DB_PATH)

    @transaction.atomic
    def handle(self, *args, **options):
        source = options["source"].resolve()
        if not source.is_file():
            raise CommandError(f"Исходная база не найдена: {source}")
        if source == Path(settings.DATABASES["default"]["NAME"]).resolve():
            raise CommandError("Исходная и целевая базы должны различаться.")
        if Product.objects.exists() or Stock.objects.exists():
            raise CommandError(
                "ORM-таблицы не пусты. Повторный импорт запрещён.")
        try:
            with closing(sqlite3.connect(source.as_uri() + "?mode=ro",
                                         uri=True)) as connection:
                connection.row_factory = sqlite3.Row
                products = connection.execute(
                    "SELECT * FROM products").fetchall()
                stocks = connection.execute("SELECT * FROM stocks").fetchall()
            for row in products:
                product = Product(
                    pk=row["id"], name=row["name"], unit=row["unit"],
                    minimum_quantity=Decimal(str(row["minimum_quantity"])),
                )
                product.full_clean(exclude=["search_name", "slug"])
                product.save()
            for row in stocks:
                stock = Stock(
                    pk=row["id"], product_id=row["product_id"],
                    quantity=Decimal(str(row["quantity"])),
                    expiry_date=date.fromisoformat(row["expiry_date"]),
                )
                stock.full_clean()
                stock.save()
        except (sqlite3.Error, ValueError, ValidationError) as error:
            raise CommandError(f"Перенос отменён: {error}") from error
        self.stdout.write(self.style.SUCCESS(
            f"Перенесено продуктов: {len(products)}, партий: {len(stocks)}. "
            "ID и связи сохранены; исходная база не изменена.",
        ))
