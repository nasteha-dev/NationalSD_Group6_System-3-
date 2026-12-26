"""
Safe, validated database tools for the AI assistant.

The language model NEVER writes SQL. It can only call these functions with typed arguments.
Each tool:  * reads OFFICIAL approved records only (pending requests are only counted, never shown as data)
            * enforces the user's region scope
            * returns plain JSON facts + an optional `display` block for the UI (stats cards or a table)
            * never returns personal contact details of individuals
"""
import difflib
import re

from django.db.models import Q

from analytics import queries
from approvals.models import ApprovalRequest
from schools.models import Building, District, Facility, Region, School
from schools.scoping import scope

from .knowledge import search_knowledge

REGION_ALIASES = {
    "benadir": "Banaadir", "banadir": "Banaadir", "mogadishu": "Banaadir", "muqdisho": "Banaadir", "xamar": "Banaadir",
    "middle shabelle": "Middle Shabelle", "shabeellaha dhexe": "Middle Shabelle", "shabelle dhexe": "Middle Shabelle",
    "lower shabelle": "Lower Shabelle", "shabeellaha hoose": "Lower Shabelle", "shabelle hoose": "Lower Shabelle",
    "middle juba": "Middle Juba", "jubbada dhexe": "Middle Juba", "jubada dhexe": "Middle Juba",
    "lower juba": "Lower Juba", "jubbada hoose": "Lower Juba", "jubada hoose": "Lower Juba",
    "woqooyi galbeed": "Woqooyi Galbeed", "waqooyi galbeed": "Woqooyi Galbeed", "maroodi jeex": "Woqooyi Galbeed",
    "hiran": "Hiiraan", "hiraan": "Hiiraan", "galgadud": "Galgaduud", "nugal": "Nugaal", "nugaal": "Nugaal",
}
TYPE_WORDS = {"ECE": "ECE", "PRIMARY": "PRIMARY", "SECONDARY": "SECONDARY", "COMBINED": "COMBINED", "TVET": "TVET"}
OWN_WORDS = {"PUBLIC": "PUBLIC", "PRIVATE": "PRIVATE", "COMMUNITY": "COMMUNITY", "NGO": "NGO"}


class ToolError(Exception):
    pass


def resolve_region(name):
    """Turn 'Banaadir', 'benadir', 'Jubbada Hoose' or an id into a Region (or None)."""
    if name in (None, "", "all", "national", "Somalia"):
        return None
    if isinstance(name, int) or str(name).isdigit():
        return Region.objects.filter(pk=int(name)).first()
    key = " ".join(str(name).lower().replace("region", "").replace("gobolka", "").split())
    key = REGION_ALIASES.get(key, key)
    r = Region.objects.filter(Q(name__iexact=key) | Q(name_so__iexact=key) | Q(code__iexact=key)).first()
    if r:
        return r
    names = {x.name.lower(): x for x in Region.objects.all()}
    names.update({x.name_so.lower(): x for x in Region.objects.exclude(name_so="")})
    m = difflib.get_close_matches(key.lower(), names.keys(), n=1, cutoff=0.75)
    if m:
        return names[m[0]]
    raise ToolError(f"Region '{name}' was not found. Known regions: {', '.join(Region.objects.values_list('name', flat=True))}.")


def _region_arg(user, name):
    r = resolve_region(name)
    if r and user.is_region_scoped and r.id != user.region_id:
        raise ToolError(f"Access restricted: your account can only view data for {user.region.name} region.")
    return r


def _scope_label(user, r):
    if r:
        return f"{r.name} region"
    if user.is_region_scoped:
        return f"{user.region.name} region (your assigned region)"
    return "Somalia (national)"


# ------------------------------------------------------------------ tool implementations

