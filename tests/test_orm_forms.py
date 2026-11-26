"""Регрессии ПР9–ПР11: ORM, перенос, формы, история, админка и медиа."""
import io
import sqlite3
from datetime import date, timedelta
from decimal import Decimal

import pytest
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.db import connection

from catalog.forms import ProductForm
from catalog.models import Product
from foodstorage.queries import shopping_items, statistics_context, summary
from pantry.forms import StockForm
from pantry.models import Stock

pytestmark = pytest.mark.django_db
TODAY = date(2026, 11, 26)


@pytest.fixture
def sample(monkeypatch):
    monkeypatch.setattr("django.utils.timezone.localdate", lambda: TODAY)
    product = Product.objects.create(
        name="Молоко", unit="л", minimum_quantity=5)
    stock = Stock.objects.create(product=product, quantity=2,
                                 expiry_date=TODAY + timedelta(days=3))
    return product, stock


def test_product_unique_name_slug_and_protected_relation(sample):
    product, stock = sample
    original_slug = product.slug
    duplicate = Product(name=" мОЛОКО ", unit="л", minimum_quantity=1)
    with pytest.raises(ValidationError):
        duplicate.full_clean()
    product.name = "Овсяное молоко"
    product.save()
    assert product.slug == original_slug
    assert stock.product_id == product.pk
    with pytest.raises(ProtectedError):
        product.delete()
    assert product.stocks.get().pk == stock.pk


def test_unit_change_cannot_reinterpret_existing_stock(sample):
    product, _ = sample
    form = ProductForm({"name": product.name, "unit": "кг",
                        "minimum_quantity": 1}, instance=product)
    assert not form.is_valid()
    assert "unit" in form.errors


def test_crud_and_orm_constraints(sample):
    product, _ = sample
    stock = Stock.objects.create(
        product=product,
        quantity=1,
        expiry_date=TODAY)
    Stock.objects.filter(pk=stock.pk).update(quantity=3)
    assert Stock.objects.get(pk=stock.pk).quantity == 3
    stock.delete()
    assert not Stock.objects.filter(pk=stock.pk).exists()
    with pytest.raises(IntegrityError), transaction.atomic():
        Stock.objects.create(product=product, quantity=0, expiry_date=TODAY)


def test_history_excluded_from_available_and_statistics(sample):
    product, active = sample
    closed = Stock.objects.create(
        product=product,
        quantity=20,
        expiry_date=TODAY)
    closed.dispose()
    used = Stock.objects.create(
        product=product,
        quantity=10,
        expiry_date=TODAY)
    used.consume(Decimal("10"))
    expired = Stock.objects.create(product=product, quantity=50,
                                   expiry_date=TODAY - timedelta(days=1))
    assert set(Stock.objects.available_on(TODAY)) == {active}
    assert list(Stock.objects.expired_on(TODAY)) == [expired]
    assert summary(TODAY) == {
        "products": 1, "stocks": 2, "fresh": 1, "expired": 1,
        "disposed": 1, "consumed": 1,
    }
    assert shopping_items(TODAY)[0]["quantity"] == Decimal("3")
    assert Stock.objects.count() == 4
    stats = statistics_context(TODAY, 2)
    assert list(stats["batch_groups"])[0].batch_count == 2


def test_decimal_stock_does_not_create_false_shopping_item():
    product = Product.objects.create(
        name="Мука", unit="кг", minimum_quantity="0.3")
    for quantity in ("0.1", "0.2"):
        Stock.objects.create(
            product=product,
            quantity=quantity,
            expiry_date=TODAY)
    assert shopping_items(TODAY) == []


def test_consume_does_not_overdraw_with_stale_instances(sample):
    _, stock = sample
    stale = Stock.objects.get(pk=stock.pk)
    stock.consume(Decimal("1.5"))
    with pytest.raises(ValidationError):
        stale.consume(Decimal("1"))
    stale.refresh_from_db()
    assert stale.quantity == Decimal("0.5")
    stale.consume(Decimal("0.5"))
    assert stale.status == Stock.Status.CONSUMED
    with pytest.raises(ValidationError):
        stale.dispose()


def test_related_products_do_not_cause_n_plus_one(sample):
    product, _ = sample
    for _ in range(5):
        Stock.objects.create(product=product, quantity=1, expiry_date=TODAY)
    with CaptureQueriesContext(connection) as captured:
        names = [stock.product.name for stock in Stock.objects.with_product()]
    assert len(names) == 6
    assert len(captured) == 1


