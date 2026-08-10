from django.db import transaction
from rest_framework import serializers

from .models import Order, OrderItem, Product, Vendor


class VendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ["id", "business_name", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class ProductSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "vendor", "name", "sku", "price", "stock",
            "low_stock_threshold", "is_active", "is_low_stock",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "vendor", "created_at", "updated_at"]

    def validate_sku(self, value):
        qs = Product.objects.filter(sku=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A product with this SKU already exists.")
        return value


class OrderItemInputSerializer(serializers.Serializer):
    """Used only for accepting {product_id, quantity} pairs when creating an order."""

    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "quantity", "unit_price", "subtotal"]
        read_only_fields = ["id", "unit_price", "product_name", "subtotal"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    # write-only input for creating an order in one shot
    item_list = OrderItemInputSerializer(many=True, write_only=True)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "customer", "status", "items", "item_list",
            "total_amount", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "customer", "status", "created_at", "updated_at"]

    def validate_item_list(self, value):
        if not value:
            raise serializers.ValidationError("An order needs at least one item.")
        seen = set()
        for entry in value:
            if entry["product_id"] in seen:
                raise serializers.ValidationError("Duplicate product in item_list.")
            seen.add(entry["product_id"])
        return value

    @transaction.atomic
    def create(self, validated_data):
        item_list = validated_data.pop("item_list")
        customer = self.context["request"].user

        order = Order.objects.create(customer=customer)

        for entry in item_list:
            product = Product.objects.select_for_update().get(
                pk=entry["product_id"], is_active=True
            )
            order_item = OrderItem.objects.create(
                order=order,
                product=product,
                quantity=entry["quantity"],
                unit_price=product.price,
            )
            order_item.reduce_stock()  # raises ValueError -> caught by view as 400

        return order