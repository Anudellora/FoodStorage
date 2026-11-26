"""Общие стили форм и корректная обработка параметров GET."""
from django import forms


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class AvailableForm(StyledFormMixin, forms.Form):
    date = forms.DateField(
        label="Дата проверки", input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}),
        error_messages={"invalid": "Укажите дату в формате ГГГГ-ММ-ДД."},
    )


class StatisticsForm(forms.Form):
    min_batches = forms.IntegerField(
        min_value=0, max_value=100000, required=False)
