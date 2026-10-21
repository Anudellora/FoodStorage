"""Представления продуктов на основе объектной модели ПР3."""

from django.shortcuts import render
from django.utils import timezone

from foodstorage.webdata import get_inventory
from products import find_product
from stocks import available_quantity


def product_list(request):
    return render(request, "catalog/product_list.html", {
        "products": get_inventory()["products"],
    })


def product_detail(request, product_id):
    data = get_inventory()
    try:
        product = find_product(data["products"], product_id)
    except ValueError:
        product = None
    quantity = (
        available_quantity(data["stocks"], product.id, timezone.localdate())
        if product else 0
    )
    return render(request, "catalog/product_detail.html", {
        "product": product, "quantity": quantity,
        "stock_status": product.get_stock_status(quantity) if product else "",
        "stocks": [s for s in data["stocks"] if s.product.id == product_id],
    }, status=200 if product else 404)
