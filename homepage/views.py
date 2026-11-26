"""Главная страница со сводкой через ORM и общий обработчик 404."""

from django.shortcuts import render
from django.utils import timezone

from foodstorage.queries import summary


def index(request):
    today = timezone.localdate()
    return render(request, "homepage/index.html", {
        "summary": summary(today),
    })


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
