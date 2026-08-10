from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Order, Product, Vendor
from .permissions import IsOrderOwnerOrVendorStaff, IsVendorOwner
from .serializers import OrderSerializer, ProductSerializer, VendorSerializer


class VendorViewSet(viewsets.ModelViewSet):
    queryset = Vendor.objects.filter(is_active=True)
    serializer_class = VendorSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsVendorOwner]
    filterset_fields = ["is_active"]
    search_fields = ["name", "sku"]

    def get_queryset(self):
        qs = Product.objects.select_related("vendor").filter(is_active=True)
        # simple ?q= search without extra dependencies
        query = self.request.query_params.get("q")
        if query:
            qs = qs.filter(Q(name__icontains=query) | Q(sku__icontains=query))
        return qs

    def perform_create(self, serializer):
        vendor = getattr(self.request.user, "vendor_profile", None)
        if vendor is None:
            raise ValidationError("Only users with a vendor profile can create products.")
        serializer.save(vendor=vendor)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsOrderOwnerOrVendorStaff]
    http_method_names = ["get", "post", "head"]  # orders aren't edited after creation here

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Order.objects.prefetch_related("items__product").all()
        return Order.objects.prefetch_related("items__product").filter(customer=user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = serializer.save()
        except ValueError as exc:
            # raised by OrderItem.reduce_stock() on insufficient stock
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(order).data, status=status.HTTP_201_CREATED)