from django.urls import path

from . import views
from pantry import views as pantry_views


app_name = "homepage"
urlpatterns = [
    path("", views.index, name="index"),
    path("shopping/", pantry_views.shopping, name="shopping"),
    path("statistics/", pantry_views.statistics, name="statistics"),
]
