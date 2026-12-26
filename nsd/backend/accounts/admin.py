from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Permission, Role, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "first_name", "last_name", "role", "region", "is_active", "is_locked")
    list_filter = ("role", "region", "is_active", "is_locked")
    fieldsets = BaseUserAdmin.fieldsets + (("NSD", {"fields": ("role", "region", "phone", "preferred_language",
                                                               "failed_login_attempts", "is_locked", "locked_at")}),)


admin.site.register(Role)
admin.site.register(Permission)
