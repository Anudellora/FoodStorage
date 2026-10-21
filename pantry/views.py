"""Партии продуктов и их сроки годности."""

from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import escape

from foodstorage.webdata import get_inventory
from homepage.views import page
from stocks import find_stock, sort_stocks


def stock_list(request):
    stocks = sort_stocks(get_inventory()["stocks"])
    items = "".join(
        f'<li><a href="/stocks/{s.id}/">Партия №{s.id} '
        f'{escape(s.product.name)}</a> — {s.expiry_date:%d.%m.%Y}</li>'
        for s in stocks
    )
    return HttpResponse(page("Партии", f"<h1>Партии</h1><ul>{items}</ul>"))


def stock_detail(request, stock_id):
    try:
        stock = find_stock(get_inventory()["stocks"], stock_id)
    except ValueError:
        return HttpResponse(page(
            "Партия не найдена", '<h1>Партия не найдена</h1>'
            '<a href="/stocks/">К партиям</a>',
        ), status=404)
    content = (
        f"<h1>Партия №{stock.id}: {escape(stock.product.name)}</h1>"
        f"<p>{stock.quantity:g} {escape(stock.product.unit)}</p>"
        f"<p>Годен до {stock.expiry_date:%d.%m.%Y}</p>"
        f"<p>{stock.get_expiry_status(timezone.localdate())}</p>"
        f'<a href="/products/{stock.product.id}/">Продукт</a> · '
        '<a href="/stocks/">К партиям</a>'
    )
    return HttpResponse(page("Партия", content))
