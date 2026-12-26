"""
Read-only analytics over OFFICIAL (approved) data. Shared by the dashboard, the reports module and the AI
assistant so every part of the system reports the same numbers. Every function respects the user's region scope.
"""
from django.db.models import Count, F, Max, Q, Sum

from approvals.models import ApprovalRequest
from schools.models import Building, EnrollmentRecord, Facility, Region, School
from schools.scoping import scope


def effective_region(user, region_id=None):
    """Regional users are always limited to their own region whatever they ask for."""
    if user.is_region_scoped:
        return user.region_id
    return int(region_id) if region_id else None


def schools_qs(user, region_id=None, active_only=False):
    qs = scope(School.objects.all(), user)
    r = effective_region(user, region_id)
    if r:
        qs = qs.filter(region_id=r)
    if active_only:
        qs = qs.filter(status="ACTIVE")
    return qs


def current_academic_year(user=None, region_id=None):
    qs = EnrollmentRecord.objects.all()
    if user is not None:
        qs = qs.filter(school__in=schools_qs(user, region_id))
    return qs.aggregate(y=Max("academic_year"))["y"]


def enrollment_qs(user, region_id=None, academic_year=None):
    year = academic_year or current_academic_year(user, region_id)
    return EnrollmentRecord.objects.filter(school__in=schools_qs(user, region_id), academic_year=year), year


def kpis(user, region_id=None):
    schools = schools_qs(user, region_id)
    enr, year = enrollment_qs(user, region_id)
    agg = enr.aggregate(m=Sum("male_students"), f=Sum("female_students"), t=Sum("teachers"))
    b = Building.objects.filter(school__in=schools).aggregate(n=Count("id"), c=Sum("classrooms"))
    pending = scope(ApprovalRequest.objects.filter(status__in=ApprovalRequest.AWAITING_APPROVAL), user)
    if effective_region(user, region_id):
        pending = pending.filter(region_id=effective_region(user, region_id))
    male, female = agg["m"] or 0, agg["f"] or 0
    from django.utils import timezone

    new_year = ApprovalRequest.objects.filter(request_type="NEW_SCHOOL", status="APPROVED",
                                              decided_at__year=timezone.now().year, school__in=schools).count()
    return {
        "new_this_year": new_year,
        "total_schools": schools.count(),
        "active_schools": schools.filter(status="ACTIVE").count(),
        "total_students": male + female,
        "male_students": male,
        "female_students": female,
        "teachers": agg["t"] or 0,
        "academic_year": year,
        "regions_covered": schools.values("region").distinct().count(),
        "total_regions": Region.objects.count() if not user.is_region_scoped else 1,
        "pending_approvals": pending.count(),
        "pending_regional": pending.filter(status=ApprovalRequest.PENDING).count(),
        "pending_ministry": pending.filter(status=ApprovalRequest.REVIEW).count(),
        "buildings": b["n"] or 0,
        "classrooms": b["c"] or 0,
    }


def schools_by_region(user, region_id=None):
    schools = schools_qs(user, region_id)
    rows = schools.values("region__id", "region__name").annotate(
        schools=Count("id"),
        public=Count("id", filter=Q(ownership="PUBLIC")),
        private=Count("id", filter=Q(ownership="PRIVATE")),
    ).order_by("-schools", "region__name")
    enr, year = enrollment_qs(user, region_id)
    students = {r["school__region_id"]: (r["m"] or 0) + (r["f"] or 0) for r in
                enr.values("school__region_id").annotate(m=Sum("male_students"), f=Sum("female_students"))}
    return [{"region_id": r["region__id"], "region": r["region__name"], "schools": r["schools"],
             "public": r["public"], "private": r["private"], "students": students.get(r["region__id"], 0)}
            for r in rows]


def _choice_counts(qs, field, choices):
    labels = dict(choices)
    counts = dict(qs.values_list(field).annotate(c=Count("id")))
    return [{"key": k, "label": labels[k], "count": counts.get(k, 0)} for k in labels]


def by_ownership(user, region_id=None):
    return _choice_counts(schools_qs(user, region_id), "ownership", School.OWNERSHIP_CHOICES)


def by_type(user, region_id=None):
    return _choice_counts(schools_qs(user, region_id), "school_type", School.TYPE_CHOICES)


def building_conditions(user, region_id=None):
    qs = Building.objects.filter(school__in=schools_qs(user, region_id))
    return _choice_counts(qs, "condition", Building.CONDITION_CHOICES)


