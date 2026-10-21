"""Начальный веб-слой ПР5: HTML и HttpResponse."""

from django.http import HttpResponse
from django.utils.html import escape


def page(title, content):
    bootstrap = (
        "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/"
        "dist/css/bootstrap.min.css"
    )
    return f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — FoodStorage</title>
<link rel="stylesheet" href="{bootstrap}"></head><body>
<nav class="nav container"><a class="nav-link" href="/">Главная</a>
<a class="nav-link" href="/products/">Продукты</a>
<a class="nav-link" href="/stocks/">Партии</a></nav>
<main class="container py-4">{content}</main></body></html>'''


def index(request):
    return HttpResponse(page("Главная", '''
<h1>FoodStorage</h1><p>Домашние запасы под контролем.</p>
<p>Каталог продуктов, партии и сроки годности.</p>
<a class="btn btn-primary" href="/products/">Открыть каталог</a>'''))


def page_not_found(request, exception):
    return HttpResponse(page("Страница не найдена", '''
<h1>404 — страница не найдена</h1>
<p>Проверьте адрес или вернитесь на главную.</p>
<a href="/">На главную</a>'''), status=404)
