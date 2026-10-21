from django.urls import path

from . import views


app_name = "pantry"
urlpatterns = [
    path("", views.stock_list, name="list"),
    path("<int:stock_id>/", views.stock_detail, name="detail"),
]
