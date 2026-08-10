"""
pip install pytest pytest-django
এই ফাইল ঠিকভাবে চালানোর জন্য project root-এ একটা pytest.ini / pyproject.toml-এ লাগবে:

    [pytest]
    DJANGO_SETTINGS_MODULE = core.settings
    python_files = test_*.py

তারপর: pytest inventory/tests/test_flow.py -v
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from inventory.models import Product, Vendor

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def vendor_user(db):
    user = User.objects.create_user(username="vendor1", password="StrongPass123")
    vendor = Vendor.objects.create(user=user, business_name="Test Shop")
    return user, vendor


@pytest.fixture
def customer_user(db):
    return User.objects.create_user(username="customer1", password="StrongPass123")


@pytest.fixture
def product(vendor_user):
    _, vendor = vendor_user
    return Product.objects.create(
        vendor=vendor, name="Test Product", sku="SKU-TEST-01", price="100.00", stock=10
    )


def login(api_client, username, password):
    response = api_client.post(
        "/api/auth/login/", {"username": username, "password": password}, format="json"
    )
    assert response.status_code == 200, response.data
    return response.data["access"]


class TestAuthFlow:
    def test_register_creates_user(self, api_client, db):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser",
                "email": "new@test.com",
                "password": "StrongPass123",
                "password_confirm": "StrongPass123",
            },
            format="json",
        )
        assert response.status_code == 201
        assert User.objects.filter(username="newuser").exists()

    def test_register_fails_on_password_mismatch(self, api_client, db):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser2",
                "email": "new2@test.com",
                "password": "StrongPass123",
                "password_confirm": "WrongPass",
            },
            format="json",
        )
        assert response.status_code == 400

    def test_me_requires_authentication(self, api_client):
        response = api_client.get("/api/auth/me/")
        assert response.status_code == 401

    def test_me_returns_current_user(self, api_client, customer_user):
        token = login(api_client, "customer1", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = api_client.get("/api/auth/me/")
        assert response.status_code == 200
        assert response.data["username"] == "customer1"


class TestProductPermissions:
    def test_anonymous_can_list_products(self, api_client, product):
        response = api_client.get("/api/products/")
        assert response.status_code == 200

    def test_customer_cannot_edit_others_product(self, api_client, customer_user, product):
        token = login(api_client, "customer1", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = api_client.patch(f"/api/products/{product.id}/", {"price": "1.00"}, format="json")
        # customer has no vendor_profile at all -> should be forbidden, not 500
        assert response.status_code in (403, 404)


class TestOrderFlow:
    def test_order_reduces_stock(self, api_client, customer_user, product):
        assert product.stock == 10
        token = login(api_client, "customer1", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        response = api_client.post(
            "/api/orders/",
            {"item_list": [{"product_id": product.id, "quantity": 3}]},
            format="json",
        )
        assert response.status_code == 201, response.data

        product.refresh_from_db()
        assert product.stock == 7

    def test_order_fails_when_stock_insufficient(self, api_client, customer_user, product):
        token = login(api_client, "customer1", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        response = api_client.post(
            "/api/orders/",
            {"item_list": [{"product_id": product.id, "quantity": 999}]},
            format="json",
        )
        assert response.status_code == 400
        product.refresh_from_db()
        assert product.stock == 10  # unchanged — nothing should be deducted on failure

    def test_customer_cannot_see_others_orders(self, api_client, customer_user, product):
        token = login(api_client, "customer1", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        api_client.post(
            "/api/orders/", {"item_list": [{"product_id": product.id, "quantity": 1}]}, format="json"
        )

        other_user = User.objects.create_user(username="customer2", password="StrongPass123")
        other_token = login(api_client, "customer2", "StrongPass123")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {other_token}")

        response = api_client.get("/api/orders/")
        assert response.status_code == 200
        assert len(response.data["results"]) == 0