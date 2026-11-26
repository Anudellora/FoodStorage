"""Партии и жизненный цикл запасов; история списаний сохраняется."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.functions import Round
from django.urls import reverse


class StockQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status="active")

    def disposed(self):
        return self.filter(status="disposed")

    def consumed(self):
        return self.filter(status="consumed")

    def available_on(self, day):
        return self.active().filter(expiry_date__gte=day)

    def expired_on(self, day):
        return self.active().filter(expiry_date__lt=day)

    def with_product(self):
        return self.select_related("product")


class Stock(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "В запасе"
        DISPOSED = "disposed", "Списана"
        CONSUMED = "consumed", "Израсходована"

    product = models.ForeignKey(
        "catalog.Product", verbose_name="Продукт", on_delete=models.PROTECT,
        related_name="stocks",
    )
    quantity = models.DecimalField(
        "Количество", max_digits=12, decimal_places=3,
        validators=[MinValueValidator(Decimal("0"))],
    )
    expiry_date = models.DateField("Годен до", db_index=True)
    status = models.CharField(
        "Состояние", max_length=12, choices=Status.choices,
        default=Status.ACTIVE, db_index=True,
    )
    objects = StockQuerySet.as_manager()

    class Meta:
        ordering = ["expiry_date", "pk"]
        verbose_name = "Партия"
        verbose_name_plural = "Партии"
        constraints = [models.CheckConstraint(
            condition=(
                models.Q(status="active", quantity__gt=0)
                | models.Q(status="disposed", quantity__gte=0)
                | models.Q(status="consumed", quantity=0)
            ), name="stock_status_quantity_consistent",
        )]

    def clean(self):
        super().clean()
        if self.quantity is None:
            return
        if self.status == self.Status.ACTIVE and self.quantity <= 0:
            raise ValidationError(
                {"quantity": "Запас должен быть больше нуля."})
        if self.status == self.Status.CONSUMED and self.quantity != 0:
            raise ValidationError(
                {"quantity": "У израсходованной партии остаток 0."})

    def dispose(self):
        # Условный UPDATE не позволяет повторно списать закрытую партию.
        changed = Stock.objects.filter(pk=self.pk).active().update(
            status=self.Status.DISPOSED,
        )
        if not changed:
            raise ValidationError("Партия уже закрыта.")
        self.refresh_from_db()

    def consume(self, amount):
        if amount <= 0:
            raise ValidationError("Количество должно быть больше нуля.")
        changed = Stock.objects.filter(
            pk=self.pk, quantity__gte=amount,
        ).active().update(
            quantity=Round(models.F("quantity") - amount, precision=3),
            status=models.Case(
                models.When(quantity=amount,
                            then=models.Value(self.Status.CONSUMED)),
                default=models.Value(self.Status.ACTIVE),
            ),
        )
        if not changed:
            raise ValidationError(
                "Недостаточно запаса или партия уже закрыта.")
        self.refresh_from_db()

    def get_absolute_url(self):
        return reverse("pantry:detail", kwargs={"stock_id": self.pk})

    def __str__(self):
        return f"Партия №{self.pk}: {self.product.name}"
