"""Role-based access control catalogue. Synced into the database after every migrate."""
from rest_framework.permissions import BasePermission

PERMISSIONS = {
    "school.view": "View school records",
    "school.propose": "Create and edit draft change requests (schools, contacts, buildings, facilities, enrollment)",
    "request.submit": "Submit draft requests for approval",
    "request.verify": "Verify / return regional submissions (Regional Officer)",
    "request.decide": "Approve, return or reject submissions (Ministry Officer)",
    "dashboard.view": "View dashboards and analytics",
    "report.view": "View reports",
    "report.export": "Export reports to PDF / Excel",
    "chatbot.use": "Use the AI assistant",
    "user.manage": "Manage user accounts and roles",
    "audit.view": "View the audit log",
    "location.manage": "Manage regions and districts",
}

COMMON = ["school.view", "dashboard.view", "report.view", "report.export", "chatbot.use"]

ROLE_PERMISSIONS = {
    "DATA_ENTRY": COMMON + ["school.propose", "request.submit"],
    "REGIONAL": COMMON + ["school.propose", "request.submit", "request.verify"],
    "MINISTRY": COMMON + ["request.decide"],
    "ADMIN": COMMON + ["user.manage", "audit.view", "location.manage"],
}

ROLE_DESCRIPTIONS = {
    "DATA_ENTRY": ("Data Entry Officer", "Enter and correct draft data for the assigned region"),
    "REGIONAL": ("Regional Officer", "Submit and verify regional school records"),
    "MINISTRY": ("Ministry Officer", "Approve / return / reject submissions; national view"),
    "ADMIN": ("System Administrator", "Accounts and access policies"),
}


def sync_roles(**kwargs):
    from .models import Permission, Role

    perms = {}
    for code, name in PERMISSIONS.items():
        perms[code], _ = Permission.objects.update_or_create(code=code, defaults={"name": name})
    for code, (name, desc) in ROLE_DESCRIPTIONS.items():
        role, _ = Role.objects.update_or_create(code=code, defaults={"name": name, "description": desc})
        role.permissions.set([perms[p] for p in ROLE_PERMISSIONS[code]])


class HasPerm(BasePermission):
    """Usage: permission_classes = [HasPerm.of("school.view")]"""

    required = None

    @classmethod
    def of(cls, *codes):
        return type(f"HasPerm_{'_'.join(c.replace('.', '_') for c in codes)}", (cls,), {"required": codes})

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return any(user.has_perm_code(c) for c in (self.required or ()))