def t_count_schools(user, region=None, district=None, school_type=None, ownership=None, status=None):
    r = _region_arg(user, region)
    qs = queries.schools_qs(user, r.id if r else None)
    desc = []
    if district:
        d = District.objects.filter(name__iexact=district).first()
        if not d:
            raise ToolError(f"District '{district}' was not found.")
        if user.is_region_scoped and d.region_id != user.region_id:
            raise ToolError("Access restricted: that district is outside your assigned region.")
        qs = qs.filter(district=d)
        desc.append(f"district {d.name}")
    if school_type:
        st = school_type.upper()
        if st not in dict(School.TYPE_CHOICES):
            raise ToolError(f"Unknown school type. Use one of {list(dict(School.TYPE_CHOICES))}.")
        qs = qs.filter(school_type=st)
        desc.append(dict(School.TYPE_CHOICES)[st].lower() + " schools")
    if ownership:
        ow = ownership.upper()
        if ow not in dict(School.OWNERSHIP_CHOICES):
            raise ToolError(f"Unknown ownership. Use one of {list(dict(School.OWNERSHIP_CHOICES))}.")
        qs = qs.filter(ownership=ow)
        desc.append(dict(School.OWNERSHIP_CHOICES)[ow].lower())
    if status:
        qs = qs.filter(status=status.upper())
        desc.append(status.lower())
    n = qs.count()
    label = _scope_label(user, r)
    return {"count": n, "scope": label, "filters": desc,
            "display": {"type": "stats", "items": [{"label": "Approved schools" + (f" ({', '.join(desc)})" if desc else ""),
                                                    "value": n, "hint": label}]}}


def t_schools_by_region(user):
    rows = queries.schools_by_region(user)
    total = sum(r["schools"] for r in rows)
    return {"regions": rows, "total_schools": total,
            "highest": rows[0] if rows else None, "lowest": rows[-1] if rows else None,
            "display": {"type": "table", "title": "Approved schools by region",
                        "columns": [["region", "Region"], ["schools", "Schools"], ["public", "Public"],
                                    ["private", "Private"], ["students", "Students"]], "rows": rows}}


def t_count_students(user, region=None, academic_year=None):
    r = _region_arg(user, region)
    rid = r.id if r else None
    enr, year = queries.enrollment_qs(user, rid, academic_year)
    if not year:
        return {"available": False, "message": "No enrollment records are available for this scope."}
    from django.db.models import Count, Sum

    a = enr.aggregate(m=Sum("male_students"), f=Sum("female_students"), t=Sum("teachers"),
                      d=Sum("students_with_disability"), n=Count("school", distinct=True))
    if not a["n"]:
        return {"available": False, "academic_year": year,
                "message": f"No enrollment records were found for {academic_year or year} in this scope."}
    total = (a["m"] or 0) + (a["f"] or 0)
    label = _scope_label(user, r)
    return {"academic_year": year, "scope": label, "total_students": total, "boys": a["m"], "girls": a["f"],
            "students_with_disability": a["d"], "teachers": a["t"], "schools_reporting": a["n"],
            "total_approved_schools": queries.schools_qs(user, rid).count(),
            "display": {"type": "stats", "items": [
                {"label": "Students enrolled", "value": total, "hint": f"{label}, {year}"},
                {"label": "Boys", "value": a["m"]}, {"label": "Girls", "value": a["f"]},
                {"label": "Schools reporting", "value": a["n"]}]}}


def t_enrollment_by_region(user, academic_year=None):
    rows, year = queries.enrollment_by_region(user, None, academic_year)
    return {"academic_year": year, "regions": rows,
            "display": {"type": "table", "title": f"Enrollment by region ({year})",
                        "columns": [["region", "Region"], ["male", "Boys"], ["female", "Girls"], ["total", "Total"],
                                    ["schools_reporting", "Schools"], ["pupil_teacher_ratio", "Pupils/teacher"]],
                        "rows": rows}}


def t_ownership_breakdown(user, region=None):
    r = _region_arg(user, region)
    rows = queries.by_ownership(user, r.id if r else None)
    return {"scope": _scope_label(user, r), "ownership": rows,
            "display": {"type": "stats", "items": [{"label": x["label"], "value": x["count"]} for x in rows]}}


def t_school_type_breakdown(user, region=None):
    r = _region_arg(user, region)
    rows = queries.by_type(user, r.id if r else None)
    return {"scope": _scope_label(user, r), "school_types": rows,
            "display": {"type": "stats", "items": [{"label": x["label"], "value": x["count"]} for x in rows]}}


def t_building_conditions(user, region=None):
    r = _region_arg(user, region)
    rows = queries.building_conditions(user, r.id if r else None)
    return {"scope": _scope_label(user, r), "building_conditions": rows,
            "total_buildings": sum(x["count"] for x in rows),
            "display": {"type": "stats", "items": [{"label": x["label"], "value": x["count"]} for x in rows]}}


