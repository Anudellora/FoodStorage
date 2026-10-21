"""Продукты из объектной модели ПР3."""

from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import escape

from foodstorage.webdata import get_inventory
from homepage.views import page
from products import find_product
from stocks import available_quantity


def product_list(request):
    products = get_inventory()["products"]
    items = "".join(
        f'<li><a href="/products/{p.id}/">{escape(p.name)}</a>'
        f' — минимум {p.minimum_quantity:g} {escape(p.unit)}</li>'
        for p in products
    )
    return HttpResponse(page("Продукты", f"<h1>Продукты</h1><ul>{items}</ul>"))


def product_detail(request, product_id):
    data = get_inventory()
    try:
        product = find_product(data["products"], product_id)
    except ValueError:
        return HttpResponse(page(
            "Продукт не найден", '<h1>Продукт не найден</h1>'
            '<a href="/products/">К каталогу</a>',
        ), status=404)
    quantity = available_quantity(data["stocks"], product.id,
                                  timezone.localdate())
    content = (
        f"<h1>{escape(product.name)}</h1>"
        f"<p>Пригодный остаток: {quantity:g} {escape(product.unit)}</p>"
        f"<p>{product.get_stock_status(quantity)}</p>"
        '<a href="/products/">К каталогу</a>'
    )
    return HttpResponse(page(product.name, content))
