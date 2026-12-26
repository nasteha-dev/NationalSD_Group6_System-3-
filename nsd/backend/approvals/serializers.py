from rest_framework import serializers

from .models import ApprovalHistory, ApprovalRequest


def _name(u):
    return (u.get_full_name() or u.username) if u else None


class HistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    actor_role = serializers.CharField(source="actor.role.name", default=None, read_only=True)

    class Meta:
        model = ApprovalHistory
        fields = ["id", "action", "from_status", "to_status", "actor_name", "actor_role", "comment", "created_at"]

    def get_actor_name(self, o):
        return _name(o.actor)


class RequestListSerializer(serializers.ModelSerializer):
    request_type_display = serializers.CharField(source="get_request_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True)
    school_code = serializers.CharField(source="school.code", default=None, read_only=True)
    school_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    created_by_role = serializers.CharField(source="created_by.role.name", default=None, read_only=True)

    class Meta:
        model = ApprovalRequest
        fields = ["id", "reference", "request_type", "request_type_display", "action", "title", "status",
                  "status_display", "region", "region_name", "school", "school_code", "school_name", "target_id",
                  "created_by", "created_by_name", "created_by_role", "created_at", "updated_at", "submitted_at",
                  "decided_at"]

    def get_school_name(self, o):
        return o.school.name if o.school_id else (o.payload.get("school") or {}).get("name")

    def get_created_by_name(self, o):
        return _name(o.created_by)


class RequestDetailSerializer(RequestListSerializer):
    history = HistorySerializer(many=True, read_only=True)
    verified_by_name = serializers.SerializerMethodField()
    decided_by_name = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()
    photo = serializers.SerializerMethodField()

    def get_photo(self, o):
        return o.photo.url if o.photo else None

    class Meta(RequestListSerializer.Meta):
        fields = RequestListSerializer.Meta.fields + [
            "payload", "original", "base_version", "verified_by_name", "verified_at", "decided_by_name",
            "decision_comment", "history", "allowed_actions", "photo"]

    def get_verified_by_name(self, o):
        return _name(o.verified_by)

    def get_decided_by_name(self, o):
        return _name(o.decided_by)

    def get_allowed_actions(self, o):
        user = self.context["request"].user
        acts = []
        if o.created_by_id == user.id and o.status in ApprovalRequest.EDITABLE_STATUSES:
            acts += ["edit", "submit", "cancel"]
        if o.status == ApprovalRequest.PENDING and user.has_perm_code("request.verify") and user.region_id == o.region_id:
            acts += ["verify", "return"]
        if o.status == ApprovalRequest.REVIEW and user.has_perm_code("request.decide") and o.created_by_id != user.id:
            acts += ["approve", "return", "reject"]
        return acts
