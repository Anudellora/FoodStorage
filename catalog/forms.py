from django import forms

from foodstorage.forms import StyledFormMixin
from .models import Product


class ProductForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "unit", "minimum_quantity", "image"]
        help_texts = {
            "minimum_quantity": "Желаемый запас в указанной единице."}

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "Изображение должно быть не больше 5 МБ.")
        return image


class ProductSearchForm(StyledFormMixin, forms.Form):
    q = forms.CharField(
        label="Название продукта",
        max_length=120,
        required=False)
    sort = forms.ChoiceField(label="Порядок", required=False, choices=[
        ("name", "По названию"), ("-name", "По названию в обратном порядке"),
    ])
