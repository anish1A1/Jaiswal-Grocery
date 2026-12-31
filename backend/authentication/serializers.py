import re
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from .models import UserAddress

User = get_user_model()


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("977") and len(digits) == 13:
        digits = digits[3:]
    if len(digits) != 10 or not digits.startswith("9"):
        raise serializers.ValidationError("Enter a valid 10-digit mobile number (e.g. 98XXXXXXXX).")
    return digits


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "phone",
            "full_name",
            "address",
            "is_staff",
            "created_at",
        ]
        read_only_fields = ["id", "phone", "is_staff", "created_at"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["phone", "full_name", "address", "password", "confirm_password"]
        extra_kwargs = {
            "address": {"required": False, "allow_blank": True},
        }

    def validate_phone(self, value):
        cleaned = normalize_phone(value)
        if User.objects.filter(phone=cleaned).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return cleaned

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        return User.objects.create_user(
            phone=validated_data["phone"],
            full_name=validated_data["full_name"].strip(),
            password=validated_data["password"],
            address=validated_data.get("address", ""),
        )

    # to_representation() customizes the final JSON output returned by a DRF serializer—here, it automatically generates JWT access and refresh tokens and bundles them with the user's profile data right after registration (or login).
    
    def to_representation(self, instance):
        refresh = RefreshToken.for_user(instance)
        return {
            "user": UserSerializer(instance).data,
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        }


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        # Normalize phone input before authenticating
        username_field = self.username_field
        if username_field in attrs:
            attrs[username_field] = normalize_phone(attrs[username_field])

        data = super().validate(attrs)
        return {
            "user": UserSerializer(self.user).data,
            "tokens": {
                "refresh": data["refresh"],
                "access": data["access"],
            },
        }


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=6)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value


class UserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        fields = [
            "id",
            "label",
            "recipient_name",
            "recipient_phone",
            "ward_or_area",
            "street_address",
            "landmark",
            "is_default",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_recipient_phone(self, value):
        return normalize_phone(value)

    def create(self, validated_data):
        user = self.context["request"].user
        with transaction.atomic():
            # First address automatically becomes default
            if not UserAddress.objects.filter(user=user).exists():
                validated_data["is_default"] = True
            elif validated_data.get("is_default"):
                UserAddress.objects.filter(user=user, is_default=True).update(is_default=False)
            return UserAddress.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        with transaction.atomic():
            if validated_data.get("is_default"):
                UserAddress.objects.filter(user=instance.user, is_default=True).exclude(
                    pk=instance.pk
                ).update(is_default=False)
            return super().update(instance, validated_data)
        
        


"""

Serializers (backend/authentication/serializers.py)

• clean_phone helper: Strips spaces, dashes, and +977 / 977 prefixes so phone numbers always store cleanly in one consistent format.
• RegisterSerializer: Validates password strength using Django's built-in password validators, creates the user via User.objects.create_user(), and attaches access and refresh JWT tokens to the response.
• UserAddressSerializer: Automatically toggles is_default=False on a user's other addresses when a new default address is saved or updated.
"""

