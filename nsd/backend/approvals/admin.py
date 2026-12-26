from django.contrib import admin

from .models import ApprovalHistory, ApprovalRequest


class HistoryInline(admin.TabularInline):
    model = ApprovalHistory
    extra = 0
    readonly_fields = ("action", "from_status", "to_status", "actor", "comment", "created_at")


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ("reference", "request_type", "action", "title", "region", "status", "created_by", "updated_at")
    list_filter = ("status", "request_type", "region")
    inlines = [HistoryInline]
