from decimal import Decimal

from django import forms
from django.utils import timezone

from catalog.models import Product
from foodstorage.forms import StyledFormMixin
from .models import Stock


SORT_FIELDS = {
    "expiry": ("expiry_date", "pk"),
    "-expiry": ("-expiry_date", "pk"),
    "product": ("product__search_name", "expiry_date", "pk"),
    "quantity": ("quantity", "pk"),
}


class StockFilterForm(StyledFormMixin, forms.Form):
    q = forms.CharField(label="Название или единица", max_length=120,
                        required=False)
    product = forms.ModelChoiceField(label="Продукт", required=False,
                                     queryset=Product.objects.all())
    date = forms.DateField(label="Пригодно на дату", required=False,
                           widget=forms.DateInput(attrs={"type": "date"}))
    status = forms.ChoiceField(label="Состояние", required=False, choices=[
        ("active", "В запасе"), ("all", "Вся история"),
        ("disposed", "Списана"), ("consumed", "Израсходована"),
    ])
    sort = forms.ChoiceField(label="Сортировка", required=False, choices=[
        ("expiry", "Ближайший срок"), ("-expiry", "Дальний срок"),
        ("product", "По продукту"), ("quantity", "По количеству"),
    ])


class StockForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Stock
        fields = ["product", "quantity", "expiry_date"]
        widgets = {"expiry_date": forms.DateInput(
            format="%Y-%m-%d", attrs={"type": "date"},
        )}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_expiry = self.instance.expiry_date

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity <= 0:
            raise forms.ValidationError("Количество должно быть больше нуля.")
        return quantity

    def clean_expiry_date(self):
        day = self.cleaned_data["expiry_date"]
        # Исторические просроченные партии можно править без смены даты.
        if day < timezone.localdate() and (
            not self.instance.pk or day != self.original_expiry
        ):
            raise forms.ValidationError(
                "Новая дата срока годности уже прошла.")
        return day

    def clean(self):
        data = super().clean()
        if self.instance.pk and self.instance.status != Stock.Status.ACTIVE:
            raise forms.ValidationError(
                "Закрытую партию нельзя редактировать.")
        return data


class ConsumeForm(StyledFormMixin, forms.Form):
    quantity = forms.DecimalField(
        label="Сколько израсходовать", min_value=Decimal("0.001"),
        max_digits=12, decimal_places=3,
    )


class DisposeForm(forms.Form):
    confirm = forms.BooleanField(label="Подтверждаю списание партии")
