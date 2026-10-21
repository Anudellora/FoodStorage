"""Переход от строк SQL к существующим объектам и точным расчётам ПР3."""

from datetime import date

from db.database import select
from products import Product
from stocks import Stock, available_quantity


def product_from_row(row):
    return Product(
        row["id"], row["name"], row["unit"], row["minimum_quantity"],
    )


def stock_from_row(row):
    product = Product(row["product_id"], row["name"], row["unit"],
                      row["minimum_quantity"])
    return Stock(row["id"], product, row["quantity"],
                 date.fromisoformat(row["expiry_date"]))


def get_stocks(name="stocks", parameters=()):
    return [stock_from_row(row) for row in select(name, parameters)]


def get_shopping_list(today):
    """SQL отбирает кандидатов; Decimal исключает ложный дробный дефицит."""
    result = []
    stocks = get_stocks("available", (today.isoformat(),))
    for row in select("shopping", (today.isoformat(),)):
        product = product_from_row(row)
        quantity = available_quantity(stocks, product.id, today)
        needed = product.calculate_purchase_quantity(quantity)
        if needed > 0:
            result.append({
                "id": product.id, "name": product.name, "unit": product.unit,
                "available_quantity": quantity,
                "minimum_quantity": product.minimum_quantity,
                "quantity": needed,
            })
    return result
