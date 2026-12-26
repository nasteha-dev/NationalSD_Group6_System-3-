import django_filters
from django.db.models import Count, Exists, IntegerField, OuterRef, Q, Subquery, Sum
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from accounts.rbac import HasPerm
from approvals.models import ApprovalRequest
from audit.utils import log

from .models import Building, District, EnrollmentRecord, Facility, Region, School
from .scoping import scope
from .serializers import (BuildingSerializer, DistrictSerializer, EnrollmentSerializer, RegionSerializer,
                          SchoolDetailSerializer, SchoolListSerializer)


class LocationPermission(HasPerm):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.has_perm_code("location.manage")


class RegionViewSet(viewsets.ModelViewSet):
    serializer_class = RegionSerializer
    permission_classes = [LocationPermission]
    pagination_class = None
    search_fields = ["name", "code", "name_so"]

    def get_queryset(self):
        return Region.objects.annotate(school_count=Count("schools", distinct=True))

    def perform_create(self, ser):
        obj = ser.save()
        log("REGION_CREATED", f"Created region {obj.name}", request=self.request, entity=obj)

    def perform_update(self, ser):
        obj = ser.save()
        log("REGION_UPDATED", f"Updated region {obj.name}", request=self.request, entity=obj)


class DistrictViewSet(viewsets.ModelViewSet):
    serializer_class = DistrictSerializer
    permission_classes = [LocationPermission]
    pagination_class = None
    filterset_fields = ["region"]
    search_fields = ["name"]

    def get_queryset(self):
        return District.objects.select_related("region")

    def perform_create(self, ser):
        obj = ser.save()
        log("DISTRICT_CREATED", f"Created district {obj.name}", request=self.request, entity=obj)


class SchoolFilter(django_filters.FilterSet):
    condition = django_filters.CharFilter(method="filter_condition", label="Has a building with this condition")
    facility_missing = django_filters.CharFilter(method="filter_facility_missing")

    class Meta:
        model = School
        fields = ["region", "district", "school_type", "ownership", "status"]

    def filter_condition(self, qs, name, value):
        return qs.filter(buildings__condition=value).distinct()

    def filter_facility_missing(self, qs, name, value):
        return qs.exclude(facilities__facility_type=value, facilities__is_available=True)


class SchoolViewSet(viewsets.ReadOnlyModelViewSet):
    """Official (approved) school records. Changes go through /api/requests/."""

    permission_classes = [HasPerm.of("school.view")]
    filterset_class = SchoolFilter
    search_fields = ["name", "code", "village", "district__name", "region__name", "phone", "email"]
    ordering_fields = ["code", "name", "updated_at", "region__name", "latest_enrollment"]

    def get_queryset(self):
        latest = EnrollmentRecord.objects.filter(school=OuterRef("pk")).order_by("-academic_year")
        open_req = ApprovalRequest.objects.filter(school=OuterRef("pk"), status__in=ApprovalRequest.OPEN_STATUSES) \
            .values("school").annotate(c=Count("id")).values("c")
        qs = School.objects.select_related("region", "district", "approved_by").annotate(
            latest_enrollment=Subquery(latest.values("male_students")[:1], output_field=IntegerField())
            + Subquery(latest.values("female_students")[:1], output_field=IntegerField()),
            open_requests=Subquery(open_req, output_field=IntegerField()),
        )
        if self.action == "retrieve":
            qs = qs.prefetch_related("contacts", "buildings", "facilities", "enrollments")
        return scope(qs, self.request.user)

    def get_serializer_class(self):
        return SchoolDetailSerializer if self.action == "retrieve" else SchoolListSerializer

    @action(detail=False, methods=["post"], url_path="check-duplicate")
    def check_duplicate(self, request):
        from approvals.services import find_duplicates

        d = request.data
        return Response(find_duplicates(d.get("name", ""), d.get("district"), d.get("email", ""), d.get("phone", ""),
                                        exclude_school_id=d.get("exclude_school_id")))

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        school = self.get_object()
        reqs = ApprovalRequest.objects.filter(school=school).select_related("created_by", "decided_by")
        if request.user.is_region_scoped:
            reqs = reqs.filter(region_id=request.user.region_id)
        return Response([{
            "id": r.id, "reference": r.reference, "title": r.title, "status": r.status,
            "request_type": r.request_type, "action": r.action,
            "created_by": r.created_by.get_full_name() or r.created_by.username,
            "decided_by": (r.decided_by.get_full_name() or r.decided_by.username) if r.decided_by else None,
            "created_at": r.created_at, "decided_at": r.decided_at, "decision_comment": r.decision_comment,
        } for r in reqs[:100]])

    @action(detail=False, methods=["get"])
    def choices(self, request):
        from .models import Building, Facility, SchoolContact

        def c(choices):
            return [{"value": v, "label": l} for v, l in choices]

        return Response({
            "school_type": c(School.TYPE_CHOICES), "ownership": c(School.OWNERSHIP_CHOICES),
            "status": c(School.STATUS_CHOICES), "contact_role": c(SchoolContact.ROLE_CHOICES),
            "building_type": c(Building.TYPE_CHOICES), "building_condition": c(Building.CONDITION_CHOICES),
            "maintenance_status": c(Building.MAINTENANCE_CHOICES), "material": c(Building.MATERIAL_CHOICES),
            "facility_type": c(Facility.TYPE_CHOICES), "facility_condition": c(Facility.CONDITION_CHOICES),
        })


