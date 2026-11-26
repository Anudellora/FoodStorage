from django.contrib import admin

from pantry.models import Stock
from .forms import ProductForm
from .models import Product


class StockInline(admin.TabularInline):
    model = Stock
    extra = 0
    fields = ("quantity", "expiry_date", "status")
    show_change_link = True


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm
    list_display = ("name", "unit", "minimum_quantity")
    list_filter = ("unit",)
    search_fields = ("name", "search_name")
    ordering = ("search_name",)
    list_per_page = 20
    readonly_fields = ("slug",)
    inlines = (StockInline,)

    def get_search_results(self, request, queryset, search_term):
        return queryset.search(search_term), False


admin.site.site_header = "FoodStorage — управление кладовой"
admin.site.site_title = "FoodStorage"
admin.site.index_title = "Продукты и запасы"