def test_forms_create_edit_and_keep_existing_id(client, sample):
    product, stock = sample
    response = client.post("/stocks/new/", {
        "product": product.pk, "quantity": "3.250", "expiry_date": TODAY,
    })
    assert response.status_code == 302
    assert Stock.objects.count() == 2
    response = client.post(f"/stocks/{stock.pk}/edit/", {
        "product": product.pk, "quantity": "1.125", "expiry_date": TODAY,
    })
    assert response.status_code == 302
    stock.refresh_from_db()
    assert stock.quantity == Decimal("1.125")
    assert Stock.objects.count() == 2
    # Несколько реальных партий одного продукта на одну дату допустимы.
    assert Stock.objects.filter(
        product=product,
        expiry_date=TODAY).count() == 2


@pytest.mark.parametrize("quantity,expiry", [
    ("0", "2027-01-01"), ("-1", "2027-01-01"),
    ("2", "2020-01-01"), ("2", "2026-02-30"),
    ("NaN", "2027-01-01"),
])
def test_bad_stock_form_does_not_save(client, sample, quantity, expiry):
    product, _ = sample
    response = client.post("/stocks/new/", {
        "product": product.pk, "quantity": quantity, "expiry_date": expiry,
    })
    assert response.status_code == 400
    assert Stock.objects.count() == 1
    assert b'role="alert"' in response.content


def test_unchanged_historical_date_can_be_edited(sample):
    product, stock = sample
    stock.expiry_date = TODAY - timedelta(days=5)
    stock.save()
    form = StockForm({"product": product.pk, "quantity": 3,
                      "expiry_date": stock.expiry_date}, instance=stock)
    assert form.is_valid(), form.errors


def test_get_cannot_consume_dispose_and_post_needs_csrf(sample):
    _, stock = sample
    client = Client(enforce_csrf_checks=True)
    for action in ("dispose", "consume"):
        url = f"/stocks/{stock.pk}/{action}/"
        assert client.get(url).status_code == 405
        assert client.post(
            url, {
                "confirm": "on", "quantity": 1}).status_code == 403
    stock.refresh_from_db()
    assert stock.quantity == 2 and stock.status == "active"
    client.get(stock.get_absolute_url())
    token = client.cookies["csrftoken"].value
    assert client.post(f"/stocks/{stock.pk}/dispose/", {
        "confirm": "on", "csrfmiddlewaretoken": token,
    }).status_code == 302
    stock.refresh_from_db()
    assert stock.status == "disposed"


def test_closed_stock_cannot_be_edited(client, sample):
    product, stock = sample
    stock.dispose()
    response = client.post(f"/stocks/{stock.pk}/edit/", {
        "product": product.pk, "quantity": 100, "expiry_date": TODAY,
    })
    assert response.status_code == 400
    stock.refresh_from_db()
    assert stock.quantity == 2


@pytest.mark.parametrize("path", [
    "/stocks/999/edit/", "/products/999/edit/", "/products/item/missing/",
    "/stocks/9999999999999999999999/edit/",
])
def test_missing_edit_and_slug_returns_404(client, path):
    assert client.get(path).status_code == 404


def test_search_filter_sort_and_pagination_together(client, sample):
    product, _ = sample
    for _ in range(22):
        Stock.objects.create(product=product, quantity=1, expiry_date=TODAY)
    response = client.get("/stocks/", {
        "product": product.pk, "q": "МОЛ", "sort": "-expiry", "page": 2,
        "status": "active",
    })
    assert response.status_code == 200
    assert response.context["page_obj"].number == 2
    assert response.context["page_obj"].paginator.count == 23
    assert len(response.context["stocks"]) == 10
    assert f"product={product.pk}" in response.context["page_query"]
    assert "sort=-expiry" in response.context["page_query"]
    for page in ("oops", "999999", "-1"):
        assert client.get("/stocks/", {"page": page}).status_code == 200
    for params in ({"sort": "__bad"}, {"product": "999999"}, {"date": "bad"}):
        assert client.get("/stocks/", params).status_code == 400


def test_product_create_duplicate_edit_and_slug(client, sample):
    product, _ = sample
    assert client.get(product.get_absolute_url()).status_code == 200
    data = {"name": "Рис", "unit": "кг", "minimum_quantity": "0.500"}
    response = client.post("/products/new/", data)
    assert response.status_code == 302
    assert Product.objects.get(name="Рис").minimum_quantity == Decimal("0.5")
    data["name"] = " рис "
    assert client.post("/products/new/", data).status_code == 400
    data["name"] = "Молоко"
    data["unit"] = "л"
    assert client.post(
        f"/products/{product.pk}/edit/", data).status_code == 302


