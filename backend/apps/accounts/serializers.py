from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.rbac.models import Role, UserRole
from apps.rbac.permissions import get_user_permissions, get_user_role_codes
from .models import LoginHistory, User


class UserPublicSerializer(serializers.ModelSerializer):
    role_code = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    region_name = serializers.CharField(source="assigned_region.name", read_only=True)
    warehouse_name = serializers.CharField(source="assigned_warehouse.name", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "role_code",
            "role_name",
            "permissions",
            "organization",
            "organization_name",
            "branch",
            "assigned_region",
            "region_name",
            "assigned_warehouse",
            "warehouse_name",
            "is_active",
            "is_superuser",
            "last_login",
            "created_at",
        ]

    def get_role_code(self, obj):
        if obj.primary_role:
            return obj.primary_role.code
        return "SUPER_ADMIN" if obj.is_superuser else "CUSTOMER"

    def get_role_name(self, obj):
        if obj.primary_role:
            return obj.primary_role.name
        return "Super Admin" if obj.is_superuser else "Customer"

    def get_permissions(self, obj):
        return sorted(list(get_user_permissions(obj)))


class CustomerRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150, min_length=2)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        customer_role = Role.objects.get(code=Role.CUSTOMER)
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"],
            phone=validated_data.get("phone", ""),
            primary_role=customer_role,
            is_active=True,
        )
        UserRole.objects.get_or_create(user=user, role=customer_role)
        return user


class AdminUserCreateUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    role_code = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "password",
            "primary_role",
            "role_code",
            "organization",
            "branch",
            "assigned_region",
            "assigned_warehouse",
            "is_active",
        ]

    def validate_password(self, value):
        if value:
            validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        role_code = validated_data.pop("role_code", None)
        if role_code and not validated_data.get("primary_role"):
            validated_data["primary_role"] = Role.objects.get(code=role_code)
        if not password:
            raise serializers.ValidationError({"password": "Password is required when creating a user."})
        role = validated_data.get("primary_role")
        if role and role.code == Role.SUPER_ADMIN:
            validated_data["is_superuser"] = True
            validated_data["is_staff"] = True
        user = User.objects.create_user(password=password, **validated_data)
        if role:
            UserRole.objects.get_or_create(user=user, role=role)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        role_code = validated_data.pop("role_code", None)
        if role_code:
            validated_data["primary_role"] = Role.objects.get(code=role_code)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if password:
            instance.set_password(password)
        if instance.primary_role:
            instance.is_superuser = instance.primary_role.code == Role.SUPER_ADMIN
            instance.is_staff = instance.is_superuser
            UserRole.objects.get_or_create(user=instance, role=instance.primary_role)
        instance.save()
        return instance


class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = ["id", "email_attempted", "success", "ip_address", "user_agent", "failure_reason", "timestamp"]
