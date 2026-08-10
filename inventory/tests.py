from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Order, OrderItem, Product, Vendor


class OrderItemModelTests(TestCase):
    def test_order_item_uses_product_price_when_unit_price_missing(self):
        User = get_user_model()
        buyer = User.objects.create_user(username="buyer", password="testpass123")
        vendor_user = User.objects.create_user(username="vendor", password="testpass123")
        vendor = Vendor.objects.create(user=vendor_user, business_name="Test Vendor")
        product = Product.objects.create(
            vendor=vendor,
            name="Widget",
            sku="W-001",
            price=Decimal("15.99"),
            stock=10,
        )
        order = Order.objects.create(customer=buyer)

        item = OrderItem(order=order, product=product, quantity=2)
        item.save()

        self.assertEqual(item.unit_price, Decimal("15.99"))
        self.assertEqual(item.subtotal, Decimal("31.98"))
