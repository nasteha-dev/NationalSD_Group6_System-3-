from rest_framework import viewsets

from accounts.rbac import HasPerm

from .models import AuditLog
from rest_framework import serializers


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ["id", "username", "action", "entity_type", "entity_id", "description", "details", "ip_address",
                  "created_at"]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [HasPerm.of("audit.view")]
    filterset_fields = {"action": ["exact"], "username": ["exact"], "entity_type": ["exact"],
                        "created_at": ["date__gte", "date__lte"]}
    search_fields = ["description", "username", "entity_id"]
