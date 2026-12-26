from rest_framework import serializers

from .models import Building, District, EnrollmentRecord, Facility, Region, School, SchoolContact

# ------------------------------------------------------------------ read serializers


class RegionSerializer(serializers.ModelSerializer):
    school_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Region
        fields = ["id", "code", "name", "name_so", "capital", "school_count"]


class DistrictSerializer(serializers.ModelSerializer):
    region_name = serializers.CharField(source="region.name", read_only=True)

    class Meta:
        model = District
        fields = ["id", "name", "region", "region_name"]


class ContactSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = SchoolContact
        fields = ["id", "full_name", "role", "role_display", "phone", "email", "is_primary"]


class BuildingSerializer(serializers.ModelSerializer):
    building_type_display = serializers.CharField(source="get_building_type_display", read_only=True)
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)
    maintenance_status_display = serializers.CharField(source="get_maintenance_status_display", read_only=True)
    material_display = serializers.CharField(source="get_material_display", read_only=True)

    class Meta:
        model = Building
        fields = ["id", "name", "building_type", "building_type_display", "material", "material_display",
                  "classrooms", "floors", "year_built", "condition", "condition_display", "maintenance_status",
                  "maintenance_status_display", "last_inspection_date", "notes"]


class FacilitySerializer(serializers.ModelSerializer):
    facility_type_display = serializers.CharField(source="get_facility_type_display", read_only=True)
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)

    class Meta:
        model = Facility
        fields = ["id", "facility_type", "facility_type_display", "is_available", "quantity", "condition",
                  "condition_display", "notes"]


class EnrollmentSerializer(serializers.ModelSerializer):
    total_students = serializers.IntegerField(read_only=True)

    class Meta:
        model = EnrollmentRecord
        fields = ["id", "academic_year", "male_students", "female_students", "total_students",
                  "students_with_disability", "teachers"]


class SchoolListSerializer(serializers.ModelSerializer):
    region_name = serializers.CharField(source="region.name", read_only=True)
    district_name = serializers.CharField(source="district.name", read_only=True)
    school_type_display = serializers.CharField(source="get_school_type_display", read_only=True)
    ownership_display = serializers.CharField(source="get_ownership_display", read_only=True)
    latest_enrollment = serializers.IntegerField(read_only=True, required=False)
    open_requests = serializers.IntegerField(read_only=True, required=False)
    photo = serializers.SerializerMethodField()

    def get_photo(self, obj):
        return obj.photo.url if obj.photo else None  # relative /media/... URL

    class Meta:
        model = School
        fields = ["id", "code", "name", "school_type", "school_type_display", "ownership", "ownership_display",
                  "region", "region_name", "district", "district_name", "village", "status", "phone", "email",
                  "latitude", "longitude", "latest_enrollment", "open_requests", "updated_at", "approved_at", "photo"]


class SchoolDetailSerializer(SchoolListSerializer):
    contacts = ContactSerializer(many=True, read_only=True)
    buildings = BuildingSerializer(many=True, read_only=True)
    facilities = FacilitySerializer(many=True, read_only=True)
    enrollments = EnrollmentSerializer(many=True, read_only=True)
    approved_by_name = serializers.SerializerMethodField()

    class Meta(SchoolListSerializer.Meta):
        fields = SchoolListSerializer.Meta.fields + [
            "address", "established_year", "version", "created_at", "approved_by_name",
            "contacts", "buildings", "facilities", "enrollments"]

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() or obj.approved_by.username if obj.approved_by_id else None


# ------------------------------------------------------------------ proposal (payload) serializers
# These validate data placed in an ApprovalRequest. They are never .save()d directly.


class SchoolProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ["name", "school_type", "ownership", "region", "district", "village", "address", "latitude",
                  "longitude", "phone", "email", "established_year", "status"]
        validators = []  # duplicate checks are done by approvals.services.find_duplicates

    def validate_name(self, value):
        value = " ".join(value.split())
        if len(value) < 3:
            raise serializers.ValidationError("School name must have at least 3 characters.")
        return value

    def validate(self, attrs):
        region = attrs.get("region") or getattr(self.instance, "region", None)
        district = attrs.get("district") or getattr(self.instance, "district", None)
        if region and district and district.region_id != region.id:
            raise serializers.ValidationError({"district": f"District '{district.name}' is not in region '{region.name}'."})
        lat, lon = attrs.get("latitude"), attrs.get("longitude")
        if (lat is None) != (lon is None):
            raise serializers.ValidationError({"latitude": "Provide both latitude and longitude, or neither."})
        if not attrs.get("phone") and not attrs.get("email") and not self.context.get("has_contacts"):
            raise serializers.ValidationError({"phone": "Provide a school phone, an email, or at least one contact."})
        return attrs


class ContactProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolContact
        fields = ["full_name", "role", "phone", "email", "is_primary"]


class BuildingProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields = ["name", "building_type", "material", "classrooms", "floors", "year_built", "condition",
                  "maintenance_status", "last_inspection_date", "notes"]

    def validate(self, attrs):
        if attrs.get("condition") in ("POOR", "CRITICAL") and attrs.get("maintenance_status") in ("NONE", "COMPLETED"):
            raise serializers.ValidationError(
                {"maintenance_status": "A building in poor or critical condition must have a maintenance status of "
                                       "Needed, Scheduled or In progress."})
        return attrs


class FacilityProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Facility
        fields = ["facility_type", "is_available", "quantity", "condition", "notes"]

    def validate(self, attrs):
        if not attrs.get("is_available", True):
            attrs["quantity"] = 0
            attrs["condition"] = "NOT_FUNCTIONAL"
        return attrs


class EnrollmentProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = EnrollmentRecord
        fields = ["academic_year", "male_students", "female_students", "students_with_disability", "teachers"]

    def validate(self, attrs):
        y = attrs.get("academic_year", "")
        if y and int(y[5:]) != int(y[:4]) + 1:
            raise serializers.ValidationError({"academic_year": "Second year must follow the first, e.g. 2025-2026."})
        total = attrs.get("male_students", 0) + attrs.get("female_students", 0)
        if attrs.get("students_with_disability", 0) > total:
            raise serializers.ValidationError({"students_with_disability": "Cannot exceed total students."})
        if total > 20000:
            raise serializers.ValidationError({"male_students": "Total enrollment looks unrealistic (> 20,000)."})
        return attrs


PROPOSAL_SERIALIZERS = {
    "CONTACT": (ContactProposalSerializer, SchoolContact, ContactSerializer, "contacts"),
    "BUILDING": (BuildingProposalSerializer, Building, BuildingSerializer, "buildings"),
    "FACILITY": (FacilityProposalSerializer, Facility, FacilitySerializer, "facilities"),
    "ENROLLMENT": (EnrollmentProposalSerializer, EnrollmentRecord, EnrollmentSerializer, "enrollments"),
}
