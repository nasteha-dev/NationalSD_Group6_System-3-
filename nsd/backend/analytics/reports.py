"""Report builders + PDF / Excel exporters. Every report returns the same structure:
{title, subtitle, columns: [{key, label}], rows: [...], totals: {...} | None}"""
import io
from datetime import datetime

from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from approvals.models import ApprovalRequest
from schools.models import Building, Region
from schools.scoping import scope

from . import queries as Q_

REPORT_TYPES = {
    "national": "National School Summary",
    "regional": "Regional School Report",
    "directory": "School Directory",
    "enrollment": "Enrollment Report",
    "infrastructure": "Buildings & Facilities Report",
    "approvals": "Approval Activity Report",
}


def _cols(*pairs):
    return [{"key": k, "label": l} for k, l in pairs]


def _filtered_schools(user, p):
    qs = Q_.schools_qs(user, p.get("region")).select_related("region", "district")
    for f in ("district", "school_type", "ownership", "status"):
        if p.get(f):
            qs = qs.filter(**{f if f != "district" else "district_id": p[f]})
    if p.get("search"):
        s = p["search"]
        qs = qs.filter(Q(name__icontains=s) | Q(code__icontains=s) | Q(village__icontains=s))
    return qs.order_by("region__name", "district__name", "name")


def national(user, p):
    rows = []
    schools = Q_.schools_qs(user, p.get("region"))
    enr, year = Q_.enrollment_qs(user, p.get("region"), p.get("academic_year"))
    stu = {r["school__region_id"]: r for r in enr.values("school__region_id").annotate(
        m=Sum("male_students"), f=Sum("female_students"), t=Sum("teachers"))}
    bld = {r["school__region_id"]: r for r in Building.objects.filter(school__in=schools).values(
        "school__region_id").annotate(n=Count("id"), c=Sum("classrooms"),
                                      bad=Count("id", filter=Q(condition__in=["POOR", "CRITICAL"])))}
    regions = Region.objects.all()
    if Q_.effective_region(user, p.get("region")):
        regions = regions.filter(pk=Q_.effective_region(user, p.get("region")))
    for r in regions.annotate(
            n=Count("schools", filter=Q(schools__in=schools)),
            pub=Count("schools", filter=Q(schools__in=schools, schools__ownership="PUBLIC")),
            pri=Count("schools", filter=Q(schools__in=schools, schools__ownership="PRIVATE")),
            oth=Count("schools", filter=Q(schools__in=schools, schools__ownership__in=["COMMUNITY", "NGO"]))):
        s, b = stu.get(r.id, {}), bld.get(r.id, {})
        rows.append({"region": r.name, "schools": r.n, "public": r.pub, "private": r.pri, "community_ngo": r.oth,
                     "male": s.get("m") or 0, "female": s.get("f") or 0,
                     "students": (s.get("m") or 0) + (s.get("f") or 0), "teachers": s.get("t") or 0,
                     "buildings": b.get("n") or 0, "classrooms": b.get("c") or 0, "poor_buildings": b.get("bad") or 0})
    keys = ["schools", "public", "private", "community_ngo", "male", "female", "students", "teachers", "buildings",
            "classrooms", "poor_buildings"]
    totals = {"region": "TOTAL", **{k: sum(r[k] for r in rows) for k in keys}}
    return {"title": REPORT_TYPES["national"], "subtitle": f"Enrollment year: {year or 'n/a'}",
            "columns": _cols(("region", "Region"), ("schools", "Schools"), ("public", "Public"), ("private", "Private"),
                             ("community_ngo", "Community/NGO"), ("male", "Boys"), ("female", "Girls"),
                             ("students", "Students"), ("teachers", "Teachers"), ("buildings", "Buildings"),
                             ("classrooms", "Classrooms"), ("poor_buildings", "Poor/Critical bldgs")),
            "rows": rows, "totals": totals}


