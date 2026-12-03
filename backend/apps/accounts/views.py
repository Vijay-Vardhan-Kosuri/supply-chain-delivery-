from datetime import timedelta
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.exceptions import get_client_ip, log_audit
from apps.rbac.permissions import require_permissions, require_super_admin
from apps.shipments.models import CustomerProfile
from .models import LoginHistory, PasswordResetToken, User
from .serializers import (
    AdminUserCreateUpdateSerializer,
    CustomerRegisterSerializer,
    LoginHistorySerializer,
    UserPublicSerializer,
)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or ""
        ip = get_client_ip(request)
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:250]

        if not email or not password:
            return Response({"detail": "Email and password are required."}, status=status.HTTP_400_BAD_REQUEST)

        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user and existing_user.is_locked:
            LoginHistory.objects.create(
                user=existing_user,
                email_attempted=email,
                success=False,
                ip_address=ip,
                user_agent=ua,
                failure_reason="Account temporarily locked due to failed attempts",
            )
            return Response(
                {"detail": "Account temporarily locked due to repeated failed login attempts. Try again later."},
                status=status.HTTP_423_LOCKED,
            )

        user = authenticate(request, username=email, password=password)
        if not user:
            if existing_user:
                existing_user.failed_login_attempts += 1
                if existing_user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                    existing_user.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
                existing_user.save(update_fields=["failed_login_attempts", "locked_until"])

            LoginHistory.objects.create(
                user=existing_user,
                email_attempted=email,
                success=False,
                ip_address=ip,
                user_agent=ua,
                failure_reason="Invalid credentials",
            )
            log_audit(
                request=request,
                actor=existing_user,
                action="FAILED_LOGIN",
                resource_type="Authentication",
                description=f"Failed login attempt for {email}",
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            LoginHistory.objects.create(
                user=user,
                email_attempted=email,
                success=False,
                ip_address=ip,
                user_agent=ua,
                failure_reason="Account deactivated",
            )
            return Response({"detail": "This account has been deactivated."}, status=status.HTTP_403_FORBIDDEN)

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = timezone.now()
        user.last_login_ip = ip
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login", "last_login_ip"])

        refresh = RefreshToken.for_user(user)
        LoginHistory.objects.create(user=user, email_attempted=email, success=True, ip_address=ip, user_agent=ua)
        log_audit(
            request=request,
            actor=user,
            action="LOGIN",
            resource_type="Authentication",
            resource_id=str(user.id),
            description=f"User {user.email} signed in successfully",
        )

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserPublicSerializer(user).data,
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        log_audit(
            request=request,
            action="LOGOUT",
            resource_type="Authentication",
            resource_id=str(request.user.id),
            description=f"User {request.user.email} signed out",
        )
        return Response({"detail": "Logged out successfully."})


class RegisterCustomerView(APIView):
    """
    Public registration endpoint strictly restricted to the CUSTOMER role.
    Super Admin and internal staff accounts cannot be created via public registration.
    """
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = CustomerRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        CustomerProfile.objects.get_or_create(
            user=user,
            defaults={
                "company_name": request.data.get("company_name", ""),
                "default_city": request.data.get("city", "Delhi NCR"),
                "default_address": request.data.get("address", ""),
            },
        )
        log_audit(
            request=request,
            actor=user,
            action="CREATE",
            resource_type="CustomerAccount",
            resource_id=str(user.id),
            description=f"Customer self-registered: {user.email}",
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserPublicSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MeProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserPublicSerializer(request.user).data)

    def patch(self, request):
        allowed_fields = ["full_name", "phone"]
        for field in allowed_fields:
            if field in request.data:
                setattr(request.user, field, request.data[field])
        request.user.save()
        log_audit(
            request=request,
            action="UPDATE",
            resource_type="UserProfile",
            resource_id=str(request.user.id),
            description=f"Updated own profile ({request.user.email})",
        )
        return Response(UserPublicSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current = request.data.get("current_password") or ""
        new_pw = request.data.get("new_password") or ""
        if not request.user.check_password(current):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        validate_password(new_pw, request.user)
        request.user.set_password(new_pw)
        request.user.save()
        log_audit(
            request=request,
            action="UPDATE",
            resource_type="Password",
            resource_id=str(request.user.id),
            description="User changed password",
        )
        return Response({"detail": "Password updated successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        token_val = None
        if user:
            reset_obj = PasswordResetToken.create_for_user(user)
            token_val = str(reset_obj.token)
            log_audit(
                request=request,
                actor=user,
                action="UPDATE",
                resource_type="PasswordReset",
                resource_id=str(user.id),
                description=f"Password reset token issued for {email}",
            )
        # Do not leak whether email exists in production; in local dev mode include reset_token_preview when DEBUG
        from django.conf import settings
        payload = {"detail": "If an active account matches that email, password reset instructions have been generated."}
        if settings.DEBUG and token_val:
            payload["dev_reset_token"] = token_val
        return Response(payload)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token_str = request.data.get("token")
        new_pw = request.data.get("new_password") or ""
        if not token_str or not new_pw:
            return Response({"detail": "Reset token and new password are required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            reset_obj = PasswordResetToken.objects.select_related("user").get(token=token_str)
        except (PasswordResetToken.DoesNotExist, ValueError):
            return Response({"detail": "Invalid password reset token."}, status=status.HTTP_400_BAD_REQUEST)

        if not reset_obj.is_valid:
            return Response({"detail": "Password reset token has expired or already been used."}, status=status.HTTP_400_BAD_REQUEST)

        validate_password(new_pw, reset_obj.user)
        reset_obj.user.set_password(new_pw)
        reset_obj.user.failed_login_attempts = 0
        reset_obj.user.locked_until = None
        reset_obj.user.save()
        reset_obj.used = True
        reset_obj.save(update_fields=["used"])
        return Response({"detail": "Password has been reset successfully. You can now log in."})


class LoginHistoryView(generics.ListAPIView):
    serializer_class = LoginHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or (user.primary_role and user.primary_role.code == "SUPER_ADMIN"):
            return LoginHistory.objects.all()[:200]
        return LoginHistory.objects.filter(user=user)[:50]


class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("primary_role", "organization", "branch", "assigned_region", "assigned_warehouse").all()
    filterset_fields = ["is_active", "primary_role__code", "organization"]
    search_fields = ["email", "full_name", "phone"]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return AdminUserCreateUpdateSerializer
        return UserPublicSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("users.view")()]
        return [IsAuthenticated(), require_super_admin()()]

    def perform_create(self, serializer):
        u = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="User", resource_id=str(u.id), description=f"Admin created user {u.email} with role {u.primary_role.code if u.primary_role else 'N/A'}")

    def perform_update(self, serializer):
        u = serializer.save()
        log_audit(request=self.request, action="UPDATE", resource_type="User", resource_id=str(u.id), description=f"Admin updated user {u.email}")

    def destroy(self, request, *args, **kwargs):
        target = self.get_object()
        if target.id == request.user.id:
            return Response({"detail": "You cannot delete your own active Super Admin account."}, status=status.HTTP_400_BAD_REQUEST)
        log_audit(request=request, action="DELETE", resource_type="User", resource_id=str(target.id), description=f"Admin deleted user {target.email}")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        target = self.get_object()
        if target.id == request.user.id:
            return Response({"detail": "Cannot deactivate your own account."}, status=status.HTTP_400_BAD_REQUEST)
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        log_audit(request=request, action="UPDATE", resource_type="User", resource_id=str(target.id), description=f"Toggled active={target.is_active} for {target.email}")
        return Response(UserPublicSerializer(target).data)
