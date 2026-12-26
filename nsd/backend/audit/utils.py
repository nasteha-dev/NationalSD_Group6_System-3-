from .models import AuditLog


def client_ip(request):
    if request is None:
        return None
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")) or None


def log(action, description, user=None, request=None, entity=None, entity_type="", entity_id="", **details):
    if user is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        user = request.user
    if entity is not None:
        entity_type = entity_type or entity.__class__.__name__
        entity_id = entity_id or str(getattr(entity, "reference", None) or getattr(entity, "code", None) or entity.pk)
    return AuditLog.objects.create(
        user=user if (user and user.pk) else None,
        username=getattr(user, "username", "") or details.pop("username", ""),
        action=action, description=description[:255], entity_type=entity_type, entity_id=str(entity_id),
        details=details, ip_address=client_ip(request),
    )