def regional(user, p):
    region_id = Q_.effective_region(user, p.get("region"))
    if not region_id:
        raise ValidationError({"region": ["Choose a region for the regional report."]})
    region = Region.objects.get(pk=region_id)
    year = p.get("academic_year") or Q_.current_academic_year(user, region_id)
    qs = _filtered_schools(user, {**p, "region": region_id}).annotate(
        boys=Sum("enrollments__male_students", filter=Q(enrollments__academic_year=year)),
        girls=Sum("enrollments__female_students", filter=Q(enrollments__academic_year=year)),
    )
    bad = dict(Building.objects.filter(school__region_id=region_id, condition__in=["POOR", "CRITICAL"])
               .values_list("school_id").annotate(c=Count("id")))
    nb = dict(Building.objects.filter(school__region_id=region_id).values_list("school_id").annotate(c=Count("id")))
    rows = [{"code": s.code, "name": s.name, "district": s.district.name, "type": s.get_school_type_display(),
             "ownership": s.get_ownership_display(), "status": s.get_status_display(),
             "students": (s.boys or 0) + (s.girls or 0), "buildings": nb.get(s.id, 0),
             "poor_buildings": bad.get(s.id, 0)} for s in qs]
    totals = {"code": "TOTAL", "name": f"{len(rows)} schools", "students": sum(r["students"] for r in rows),
              "buildings": sum(r["buildings"] for r in rows), "poor_buildings": sum(r["poor_buildings"] for r in rows)}
    return {"title": f"{REPORT_TYPES['regional']} — {region.name}", "subtitle": f"Enrollment year: {year or 'n/a'}",
            "columns": _cols(("code", "Code"), ("name", "School"), ("district", "District"), ("type", "Type"),
                             ("ownership", "Ownership"), ("status", "Status"), ("students", "Students"),
                             ("buildings", "Buildings"), ("poor_buildings", "Poor/Critical")),
            "rows": rows, "totals": totals}


def directory(user, p):
    qs = _filtered_schools(user, p).prefetch_related("contacts")
    rows = []
    for s in qs:
        head = next((c for c in s.contacts.all() if c.is_primary), None)
        rows.append({"code": s.code, "name": s.name, "type": s.get_school_type_display(),
                     "ownership": s.get_ownership_display(), "region": s.region.name, "district": s.district.name,
                     "village": s.village, "phone": s.phone, "email": s.email,
                     "contact": f"{head.full_name} ({head.phone})" if head else "",
                     "gps": f"{s.latitude}, {s.longitude}" if s.latitude is not None else ""})
    return {"title": REPORT_TYPES["directory"], "subtitle": f"{len(rows)} schools",
            "columns": _cols(("code", "Code"), ("name", "School"), ("type", "Type"), ("ownership", "Ownership"),
                             ("region", "Region"), ("district", "District"), ("village", "Village"), ("phone", "Phone"),
                             ("email", "Email"), ("contact", "Primary contact"), ("gps", "GPS")),
            "rows": rows, "totals": None}


def enrollment(user, p):
    from schools.models import EnrollmentRecord

    year = p.get("academic_year") or Q_.current_academic_year(user, p.get("region"))
    schools = _filtered_schools(user, p)
    qs = EnrollmentRecord.objects.filter(school__in=schools, academic_year=year).select_related(
        "school", "school__region", "school__district").order_by("school__region__name", "school__name")
    rows = []
    for e in qs:
        rows.append({"code": e.school.code, "name": e.school.name, "region": e.school.region.name,
                     "district": e.school.district.name, "year": e.academic_year, "male": e.male_students,
                     "female": e.female_students, "total": e.total_students,
                     "disability": e.students_with_disability, "teachers": e.teachers,
                     "ptr": round(e.total_students / e.teachers, 1) if e.teachers else ""})
    totals = {"code": "TOTAL", **{k: sum(r[k] for r in rows) for k in ("male", "female", "total", "disability", "teachers")}}
    totals["ptr"] = round(totals["total"] / totals["teachers"], 1) if totals["teachers"] else ""
    return {"title": REPORT_TYPES["enrollment"], "subtitle": f"Academic year {year or 'n/a'} — {len(rows)} schools reporting",
            "columns": _cols(("code", "Code"), ("name", "School"), ("region", "Region"), ("district", "District"),
                             ("year", "Year"), ("male", "Boys"), ("female", "Girls"), ("total", "Total"),
                             ("disability", "With disability"), ("teachers", "Teachers"), ("ptr", "Pupil/Teacher")),
            "rows": rows, "totals": totals}


