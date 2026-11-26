from django.urls import path

from . import views


app_name = "pantry"
urlpatterns = [
    path("", views.stock_list, name="list"),
    path("available/", views.available, name="available"),
    path("expiring/", views.expiring, name="expiring"),
    path("new/", views.stock_edit, name="create"),
    path("<int:stock_id>/edit/", views.stock_edit, name="edit"),
    path("<int:stock_id>/consume/", views.stock_consume, name="consume"),
    path("<int:stock_id>/dispose/", views.stock_dispose, name="dispose"),
    path("<int:stock_id>/", views.stock_detail, name="detail"),
]
