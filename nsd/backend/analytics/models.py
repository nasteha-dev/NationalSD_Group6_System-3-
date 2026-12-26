from django.conf import settings
from django.db import models


class ReportLog(models.Model):
    """Record of every generated / exported report."""

    report_type = models.CharField(max_length=30)
    export_format = models.CharField(max_length=5)  # json / pdf / xlsx
    filters = models.JSONField(default=dict, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "nsd_reports"
        ordering = ["-created_at"]