def infrastructure(user, p):
    qs = _filtered_schools(user, p).prefetch_related("buildings", "facilities")
    if p.get("condition"):
        qs = qs.filter(buildings__condition=p["condition"]).distinct()
    rows = []
    for s in qs:
        bl = list(s.buildings.all())
        fac = {f.facility_type: f for f in s.facilities.all()}

        def has(k):
            f = fac.get(k)
            return "Yes" if f and f.is_available else "No"

        cnt = lambda c: sum(1 for b in bl if b.condition == c)  # noqa: E731
        rows.append({"code": s.code, "name": s.name, "region": s.region.name, "buildings": len(bl),
                     "classrooms": sum(b.classrooms for b in bl), "good": cnt("GOOD"), "fair": cnt("FAIR"),
                     "poor": cnt("POOR"), "critical": cnt("CRITICAL"),
                     "needs_maintenance": sum(1 for b in bl if b.maintenance_status in ("NEEDED", "SCHEDULED", "IN_PROGRESS")),
                     "water": has("WATER"), "toilets": has("TOILETS"), "electricity": has("ELECTRICITY")})
    keys = ["buildings", "classrooms", "good", "fair", "poor", "critical", "needs_maintenance"]
    totals = {"code": "TOTAL", **{k: sum(r[k] for r in rows) for k in keys},
              **{k: f"{sum(1 for r in rows if r[k] == 'Yes')}/{len(rows)}" for k in ("water", "toilets", "electricity")}}
    return {"title": REPORT_TYPES["infrastructure"], "subtitle": f"{len(rows)} schools",
            "columns": _cols(("code", "Code"), ("name", "School"), ("region", "Region"), ("buildings", "Buildings"),
                             ("classrooms", "Classrooms"), ("good", "Good"), ("fair", "Fair"), ("poor", "Poor"),
                             ("critical", "Critical"), ("needs_maintenance", "Maint. open"), ("water", "Water"),
                             ("toilets", "Toilets"), ("electricity", "Power")),
            "rows": rows, "totals": totals}


def approvals(user, p):
    qs = scope(ApprovalRequest.objects.exclude(status="DRAFT"), user).select_related(
        "region", "created_by", "decided_by")
    r = Q_.effective_region(user, p.get("region"))
    if r:
        qs = qs.filter(region_id=r)
    if p.get("status"):
        qs = qs.filter(status=p["status"])
    if p.get("date_from"):
        qs = qs.filter(created_at__date__gte=p["date_from"])
    if p.get("date_to"):
        qs = qs.filter(created_at__date__lte=p["date_to"])
    fmt = lambda d: timezone.localtime(d).strftime("%Y-%m-%d %H:%M") if d else ""  # noqa: E731
    rows = [{"reference": a.reference, "type": a.get_request_type_display(), "action": a.get_action_display(),
             "title": a.title, "region": a.region.name, "status": a.get_status_display(),
             "submitted_by": a.created_by.get_full_name() or a.created_by.username, "submitted": fmt(a.submitted_at),
             "decided_by": (a.decided_by.get_full_name() or a.decided_by.username) if a.decided_by else "",
             "decided": fmt(a.decided_at), "comment": a.decision_comment} for a in qs.order_by("-created_at")]
    by = {}
    for row in rows:
        by[row["status"]] = by.get(row["status"], 0) + 1
    return {"title": REPORT_TYPES["approvals"],
            "subtitle": " · ".join(f"{k}: {v}" for k, v in by.items()) or "No requests",
            "columns": _cols(("reference", "Ref"), ("type", "Type"), ("action", "Action"), ("title", "Title"),
                             ("region", "Region"), ("status", "Status"), ("submitted_by", "Submitted by"),
                             ("submitted", "Submitted"), ("decided_by", "Decided by"), ("decided", "Decided"),
                             ("comment", "Comment")),
            "rows": rows, "totals": None}


BUILDERS = {"national": national, "regional": regional, "directory": directory, "enrollment": enrollment,
            "infrastructure": infrastructure, "approvals": approvals}


def build(report_type, user, params):
    if report_type not in BUILDERS:
        raise ValidationError({"report_type": ["Unknown report type."]})
    rep = BUILDERS[report_type](user, params)
    scope_label = "National" if not user.is_region_scoped else f"Region: {user.region.name}"
    rep["generated_at"] = timezone.localtime().strftime("%Y-%m-%d %H:%M")
    rep["generated_by"] = user.get_full_name() or user.username
    rep["scope"] = scope_label
    return rep


# ------------------------------------------------------------------ exporters

