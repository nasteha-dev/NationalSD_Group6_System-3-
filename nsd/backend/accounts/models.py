from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class Permission(models.Model):
    """A single system permission, e.g. 'approval.decide'."""

    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "nsd_permissions"
        ordering = ["code"]

    def __str__(self):
        return self.code


class Role(models.Model):
    DATA_ENTRY = "DATA_ENTRY"
    REGIONAL = "REGIONAL"
    MINISTRY = "MINISTRY"
    ADMIN = "ADMIN"
    CODES = [
        (DATA_ENTRY, "Data Entry Officer"),
        (REGIONAL, "Regional Officer"),
        (MINISTRY, "Ministry Officer"),
        (ADMIN, "System Administrator"),
    ]
    # Roles whose data is limited to their assigned region
    REGION_SCOPED = (DATA_ENTRY, REGIONAL)

    code = models.CharField(max_length=20, choices=CODES, unique=True)
    name = models.CharField(max_length=60)
    description = models.CharField(max_length=255, blank=True)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)

    class Meta:
        db_table = "nsd_roles"
        ordering = ["id"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username, password=None, **extra):
        if not username:
            raise ValueError("Username is required")
        email = self.normalize_email(extra.pop("email", ""))
        user = self.model(username=username, email=email, **extra)
        user.set_password(password)  # PBKDF2 hashing by Django
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if "role" not in extra:
            extra["role"] = Role.objects.filter(code=Role.ADMIN).first()
        return self.create_user(username, password, **extra)


class User(AbstractUser):
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True, related_name="users")
    region = models.ForeignKey("schools.Region", on_delete=models.PROTECT, null=True, blank=True,
                               related_name="officers", help_text="Required for Data Entry and Regional officers")
    phone = models.CharField(max_length=30, blank=True)
    preferred_language = models.CharField(max_length=2, choices=[("en", "English"), ("so", "Somali")], default="en")
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    must_change_password = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    class Meta:
        db_table = "nsd_users"
        ordering = ["username"]

    # ---- helpers used all over the system
    @property
    def role_code(self):
        return self.role.code if self.role_id else None

    @property
    def is_region_scoped(self):
        return self.role_code in Role.REGION_SCOPED

    def has_perm_code(self, code):
        if not self.is_active or self.is_locked or not self.role_id:
            return False
        return self.role.permissions.filter(code=code).exists()

    def perm_codes(self):
        if not self.role_id:
            return []
        return list(self.role.permissions.values_list("code", flat=True))