def t_schools_with_poor_buildings(user, region=None, include_critical_only=False):
    r = _region_arg(user, region)
    cond = ("CRITICAL",) if include_critical_only else ("POOR", "CRITICAL")
    rows, total = queries.schools_with_condition(user, cond, r.id if r else None, limit=25)
    return {"scope": _scope_label(user, r), "conditions": list(cond), "schools_found": total, "schools": rows,
            "note": "Only the first 25 schools are listed." if total > 25 else "",
            "display": {"type": "table", "title": f"Schools with {' / '.join(c.lower() for c in cond)} buildings",
                        "columns": [["code", "Code"], ["name", "School"], ["region", "Region"],
                                    ["district", "District"], ["affected_buildings", "Poor/critical"],
                                    ["critical_buildings", "Critical"]], "rows": rows}}


def t_pending_approvals(user, region=None):
    r = _region_arg(user, region)
    qs = scope(ApprovalRequest.objects.filter(status__in=ApprovalRequest.AWAITING_APPROVAL), user)
    if r:
        qs = qs.filter(region=r)
    pend, rev = qs.filter(status="PENDING").count(), qs.filter(status="REVIEW").count()
    new_schools = qs.filter(request_type="NEW_SCHOOL").count()
    return {"scope": _scope_label(user, r), "awaiting_approval_total": pend + rev,
            "awaiting_regional_verification": pend, "under_ministry_review": rev,
            "new_school_registrations_waiting": new_schools,
            "note": "These are pending requests; they are not official records until approved.",
            "display": {"type": "stats", "items": [
                {"label": "Awaiting approval", "value": pend + rev}, {"label": "Regional verification", "value": pend},
                {"label": "Ministry review", "value": rev}, {"label": "New school registrations", "value": new_schools}]}}


def t_facility_availability(user, region=None):
    r = _region_arg(user, region)
    rows = queries.facility_availability(user, r.id if r else None)
    return {"scope": _scope_label(user, r), "facilities": rows,
            "display": {"type": "table", "title": "Facility availability",
                        "columns": [["label", "Facility"], ["schools_with", "Schools with it"],
                                    ["total_schools", "Total schools"], ["percent", "%"]], "rows": rows}}


def t_find_school(user, query):
    q = (query or "").strip()
    if len(q) < 2:
        raise ToolError("Give at least 2 characters of a school name or code.")
    qs = scope(School.objects.select_related("region", "district"), user)
    m = re.search(r"SCH-?\d+", q.upper())
    if m:
        code = m.group(0) if "-" in m.group(0) else "SCH-" + m.group(0)[3:]
        code = "SCH-" + code.split("-")[1].zfill(6)
        qs = qs.filter(code=code)
    else:
        qs = qs.filter(Q(name__icontains=q) | Q(normalized_name__icontains=School.normalize(q)))
    out = []
    for s in qs[:10]:
        latest = s.enrollments.order_by("-academic_year").first()
        b = list(s.buildings.values_list("condition", flat=True))
        out.append({"code": s.code, "name": s.name, "type": s.get_school_type_display(),
                    "ownership": s.get_ownership_display(), "region": s.region.name, "district": s.district.name,
                    "village": s.village, "status": s.get_status_display(), "school_phone": s.phone,
                    "established_year": s.established_year,
                    "latest_enrollment": {"year": latest.academic_year, "students": latest.total_students,
                                          "teachers": latest.teachers} if latest else None,
                    "buildings": len(b), "poor_or_critical_buildings": sum(1 for c in b if c in ("POOR", "CRITICAL")),
                    "facilities_available": list(s.facilities.filter(is_available=True)
                                                 .values_list("facility_type", flat=True))})
    if not out:
        return {"found": 0, "message": f"No approved school matching '{q}' was found in your accessible records."}
    return {"found": len(out), "schools": out,
            "display": {"type": "table", "title": "Matching approved schools",
                        "columns": [["code", "Code"], ["name", "School"], ["type", "Type"], ["region", "Region"],
                                    ["district", "District"], ["status", "Status"]], "rows": out}}


