"""Каталог продуктов: ORM-модель и запросы ПР9–ПР10."""
from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class ProductQuerySet(models.QuerySet):
    def search(self, text):
        return self.filter(search_name__contains=text.strip().casefold())

    def with_available(self, day):
        return self.annotate(
            available_quantity=models.Sum(
                "stocks__quantity",
                filter=models.Q(stocks__status="active",
                                stocks__expiry_date__gte=day),
                default=Decimal("0"),
            ),
            batch_count=models.Count(
                "stocks", filter=models.Q(stocks__status="active"),
            ),
        )


class Product(models.Model):
    name = models.CharField("Название", max_length=120)
    search_name = models.CharField(max_length=240, unique=True, editable=False)
    unit = models.CharField("Единица измерения", max_length=20)
    minimum_quantity = models.DecimalField(
        "Минимальный запас", max_digits=12, decimal_places=3,
        default=0, validators=[MinValueValidator(0)],
    )
    slug = models.SlugField("Адрес", max_length=160, unique=True, blank=True)
    image = models.ImageField("Фото", upload_to="products/", blank=True)
    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["search_name", "pk"]
        verbose_name = "Продукт"
        verbose_name_plural = "Продукты"
        constraints = [models.CheckConstraint(
            condition=models.Q(minimum_quantity__gte=0),
            name="product_minimum_nonnegative",
        )]

    def clean(self):
        super().clean()
        self.name = self.name.strip()
        self.unit = self.unit.strip()
        if not self.name:
            raise ValidationError({"name": "Введите название продукта."})
        if not self.unit:
            raise ValidationError({"unit": "Введите единицу измерения."})
        self.search_name = self.name.casefold()
        if Product.objects.exclude(pk=self.pk).filter(
            search_name=self.search_name,
        ).exists():
            raise ValidationError({"name": "Такой продукт уже существует."})
        if self.pk:
            previous = Product.objects.filter(pk=self.pk).first()
            if (previous and previous.unit != self.unit
                    and self.stocks.exists()):
                raise ValidationError({
                    "unit": "Нельзя менять единицу у продукта с партиями.",
                })

    def save(self, *args, **kwargs):
        self.name = self.name.strip()
        self.unit = self.unit.strip()
        self.search_name = self.name.casefold()
        if not self.slug:
            # ASCII slug, в том числе для русских названий; адрес стабилен.
            base = slugify(self.name) or "product"
            self.slug = f"{base[:110]}-{uuid4().hex[:12]}"
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "search_name", "slug",
            }
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:detail_slug", kwargs={"slug": self.slug})

    def get_stock_status(self, quantity):
        if quantity == 0:
            return "Запас отсутствует"
        if quantity < self.minimum_quantity:
            return "Запас нужно пополнить"
        return "Запаса достаточно"

    def __str__(self):
        return self.name
