"""Рабочие ORM-запросы для страниц, статистики и отчёта ПР9."""
from decimal import Decimal

from django.db.models import Count, F, Max, Min, Q, Sum

from catalog.models import Product
from pantry.models import Stock


def summary(day):
    result = Stock.objects.aggregate(
        stocks=Count("pk", filter=Q(status=Stock.Status.ACTIVE)),
        fresh=Count("pk", filter=Q(status="active", expiry_date__gte=day)),
        expired=Count("pk", filter=Q(status="active", expiry_date__lt=day)),
        disposed=Count("pk", filter=Q(status="disposed")),
        consumed=Count("pk", filter=Q(status="consumed")),
    )
    result["products"] = Product.objects.count()
    return result


def shopping_items(day):
    products = Product.objects.with_available(day).filter(
        available_quantity__lt=F("minimum_quantity"),
    )
    # Decimal исключает ложный дефицит из-за двоичной арифметики SQLite.
    result = []
    for product in products:
        available = product.available_quantity.quantize(Decimal("0.001"))
        needed = product.minimum_quantity - available
        if needed > 0:
            result.append({
                "id": product.pk, "name": product.name, "unit": product.unit,
                "available_quantity": available,
                "minimum_quantity": product.minimum_quantity,
                "quantity": needed,
            })
    return result


def statistics_context(day, threshold):
    return {
        "summary": summary(day),
        "expiry_range": Stock.objects.active().aggregate(
            total=Count("pk"), nearest=Min("expiry_date"),
            latest=Max("expiry_date"),
        ),
        "product_totals": Product.objects.with_available(day),
        "unit_totals": Stock.objects.available_on(day).order_by().values(
            unit=F("product__unit"),
        ).annotate(quantity=Sum("quantity"), batch_count=Count("pk")),
        "batch_groups": Product.objects.annotate(
            batch_count=Count("stocks", filter=Q(stocks__status="active")),
        ).filter(batch_count__gte=threshold),
        "without_stocks": Product.objects.exclude(stocks__status="active"),
        "threshold": threshold,
    }