def t_overview(user, region=None):
    r = _region_arg(user, region)
    k = queries.kpis(user, r.id if r else None)
    return {"scope": _scope_label(user, r), **k,
            "display": {"type": "stats", "items": [
                {"label": "Approved schools", "value": k["total_schools"]},
                {"label": "Students", "value": k["total_students"], "hint": k["academic_year"]},
                {"label": "Regions covered", "value": k["regions_covered"]},
                {"label": "Pending approvals", "value": k["pending_approvals"]}]}}


def t_list_regions(user):
    qs = Region.objects.all()
    if user.is_region_scoped:
        qs = qs.filter(pk=user.region_id)
    return {"regions": [{"name": r.name, "somali_name": r.name_so, "capital": r.capital} for r in qs]}


def t_system_help(user, question):
    hits = search_knowledge(question, k=3)
    return {"passages": hits} if hits else {"passages": [], "message": "No help topic matched."}


# ------------------------------------------------------------------ registry with JSON schemas for the LLM

REGION_PROP = {"type": "string", "description": "Region name (English or Somali), e.g. 'Banaadir', 'Bari', 'Jubbada Hoose'. Omit for national."}

TOOLS = {
    "count_schools": (t_count_schools, "Count APPROVED schools, optionally filtered by region, district, type, ownership or status.", {
        "region": REGION_PROP, "district": {"type": "string"},
        "school_type": {"type": "string", "enum": list(TYPE_WORDS)},
        "ownership": {"type": "string", "enum": list(OWN_WORDS)},
        "status": {"type": "string", "enum": ["ACTIVE", "INACTIVE", "CLOSED"]}}),
    "schools_by_region": (t_schools_by_region, "Number of approved schools (and public/private split, students) in every region, sorted highest first.", {}),
    "count_students": (t_count_students, "Total enrolled students (boys/girls, teachers) for the latest or a given academic year, nationally or for a region.", {
        "region": REGION_PROP, "academic_year": {"type": "string", "description": "Format 2025-2026"}}),
    "enrollment_by_region": (t_enrollment_by_region, "Enrollment summary (boys, girls, total, pupil-teacher ratio) for every region.", {
        "academic_year": {"type": "string", "description": "Format 2025-2026"}}),
    "ownership_breakdown": (t_ownership_breakdown, "Counts of public, private, community and NGO schools.", {"region": REGION_PROP}),
    "school_type_breakdown": (t_school_type_breakdown, "Counts by school type (ECE, primary, secondary, combined, TVET).", {"region": REGION_PROP}),
    "building_conditions": (t_building_conditions, "Count of school buildings by condition (good, fair, poor, critical).", {"region": REGION_PROP}),
    "schools_with_poor_buildings": (t_schools_with_poor_buildings, "List approved schools that have buildings in poor or critical condition.", {
        "region": REGION_PROP, "include_critical_only": {"type": "boolean"}}),
    "pending_approvals": (t_pending_approvals, "How many submissions are awaiting approval (regional verification and ministry review).", {"region": REGION_PROP}),
    "facility_availability": (t_facility_availability, "How many schools have water, toilets, electricity, internet, labs, etc.", {"region": REGION_PROP}),
    "find_school": (t_find_school, "Look up approved schools by name or code (e.g. SCH-000012) and return their profile summary.", {
        "query": {"type": "string"}}),
    "overview": (t_overview, "Headline figures: total schools, students, regions covered, pending approvals.", {"region": REGION_PROP}),
    "list_regions": (t_list_regions, "List the regions the user may query.", {}),
    "system_help": (t_system_help, "Search the NSD user guide (roles, approval workflow, how to register a school, reports).", {
        "question": {"type": "string"}}),
}
REQUIRED = {"find_school": ["query"], "system_help": ["question"]}


def tool_schemas():
    return [{"name": n, "description": d, "input_schema": {"type": "object", "properties": p,
                                                           "required": REQUIRED.get(n, [])}}
            for n, (_, d, p) in TOOLS.items()]


def run_tool(user, name, args):
    if name not in TOOLS:
        return {"error": f"Unknown tool {name}"}
    fn, _, props = TOOLS[name]
    clean = {k: v for k, v in (args or {}).items() if k in props and v not in (None, "")}
    try:
        return fn(user, **clean)
    except ToolError as e:
        return {"error": str(e)}
