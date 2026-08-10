"""
Usage: python manage.py seed_demo_data
প্রতিবার migrate/db reset করার পর manual test করতে করতে register/login বারবার
না করার জন্য — এক কমান্ডে vendor + customer + কয়েকটা product বানিয়ে দেয়।
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from inventory.models import Product, Vendor

User = get_user_model()


class Command(BaseCommand):
    help = "Seed the DB with a demo vendor, customer, and a few products."

    @transaction.atomic
    def handle(self, *args, **options):
        vendor_user, created = User.objects.get_or_create(
            username="vendor1", defaults={"email": "vendor1@test.com"}
        )
        if created:
            vendor_user.set_password("StrongPass123")
            vendor_user.save()
            self.stdout.write(self.style.SUCCESS("Created user: vendor1 / StrongPass123"))

        customer_user, created = User.objects.get_or_create(
            username="customer1", defaults={"email": "customer1@test.com"}
        )
        if created:
            customer_user.set_password("StrongPass123")
            customer_user.save()
            self.stdout.write(self.style.SUCCESS("Created user: customer1 / StrongPass123"))

        vendor, _ = Vendor.objects.get_or_create(
            user=vendor_user, defaults={"business_name": "Demo Electronics Shop"}
        )

        demo_products = [
            {"name": "Wireless Mouse", "sku": "SKU-MOUSE-01", "price": "799.00", "stock": 25},
            {"name": "Mechanical Keyboard", "sku": "SKU-KB-01", "price": "3499.00", "stock": 3},
            {"name": "USB-C Hub", "sku": "SKU-HUB-01", "price": "1299.00", "stock": 0},
        ]
        for data in demo_products:
            Product.objects.get_or_create(sku=data["sku"], defaults={**data, "vendor": vendor})

        self.stdout.write(self.style.SUCCESS(
            f"Seed complete. vendor1/StrongPass123 (vendor), customer1/StrongPass123 (customer), "
            f"{len(demo_products)} products — including one out-of-stock and one low-stock, "
            f"so you can test stock-related edge cases too."
        ))