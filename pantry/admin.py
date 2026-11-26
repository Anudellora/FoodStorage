from django.contrib import admin, messages

from .models import Stock


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "quantity", "expiry_date", "status")
    list_filter = ("status", "expiry_date", "product__unit")
    search_fields = ("product__search_name", "product__name")
    list_select_related = ("product",)
    ordering = ("expiry_date", "pk")
    list_per_page = 20
    date_hierarchy = "expiry_date"
    autocomplete_fields = ("product",)
    actions = ("dispose_selected",)

    def get_search_results(self, request, queryset, search_term):
        return queryset.filter(
            product__search_name__contains=search_term.casefold(),
        ), False

    @admin.action(description="Списать выбранные активные партии")
    def dispose_selected(self, request, queryset):
        count = queryset.active().update(status=Stock.Status.DISPOSED)
        self.message_user(
            request,
            f"Списано партий: {count}",
            messages.SUCCESS)
