"""Партии и статусы передаются в Django-шаблоны."""

from django.shortcuts import render
from django.utils import timezone

from foodstorage.webdata import get_inventory
from stocks import find_stock, sort_stocks


def stock_list(request):
    return render(request, "pantry/stock_list.html", {
        "stocks": sort_stocks(get_inventory()["stocks"]),
        "today": timezone.localdate(),
    })


def stock_detail(request, stock_id):
    try:
        stock = find_stock(get_inventory()["stocks"], stock_id)
    except ValueError:
        stock = None
    return render(request, "pantry/stock_detail.html", {
        "stock": stock, "today": timezone.localdate(),
    }, status=200 if stock else 404)