def image_upload():
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), "green").save(buffer, format="PNG")
    return SimpleUploadedFile("product.png", buffer.getvalue(), "image/png")


def test_image_upload_replace_and_invalid_file(
        client, sample, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    product, _ = sample
    url = f"/products/{product.pk}/edit/"
    data = {"name": product.name, "unit": product.unit, "minimum_quantity": 5}
    assert client.post(
        url, {**data, "image": image_upload()}).status_code == 302
    product.refresh_from_db()
    assert (tmp_path / product.image.name).is_file()
    old_name = product.image.name
    assert product.image.url.encode() in client.get(
        product.get_absolute_url()).content
    assert client.post(
        url, {**data, "image": image_upload()}).status_code == 302
    product.refresh_from_db()
    assert product.image.name != old_name
    bad = SimpleUploadedFile("bad.png", b"not an image", "image/png")
    assert client.post(url, {**data, "image": bad}).status_code == 400


def test_admin_lists_inline_search_and_image(
        client, sample, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    user = get_user_model().objects.create_superuser(
        "teacher", password="test-only",
    )
    client.force_login(user)
    product, stock = sample
    for path in ("/admin/", "/admin/catalog/product/", "/admin/pantry/stock/",
                 f"/admin/catalog/product/{product.pk}/change/",
                 f"/admin/pantry/stock/{stock.pk}/change/"):
        assert client.get(path).status_code == 200
    response = client.get("/admin/catalog/product/", {"q": "МОЛ"})
    assert product.name.encode() in response.content
    response = client.get(f"/admin/catalog/product/{product.pk}/change/")
    assert b"stocks-TOTAL_FORMS" in response.content
    assert b'name="image"' in response.content


def test_import_preserves_source_and_refuses_second_run(tmp_path):
    source = tmp_path / "legacy.sqlite"
    with sqlite3.connect(source) as conn:
        conn.executescript('''
            CREATE TABLE products(id, name, unit, minimum_quantity);
            CREATE TABLE stocks(id, product_id, quantity, expiry_date);
            INSERT INTO products VALUES(17, 'Рис', 'кг', 1);
            INSERT INTO stocks VALUES(42, 17, 2.5, '2026-01-01');
        ''')
    before = source.read_bytes()
    call_command("import_legacy", source=source)
    assert Product.objects.get(pk=17).name == "Рис"
    assert Stock.objects.get(pk=42).product_id == 17
    assert source.read_bytes() == before
    with pytest.raises(CommandError):
        call_command("import_legacy", source=source)
    assert Stock.objects.count() == 1


def test_bad_import_rolls_back_every_record(tmp_path):
    source = tmp_path / "invalid.sqlite"
    with sqlite3.connect(source) as conn:
        conn.executescript('''
            CREATE TABLE products(id, name, unit, minimum_quantity);
            CREATE TABLE stocks(id, product_id, quantity, expiry_date);
            INSERT INTO products VALUES(1, 'Рис', 'кг', 1);
            INSERT INTO stocks VALUES(1, 999, 2, '2027-01-01');
        ''')
    with pytest.raises(CommandError):
        call_command("import_legacy", source=source)
    assert not Product.objects.exists()
    assert not Stock.objects.exists()


def test_fractional_consumption_can_finish_exactly(sample):
    _, stock = sample
    stock.quantity = Decimal("0.300")
    stock.save()
    stock.consume(Decimal("0.100"))
    assert stock.quantity == Decimal("0.200")
    stock.consume(Decimal("0.200"))
    assert stock.quantity == 0
    assert stock.status == "consumed"


def test_admin_dispose_action_preserves_rows(client, sample):
    _, stock = sample
    user = get_user_model().objects.create_superuser(
        "admin-test", password="test",
    )
    client.force_login(user)
    response = client.post("/admin/pantry/stock/", {
        "action": "dispose_selected", "_selected_action": [stock.pk],
    })
    assert response.status_code == 302
    stock.refresh_from_db()
    assert stock.status == "disposed"


def test_fixture_round_trip(tmp_path):
    call_command("loaddata", "demo_inventory", verbosity=0)
    output = tmp_path / "inventory.json"
    call_command("dumpdata", "catalog", "pantry", output=str(output), indent=2)
    before = list(Stock.objects.values_list("pk", "product_id", "quantity"))
    Stock.objects.all().delete()
    Product.objects.all().delete()
    call_command("loaddata", str(output), verbosity=0)
    assert list(
        Stock.objects.values_list(
            "pk",
            "product_id",
            "quantity")) == before
