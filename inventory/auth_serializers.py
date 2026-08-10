from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "password_confirm"]
        read_only_fields = ["id"]

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)  # hashes it — never store raw passwords
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    """Read-only view of the logged-in user, e.g. for a /api/auth/me/ endpoint."""

    is_vendor = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "is_vendor"]

    def get_is_vendor(self, obj):
        return hasattr(obj, "vendor_profile")