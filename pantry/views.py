"""Фильтрация, статистика и изменение запасов через ORM и Django Forms."""
from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from foodstorage.forms import AvailableForm, StatisticsForm
from foodstorage.pagination import paginate
from foodstorage.queries import shopping_items, statistics_context
from .forms import (ConsumeForm, DisposeForm, SORT_FIELDS, StockFilterForm,
                    StockForm)
from .models import Stock


def find_stock(stock_id):
    if stock_id > 2**63 - 1:
        raise Http404
    return get_object_or_404(Stock.objects.with_product(), pk=stock_id)


def stock_list(request):
    form = StockFilterForm(request.GET)
    stocks = Stock.objects.with_product()
    valid = form.is_valid()
    if valid:
        data = form.cleaned_data
        state = data["status"] or "active"
        if state != "all":
            stocks = stocks.filter(status=state)
        if data["product"]:
            stocks = stocks.filter(product=data["product"])
        if data["date"]:
            stocks = stocks.available_on(data["date"])
        if data["q"]:
            query = data["q"].casefold()
            stocks = stocks.filter(Q(product__search_name__contains=query)
                                   | Q(product__unit__icontains=query))
        stocks = stocks.order_by(*SORT_FIELDS[data["sort"] or "expiry"])
    else:
        stocks = stocks.none()
    context = paginate(request, stocks)
    context.update(stocks=context["page_obj"], form=form,
                   today=timezone.localdate())
    return render(request, "pantry/stock_list.html", context,
                  status=200 if valid else 400)


def stock_detail(request, stock_id):
    return render(request, "pantry/stock_detail.html", {
        "stock": find_stock(stock_id), "today": timezone.localdate(),
        "consume_form": ConsumeForm(), "dispose_form": DisposeForm(),
    })


def available(request):
    form = AvailableForm(request.GET if request.GET else None)
    context = {"form": form, "stocks": [], "searched": False}
    valid = form.is_valid() if form.is_bound else True
    if form.is_bound and valid:
        day = form.cleaned_data["date"]
        context.update(stocks=Stock.objects.available_on(day).with_product(),
                       today=day, searched=True)
    return render(request, "pantry/available.html", context,
                  status=200 if valid else 400)


def expiring(request):
    today = timezone.localdate()
    return render(request, "pantry/expiring.html", {
        "stocks": Stock.objects.active().filter(
            expiry_date__lte=today + timedelta(days=3),
        ).with_product(), "today": today,
    })


def shopping(request):
    today = timezone.localdate()
    return render(request, "pantry/shopping.html", {
        "items": shopping_items(today), "today": today,
    })


def statistics(request):
    form = StatisticsForm(request.GET)
    if not form.is_valid():
        return render(request, "pantry/statistics.html", {
            "error": "Введите целое число партий от 0 до 100000.",
        }, status=400)
    threshold = form.cleaned_data["min_batches"]
    return render(request, "pantry/statistics.html", statistics_context(
        timezone.localdate(), 1 if threshold is None else threshold,
    ))


@require_http_methods(["GET", "POST"])
@transaction.atomic
def stock_edit(request, stock_id=None):
    stock = find_stock(stock_id) if stock_id is not None else None
    form = StockForm(request.POST if request.method == "POST" else None,
                     instance=stock)
    if request.method == "POST" and form.is_valid():
        if stock is None:
            stock = form.save()
        else:
            # Не перезаписывать партию, закрытую другим запросом.
            changed = Stock.objects.filter(pk=stock.pk).active().update(
                product=form.cleaned_data["product"],
                quantity=form.cleaned_data["quantity"],
                expiry_date=form.cleaned_data["expiry_date"],
            )
            if not changed:
                form.add_error(None, "Партия уже закрыта.")
                return render(request, "object_form.html", {
                    "form": form, "title": "Изменить партию",
                    "back_url": stock.get_absolute_url(),
                }, status=400)
        messages.success(request, "Партия сохранена.")
        return redirect(stock)
    return render(request, "object_form.html", {
        "form": form, "title": "Изменить партию" if stock else "Новая партия",
        "back_url": stock.get_absolute_url() if stock else "/stocks/",
    }, status=400 if request.method == "POST" else 200)


@require_POST
def stock_consume(request, stock_id):
    stock = find_stock(stock_id)
    form = ConsumeForm(request.POST)
    if form.is_valid():
        try:
            stock.consume(form.cleaned_data["quantity"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Расход сохранён.")
            return redirect(stock)
    return render(request, "object_form.html", {
        "form": form, "title": "Расход партии",
        "back_url": stock.get_absolute_url(),
    }, status=400)


@require_POST
def stock_dispose(request, stock_id):
    stock = find_stock(stock_id)
    form = DisposeForm(request.POST)
    if form.is_valid():
        try:
            stock.dispose()
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(
                request, "Партия списана. Запись сохранена в истории.")
            return redirect(stock)
    return render(request, "object_form.html", {
        "form": form, "title": "Списание партии",
        "back_url": stock.get_absolute_url(),
    }, status=400)