def to_excel(rep):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = rep["title"][:31]
    ncol = len(rep["columns"])
    ws.append(["National Schools Master Database (NSD) — Academic prototype, synthetic data"])
    ws.append([rep["title"]])
    ws.append([f"{rep['subtitle']}  |  {rep['scope']}  |  Generated {rep['generated_at']} by {rep['generated_by']}"])
    ws.append([])
    ws["A1"].font = Font(size=9, italic=True, color="666666")
    ws["A2"].font = Font(size=14, bold=True, color="112840")
    ws["A3"].font = Font(size=9, color="444444")
    ws.append([c["label"] for c in rep["columns"]])
    hdr_row = ws.max_row
    for i in range(1, ncol + 1):
        cell = ws.cell(row=hdr_row, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="112840")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r in rep["rows"]:
        ws.append([r.get(c["key"], "") for c in rep["columns"]])
    if rep.get("totals"):
        ws.append([rep["totals"].get(c["key"], "") for c in rep["columns"]])
        for i in range(1, ncol + 1):
            cell = ws.cell(row=ws.max_row, column=i)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="E6F4F3")
    for i, c in enumerate(rep["columns"], 1):
        width = max([len(str(c["label"]))] + [len(str(r.get(c["key"], ""))) for r in rep["rows"][:500]])
        ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 8), 45)
    ws.freeze_panes = ws.cell(row=hdr_row + 1, column=1)
    ws.auto_filter.ref = f"A{hdr_row}:{get_column_letter(ncol)}{hdr_row + len(rep['rows'])}"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_pdf(rep):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    page = landscape(A4)
    doc = SimpleDocTemplate(buf, pagesize=page, leftMargin=12 * mm, rightMargin=12 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title=rep["title"], author="NSD")
    navy, teal = colors.HexColor("#112840"), colors.HexColor("#008C83")
    small = ParagraphStyle("s", fontName="Helvetica", fontSize=7.5, leading=9)
    head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.white)
    story = [
        Paragraph("NATIONAL SCHOOLS MASTER DATABASE (NSD)", ParagraphStyle("t0", fontName="Helvetica-Bold", fontSize=9, textColor=teal)),
        Paragraph(rep["title"], ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=navy)),
        Paragraph(f"{rep['subtitle']} &nbsp;|&nbsp; {rep['scope']} &nbsp;|&nbsp; Generated {rep['generated_at']} by "
                  f"{rep['generated_by']}", ParagraphStyle("st", fontName="Helvetica", fontSize=8.5, textColor=colors.HexColor("#555555"))),
        Spacer(1, 6 * mm),
    ]
    esc = lambda v: str(v if v is not None else "").replace("&", "&amp;").replace("<", "&lt;")  # noqa: E731
    data = [[Paragraph(esc(c["label"]), head) for c in rep["columns"]]]
    for r in rep["rows"]:
        data.append([Paragraph(esc(r.get(c["key"], "")), small) for c in rep["columns"]])
    if rep.get("totals"):
        data.append([Paragraph(f"<b>{esc(rep['totals'].get(c['key'], ''))}</b>", small) for c in rep["columns"]])
    if len(data) == 1:
        data.append([Paragraph("No records match the selected filters.", small)] + [""] * (len(rep["columns"]) - 1))
    avail = page[0] - 24 * mm
    from reportlab.pdfbase.pdfmetrics import stringWidth

    def need(c):
        head = max(stringWidth(w, "Helvetica-Bold", 7.5) for w in c["label"].split())
        vals = [str(r.get(c["key"], ""))[:34] for r in rep["rows"][:300]] + [str((rep.get("totals") or {}).get(c["key"], ""))]
        body = max([stringWidth(v, "Helvetica", 7.5) for v in vals] or [0])
        return max(head, body) + 14  # 6pt left + 6pt right cell padding + margin

    widths = [need(c) for c in rep["columns"]]
    total = sum(widths)
    if total > avail:  # keep short columns at natural width; long text columns share the rest and wrap
        narrow = [i for i, w in enumerate(widths) if w <= 70]
        wide = [i for i in range(len(widths)) if i not in narrow]
        room = avail - sum(widths[i] for i in narrow)
        wide_total = sum(widths[i] for i in wide) or 1
        if wide and room > 40 * len(wide):
            for i in wide:
                widths[i] = room * widths[i] / wide_total
        else:
            widths = [w * avail / total for w in widths]
    else:
        extra = (avail - total) / len(widths)
        widths = [w + extra for w in widths]
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), navy), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C9D3DD")),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if rep.get("totals"):
        style.append(("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E6F4F3")))
    t.setStyle(TableStyle(style))
    story.append(t)

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawString(12 * mm, 8 * mm, "SNU · Group 6 · Academic prototype — synthetic data, not an official Ministry record")
        canvas.drawRightString(page[0] - 12 * mm, 8 * mm, f"Page {d.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def filename(rep_type, ext):
    return f"NSD_{rep_type}_report_{datetime.now().strftime('%Y%m%d_%H%M')}.{ext}"
