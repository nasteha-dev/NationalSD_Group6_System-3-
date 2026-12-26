from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Role, User


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SlugRelatedField(slug_field="code", many=True, read_only=True)
    user_count = serializers.IntegerField(source="users.count", read_only=True)

    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "permissions", "user_count"]


class MeSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="role_code", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True, default=None)
    region_name = serializers.CharField(source="region.name", read_only=True, default=None)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "preferred_language", "role",
                  "role_name", "region", "region_name", "permissions", "must_change_password", "last_login"]
        read_only_fields = ["id", "username", "role", "region", "last_login", "must_change_password"]

    def get_permissions(self, obj):
        return obj.perm_codes()


class UserAdminSerializer(serializers.ModelSerializer):
    role_code = serializers.SlugRelatedField(source="role", slug_field="code", queryset=Role.objects.all())
    role_name = serializers.CharField(source="role.name", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True, default=None)
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "role_code", "role_name", "region",
                  "region_name", "is_active", "is_locked", "failed_login_attempts", "last_login", "date_joined",
                  "password", "preferred_language"]
        read_only_fields = ["is_locked", "failed_login_attempts", "last_login", "date_joined"]

    def validate(self, attrs):
        role = attrs.get("role") or getattr(self.instance, "role", None)
        region = attrs.get("region", getattr(self.instance, "region", None))
        if role and role.code in Role.REGION_SCOPED and not region:
            raise serializers.ValidationError({"region": "Data Entry and Regional officers must be assigned a region."})
        if role and role.code not in Role.REGION_SCOPED:
            attrs["region"] = None
        pw = attrs.get("password")
        if self.instance is None and not pw:
            raise serializers.ValidationError({"password": "A password is required for new users."})
        if pw:
            validate_password(pw)
        if attrs.get("email") and User.objects.filter(email__iexact=attrs["email"]).exclude(
                pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError({"email": "This email is already used by another account."})
        return attrs

    def create(self, validated):
        pw = validated.pop("password")
        user = User(**validated)
        user.set_password(pw)
        user.must_change_password = True
        user.save()
        return user

    def update(self, instance, validated):
        pw = validated.pop("password", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        if pw:
            instance.set_password(pw)
            instance.must_change_password = True
        instance.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField()
    new_password = serializers.CharField()

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError({"new_password": "The new password must be different."})
        validate_password(attrs["new_password"], user)
        return attrs
