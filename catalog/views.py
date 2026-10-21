"""Каталог и карточки продуктов: SQLite → объекты → шаблоны."""

from django.shortcuts import render
from django.utils import timezone

from db.database import select
from db.inventory import get_stocks, product_from_row
from stocks import available_quantity


def product_list(request):
    query = request.GET.get("q", "").strip()
    if len(query) > 120:
        return render(request, "catalog/product_list.html", {
            "products": [], "query": query,
            "error": "Поисковый запрос должен быть не длиннее 120 символов.",
        }, status=400)
    rows = (select("search_products", (query.casefold(),))
            if query else select("products"))
    return render(request, "catalog/product_list.html", {
        "products": rows, "query": query,
    })


def product_detail(request, product_id):
    rows = (select("product_detail", (product_id,))
            if product_id <= 2**63 - 1 else [])
    product = product_from_row(rows[0]) if rows else None
    stocks = get_stocks("product_stocks", (product_id,)) if product else []
    quantity = (available_quantity(stocks, product_id, timezone.localdate())
                if product else 0)
    return render(request, "catalog/product_detail.html", {
        "product": product, "quantity": quantity, "stocks": stocks,
        "stock_status": product.get_stock_status(quantity) if product else "",
    }, status=200 if product else 404)
