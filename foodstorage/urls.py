"""Маршрутизация верхнего уровня."""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("homepage.urls")),
    path("products/", include("catalog.urls")),
    path("stocks/", include("pantry.urls")),
]
handler404 = "homepage.views.page_not_found"
