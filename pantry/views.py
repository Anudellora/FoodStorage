"""Партии, поиск по дате, покупки и SQL-статистика."""

from datetime import date, timedelta

from django.shortcuts import render
from django.utils import timezone

from db.database import select
from db.inventory import get_shopping_list, get_stocks, stock_from_row


def stock_list(request):
    return render(request, "pantry/stock_list.html", {
        "stocks": get_stocks(), "today": timezone.localdate(),
    })


def stock_detail(request, stock_id):
    rows = (select("stock_detail", (stock_id,))
            if stock_id <= 2**63 - 1 else [])
    stock = stock_from_row(rows[0]) if rows else None
    return render(request, "pantry/stock_detail.html", {
        "stock": stock, "today": timezone.localdate(),
    }, status=200 if stock else 404)


def available(request):
    value = request.GET.get("date", "")
    context = {"selected_date": value, "stocks": [], "searched": False}
    if value:
        try:
            selected = date.fromisoformat(value)
            if selected.isoformat() != value:
                raise ValueError
        except ValueError:
            context["error"] = "Укажите дату в формате ГГГГ-ММ-ДД."
            return render(
                request, "pantry/available.html", context, status=400,
            )
        context.update({
            "stocks": get_stocks("available", (value,)),
            "today": selected, "searched": True,
        })
    return render(request, "pantry/available.html", context)


def expiring(request):
    today = timezone.localdate()
    cutoff = today + timedelta(days=3)
    return render(request, "pantry/expiring.html", {
        "stocks": get_stocks("urgent", (cutoff.isoformat(),)),
        "today": today,
    })


def shopping(request):
    today = timezone.localdate()
    return render(request, "pantry/shopping.html", {
        "items": get_shopping_list(today), "today": today,
    })


def statistics(request):
    today = timezone.localdate().isoformat()
    try:
        threshold = int(request.GET.get("min_batches", "1"))
        if not 0 <= threshold <= 100000:
            raise ValueError
    except ValueError:
        return render(request, "pantry/statistics.html", {
            "error": "Введите целое число партий от 0 до 100000.",
        }, status=400)
    return render(request, "pantry/statistics.html", {
        "summary": select("summary", (today, today))[0],
        "expiry_range": select("expiry_range")[0],
        "product_totals": select("product_totals", (today,)),
        "unit_totals": select("unit_totals", (today,)),
        "batch_groups": select("batch_groups", (threshold,)),
        "without_stocks": select("without_stocks"),
        "threshold": threshold,
    })
