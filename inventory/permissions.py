from rest_framework import permissions


class IsVendorOwner(permissions.BasePermission):
    """Vendors can only manage their own products. Read access is open to everyone."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return hasattr(request.user, "vendor_profile") and obj.vendor_id == request.user.vendor_profile.id


class IsOrderOwnerOrVendorStaff(permissions.BasePermission):
    """Customers can only see/act on their own orders."""

    def has_object_permission(self, request, view, obj):
        return obj.customer_id == request.user.id or request.user.is_staff