# ---------------------------------------------------------------- cross-school lists (Buildings / Facilities / Enrollment pages)

def _school_fields(obj):
    s = obj.school
    return {"school_id": s.id, "school_code": s.code, "school_name": s.name, "region": s.region.name,
            "district": s.district.name}


class BuildingListSerializer(BuildingSerializer):
    def to_representation(self, obj):
        return {**super().to_representation(obj), **_school_fields(obj)}


class EnrollmentListSerializer(EnrollmentSerializer):
    def to_representation(self, obj):
        return {**super().to_representation(obj), **_school_fields(obj)}


class BuildingViewSet(viewsets.ReadOnlyModelViewSet):
    """All approved buildings the user may see. Changes go through /api/requests/."""

    permission_classes = [HasPerm.of("school.view")]
    serializer_class = BuildingListSerializer
    filterset_fields = {"condition": ["exact"], "building_type": ["exact"], "maintenance_status": ["exact"],
                        "school__region": ["exact"], "school": ["exact"]}
    search_fields = ["name", "school__name", "school__code", "school__district__name"]
    ordering_fields = ["school__name", "name", "classrooms", "year_built", "condition"]

    def get_queryset(self):
        qs = Building.objects.select_related("school", "school__region", "school__district").order_by("school__name", "name")
        return scope(qs, self.request.user, "school__region")

    @action(detail=False, methods=["get"])
    def stats(self, request):
        qs = self.filter_queryset(self.get_queryset())
        by = dict(qs.order_by().values_list("condition").annotate(c=Count("id")))
        agg = qs.order_by().aggregate(n=Count("id"), c=Sum("classrooms"))
        return Response({"total": agg["n"] or 0, "classrooms": agg["c"] or 0,
                         "by_condition": [{"key": k, "label": l, "count": by.get(k, 0)} for k, l in Building.CONDITION_CHOICES]})


PIVOT_TYPES = ["WATER", "ELECTRICITY", "TOILETS", "INTERNET", "LIBRARY", "SCIENCE_LAB"]


class FacilityOverviewViewSet(viewsets.GenericViewSet):
    """One row per school with availability of the main facilities, plus availability percentages."""

    permission_classes = [HasPerm.of("school.view")]
    search_fields = ["name", "code", "district__name"]

    def get_queryset(self):
        qs = School.objects.select_related("region", "district").order_by("name")
        qs = scope(qs, self.request.user)
        p = self.request.query_params
        if p.get("region"):
            qs = qs.filter(region_id=p["region"])
        ft, av = p.get("facility"), p.get("available")
        if ft and av in ("yes", "no"):
            has = Facility.objects.filter(school=OuterRef("pk"), facility_type=ft, is_available=True)
            qs = qs.filter(Exists(has)) if av == "yes" else qs.exclude(Exists(has))
        return qs

    def list(self, request):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        facs = Facility.objects.filter(school__in=[s.id for s in page])
        idx = {}
        for f in facs:
            idx.setdefault(f.school_id, {})[f.facility_type] = f
        rows = []
        for s in page:
            mine = idx.get(s.id, {})
            row = {"school_id": s.id, "school_code": s.code, "school_name": s.name, "region": s.region.name,
                   "district": s.district.name}
            for t in PIVOT_TYPES:
                f = mine.get(t)
                row[t] = None if f is None else {"id": f.id, "available": f.is_available, "condition": f.condition}
            rows.append(row)
        return self.get_paginated_response(rows)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        from analytics.queries import facility_availability

        return Response(facility_availability(request.user, request.query_params.get("region")))


class EnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [HasPerm.of("school.view")]
    serializer_class = EnrollmentListSerializer
    filterset_fields = {"academic_year": ["exact"], "school__region": ["exact"], "school": ["exact"]}
    search_fields = ["school__name", "school__code", "school__district__name"]
    ordering_fields = ["academic_year", "school__name", "male_students", "female_students"]

    def get_queryset(self):
        qs = EnrollmentRecord.objects.select_related("school", "school__region", "school__district") \
            .order_by("-academic_year", "school__name")
        return scope(qs, self.request.user, "school__region")

    @action(detail=False, methods=["get"])
    def stats(self, request):
        qs = self.filter_queryset(self.get_queryset())
        years = list(scope(EnrollmentRecord.objects.all(), request.user, "school__region")
                     .values_list("academic_year", flat=True).distinct().order_by("-academic_year"))
        if not request.query_params.get("academic_year") and years:
            qs = qs.filter(academic_year=years[0])
        a = qs.aggregate(m=Sum("male_students"), f=Sum("female_students"), t=Sum("teachers"), n=Count("id"))
        m, f = a["m"] or 0, a["f"] or 0
        return Response({"academic_year": request.query_params.get("academic_year") or (years[0] if years else None),
                         "years": years, "total": m + f, "male": m, "female": f, "teachers": a["t"] or 0,
                         "records": a["n"]})
