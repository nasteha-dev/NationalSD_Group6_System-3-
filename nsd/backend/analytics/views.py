from django.http import HttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.rbac import HasPerm
from audit.utils import log

from . import queries, reports
from .models import ReportLog


@api_view(["GET"])
@permission_classes([HasPerm.of("dashboard.view")])
def dashboard(request):
    return Response(queries.dashboard(request.user, request.query_params.get("region")))


@api_view(["GET"])
@permission_classes([HasPerm.of("report.view")])
def report_types(request):
    return Response([{"key": k, "label": v} for k, v in reports.REPORT_TYPES.items()])


@api_view(["GET"])
@permission_classes([HasPerm.of("report.view")])
def report(request, report_type):
    params = {k: v for k, v in request.query_params.items() if v not in ("", None)}
    fmt = params.pop("export", "json")
    rep = reports.build(report_type, request.user, params)
    if fmt in ("pdf", "xlsx"):
        if not request.user.has_perm_code("report.export"):
            raise PermissionDenied("Your role cannot export reports.")
        ReportLog.objects.create(report_type=report_type, export_format=fmt, filters=params,
                                 row_count=len(rep["rows"]), generated_by=request.user)
        log("REPORT_EXPORTED", f"Exported {rep['title']} as {fmt.upper()} ({len(rep['rows'])} rows)",
            request=request, entity_type="Report", entity_id=report_type, filters=params)
        if fmt == "pdf":
            resp = HttpResponse(reports.to_pdf(rep), content_type="application/pdf")
        else:
            resp = HttpResponse(reports.to_excel(rep),
                                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="{reports.filename(report_type, fmt)}"'
        resp["Access-Control-Expose-Headers"] = "Content-Disposition"
        return resp
    return Response(rep)
