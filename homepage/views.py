"""Главная страница со сводкой из SQLite и общий обработчик 404."""

from django.shortcuts import render
from django.utils import timezone

from db.database import select


def index(request):
    today = timezone.localdate().isoformat()
    return render(request, "homepage/index.html", {
        "summary": select("summary", (today, today))[0],
    })


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
