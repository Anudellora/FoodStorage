from django.urls import path

from . import views


app_name = "catalog"
urlpatterns = [
    path("", views.product_list, name="list"),
    path("new/", views.product_edit, name="create"),
    path("<int:product_id>/edit/", views.product_edit, name="edit"),
    path("item/<slug:slug>/", views.product_detail, name="detail_slug"),
    path("<int:product_id>/", views.product_detail, name="detail"),
]
