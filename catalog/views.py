"""Каталог, карточки и формы продуктов через Django ORM."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from foodstorage.pagination import paginate
from .forms import ProductForm, ProductSearchForm
from .models import Product


def product_list(request):
    form = ProductSearchForm(request.GET)
    products = Product.objects.all()
    valid = form.is_valid()
    if valid:
        query = form.cleaned_data["q"]
        if query:
            products = products.search(query)
        ordering = {"name": "search_name", "-name": "-search_name"}
        products = products.order_by(
            ordering[form.cleaned_data["sort"] or "name"], "pk",
        )
    else:
        products = products.none()
    context = paginate(request, products)
    context.update(products=context["page_obj"], form=form,
                   query=request.GET.get("q", ""))
    return render(request, "catalog/product_list.html", context,
                  status=200 if valid else 400)


def product_detail(request, product_id=None, slug=None):
    if product_id is not None and product_id > 2**63 - 1:
        raise Http404
    product = get_object_or_404(
        Product.objects.with_available(timezone.localdate()),
        **({"slug": slug} if slug else {"pk": product_id}),
    )
    return render(request, "catalog/product_detail.html", {
        "product": product, "quantity": product.available_quantity,
        "stocks": product.stocks.all(),
        "stock_status": product.get_stock_status(product.available_quantity),
    })


@require_http_methods(["GET", "POST"])
def product_edit(request, product_id=None):
    if product_id is not None and product_id > 2**63 - 1:
        raise Http404
    product = (get_object_or_404(Product, pk=product_id)
               if product_id is not None else None)
    form = ProductForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None, instance=product,
    )
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, "Продукт сохранён.")
        return redirect(product)
    return render(request, "object_form.html", {
        "form": form,
        "title": "Изменить продукт" if product else "Новый продукт",
        "back_url": product.get_absolute_url() if product else "/products/",
        "upload": True,
    }, status=400 if request.method == "POST" else 200)
