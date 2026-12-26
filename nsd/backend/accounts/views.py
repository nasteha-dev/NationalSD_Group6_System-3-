from django.conf import settings
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from audit.utils import log

from .models import Role, User
from .rbac import HasPerm
from .serializers import ChangePasswordSerializer, MeSerializer, RoleSerializer, UserAdminSerializer

GENERIC_FAIL = "Invalid email/username or password."


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def login_view(request):
    username = (request.data.get("username") or "").strip()
    password = request.data.get("password") or ""
    if not username or not password:
        return Response({"detail": "Email/username and password are required."}, status=400)

    # sign in with username OR email address
    lookup = {"email__iexact": username} if "@" in username else {"username__iexact": username}
    user = User.objects.filter(**lookup).first()
    if user and user.is_locked:
        log("LOGIN_BLOCKED", f"Login attempt on locked account {user.username}", user=user, request=request)
        return Response({"detail": "This account is locked after too many failed attempts. "
                                   "Contact the System Administrator.", "locked": True}, status=403)

    auth_user = authenticate(request, username=user.username if user else username, password=password)
    if auth_user is None:
        if user:
            user.failed_login_attempts += 1
            remaining = settings.MAX_FAILED_LOGINS - user.failed_login_attempts
            if remaining <= 0:
                user.is_locked = True
                user.locked_at = timezone.now()
                user.save(update_fields=["failed_login_attempts", "is_locked", "locked_at"])
                log("ACCOUNT_LOCKED", f"Account {user.username} locked after {user.failed_login_attempts} failed logins",
                    user=user, request=request)
                return Response({"detail": "Too many failed attempts. This account is now locked. "
                                           "Contact the System Administrator.", "locked": True}, status=403)
            user.save(update_fields=["failed_login_attempts"])
            log("LOGIN_FAILED", f"Failed login for {user.username}", user=user, request=request)
            if not user.is_active:
                return Response({"detail": GENERIC_FAIL}, status=401)
            return Response({"detail": f"{GENERIC_FAIL} {remaining} attempt(s) left before the account is locked.",
                             "remaining_attempts": remaining}, status=401)
        log("LOGIN_FAILED", f"Failed login for unknown user '{username[:40]}'", request=request, username=username[:150])
        return Response({"detail": GENERIC_FAIL}, status=401)

    if not auth_user.role_id:
        return Response({"detail": "This account has no role assigned. Contact the administrator."}, status=403)
    auth_user.failed_login_attempts = 0
    auth_user.last_login = timezone.now()
    auth_user.save(update_fields=["failed_login_attempts", "last_login"])
    refresh = RefreshToken.for_user(auth_user)
    refresh["role"] = auth_user.role_code
    log("LOGIN", f"{auth_user.username} logged in", user=auth_user, request=request)
    return Response({"access": str(refresh.access_token), "refresh": str(refresh), "user": MeSerializer(auth_user).data})


@api_view(["POST"])
def logout_view(request):
    try:
        RefreshToken(request.data.get("refresh")).blacklist()
    except (TokenError, TypeError):
        pass
    log("LOGOUT", f"{request.user.username} logged out", request=request)
    return Response({"detail": "Logged out."})


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        serializer.save()
        log("PROFILE_UPDATED", f"{self.request.user.username} updated their profile", request=self.request)


@api_view(["POST"])
def change_password(request):
    ser = ChangePasswordSerializer(data=request.data, context={"request": request})
    ser.is_valid(raise_exception=True)
    request.user.set_password(ser.validated_data["new_password"])
    request.user.must_change_password = False
    request.user.save()
    log("PASSWORD_CHANGED", f"{request.user.username} changed their password", request=request)
    return Response({"detail": "Password changed. Please sign in again."})


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.prefetch_related("permissions")
    serializer_class = RoleSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated]


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserAdminSerializer
    permission_classes = [HasPerm.of("user.manage")]
    filterset_fields = ["role__code", "region", "is_active", "is_locked"]
    search_fields = ["username", "first_name", "last_name", "email"]
    ordering_fields = ["username", "date_joined", "last_login"]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        return User.objects.select_related("role", "region")

    def perform_create(self, ser):
        u = ser.save()
        log("USER_CREATED", f"Created user {u.username} ({u.role.name})", request=self.request, entity=u,
            entity_id=u.username)

    def perform_update(self, ser):
        u = ser.save()
        log("USER_UPDATED", f"Updated user {u.username}", request=self.request, entity=u, entity_id=u.username,
            fields=[k for k in self.request.data.keys() if k != "password"])

    def destroy(self, request, *args, **kwargs):
        # Accounts are deactivated, not deleted, so audit history stays intact.
        u = self.get_object()
        if u == request.user:
            return Response({"detail": "You cannot deactivate your own account."}, status=400)
        u.is_active = False
        u.save(update_fields=["is_active"])
        log("USER_DEACTIVATED", f"Deactivated user {u.username}", request=request, entity=u, entity_id=u.username)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def unlock(self, request, pk=None):
        u = self.get_object()
        u.is_locked = False
        u.failed_login_attempts = 0
        u.locked_at = None
        u.save(update_fields=["is_locked", "failed_login_attempts", "locked_at"])
        log("ACCOUNT_UNLOCKED", f"Unlocked account {u.username}", request=request, entity=u, entity_id=u.username)
        return Response(UserAdminSerializer(u).data)