def maintenance_status(user, region_id=None):
    qs = Building.objects.filter(school__in=schools_qs(user, region_id))
    return _choice_counts(qs, "maintenance_status", Building.MAINTENANCE_CHOICES)


def enrollment_trend(user, region_id=None):
    qs = EnrollmentRecord.objects.filter(school__in=schools_qs(user, region_id))
    rows = qs.values("academic_year").annotate(male=Sum("male_students"), female=Sum("female_students"),
                                               schools=Count("school", distinct=True)).order_by("academic_year")
    return [{"academic_year": r["academic_year"], "male": r["male"], "female": r["female"],
             "total": r["male"] + r["female"], "schools_reporting": r["schools"]} for r in rows]


def enrollment_by_region(user, region_id=None, academic_year=None):
    enr, year = enrollment_qs(user, region_id, academic_year)
    rows = enr.values("school__region__name").annotate(
        male=Sum("male_students"), female=Sum("female_students"), teachers=Sum("teachers"),
        schools=Count("school")).order_by("school__region__name")
    out = []
    for r in rows:
        total = r["male"] + r["female"]
        out.append({"region": r["school__region__name"], "male": r["male"], "female": r["female"], "total": total,
                    "teachers": r["teachers"], "schools_reporting": r["schools"],
                    "pupil_teacher_ratio": round(total / r["teachers"], 1) if r["teachers"] else None})
    return sorted(out, key=lambda x: -x["total"]), year


def facility_availability(user, region_id=None):
    schools = schools_qs(user, region_id)
    total = schools.count()
    avail = dict(Facility.objects.filter(school__in=schools, is_available=True)
                 .values_list("facility_type").annotate(c=Count("school", distinct=True)))
    labels = dict(Facility.TYPE_CHOICES)
    return [{"key": k, "label": labels[k], "schools_with": avail.get(k, 0), "total_schools": total,
             "percent": round(100 * avail.get(k, 0) / total, 1) if total else 0} for k in labels]


def recent_updates(user, region_id=None, limit=8):
    qs = schools_qs(user, region_id).select_related("region", "district").order_by("-approved_at", "-updated_at")[:limit]
    return [{"id": s.id, "code": s.code, "name": s.name, "region": s.region.name, "district": s.district.name,
             "version": s.version, "approved_at": s.approved_at} for s in qs]


def approvals_by_status(user, region_id=None):
    qs = scope(ApprovalRequest.objects.all(), user)
    r = effective_region(user, region_id)
    if r:
        qs = qs.filter(region_id=r)
    labels = dict(ApprovalRequest.STATUS_CHOICES)
    counts = dict(qs.values_list("status").annotate(c=Count("id")))
    return [{"key": k, "label": labels[k], "count": counts.get(k, 0)} for k in labels if k != "DRAFT"]


def schools_with_condition(user, conditions=("POOR", "CRITICAL"), region_id=None, limit=50):
    qs = schools_qs(user, region_id).filter(buildings__condition__in=conditions).annotate(
        affected=Count("buildings", filter=Q(buildings__condition__in=conditions)),
        critical=Count("buildings", filter=Q(buildings__condition="CRITICAL")),
    ).select_related("region", "district").order_by("-critical", "-affected", "name").distinct()
    return [{"code": s.code, "name": s.name, "region": s.region.name, "district": s.district.name,
             "affected_buildings": s.affected, "critical_buildings": s.critical} for s in qs[:limit]], qs.count()


def dashboard(user, region_id=None):
    enr_region, year = enrollment_by_region(user, region_id)
    return {
        "scope": {"region_id": effective_region(user, region_id),
                  "region_name": Region.objects.filter(pk=effective_region(user, region_id)).values_list("name", flat=True).first()},
        "kpis": kpis(user, region_id),
        "schools_by_region": schools_by_region(user, region_id),
        "ownership": by_ownership(user, region_id),
        "school_types": by_type(user, region_id),
        "building_conditions": building_conditions(user, region_id),
        "maintenance_status": maintenance_status(user, region_id),
        "enrollment_trend": enrollment_trend(user, region_id),
        "enrollment_by_region": enr_region,
        "facilities": facility_availability(user, region_id),
        "recent_updates": recent_updates(user, region_id),
        "approvals": approvals_by_status(user, region_id),
    }
