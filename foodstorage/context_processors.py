from catalog.models import Product


def inventory_context(request):
    return {"catalog_product_count": Product.objects.count()}
