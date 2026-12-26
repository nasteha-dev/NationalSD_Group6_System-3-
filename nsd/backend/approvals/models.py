from django.conf import settings
from django.db import models


class ApprovalRequest(models.Model):
    """A proposed change. Holds the data in `payload` until a Ministry Officer approves it.
    Nothing in schools.* is changed before approval (business rule: pending changes never overwrite official data)."""

    TYPE_CHOICES = [
        ("NEW_SCHOOL", "New school registration"),
        ("SCHOOL_UPDATE", "School profile update"),
        ("CONTACT", "School contact"),
        ("BUILDING", "Building"),
        ("FACILITY", "Facility"),
        ("ENROLLMENT", "Enrollment record"),
    ]
    ACTION_CHOICES = [("CREATE", "Create"), ("UPDATE", "Update"), ("DELETE", "Delete")]

    DRAFT, PENDING, REVIEW, RETURNED, REJECTED, APPROVED, CANCELLED = (
        "DRAFT", "PENDING", "REVIEW", "RETURNED", "REJECTED", "APPROVED", "CANCELLED")
    STATUS_CHOICES = [
        (DRAFT, "Draft"),
        (PENDING, "Pending regional verification"),
        (REVIEW, "Under ministry review"),
        (RETURNED, "Returned for correction"),
        (REJECTED, "Rejected"),
        (APPROVED, "Approved"),
        (CANCELLED, "Cancelled"),
    ]
    OPEN_STATUSES = (DRAFT, PENDING, REVIEW, RETURNED)
    AWAITING_APPROVAL = (PENDING, REVIEW)
    EDITABLE_STATUSES = (DRAFT, RETURNED)

    reference = models.CharField(max_length=20, unique=True, editable=False)
    request_type = models.CharField(max_length=15, choices=TYPE_CHOICES)
    action = models.CharField(max_length=6, choices=ACTION_CHOICES, default="CREATE")
    school = models.ForeignKey("schools.School", on_delete=models.CASCADE, null=True, blank=True, related_name="requests")
    target_id = models.PositiveBigIntegerField(null=True, blank=True,
                                               help_text="ID of the contact/building/facility/enrollment row to update or delete")
    region = models.ForeignKey("schools.Region", on_delete=models.PROTECT, related_name="requests")
    title = models.CharField(max_length=200)
    payload = models.JSONField(default=dict)
    original = models.JSONField(default=dict, blank=True, help_text="Snapshot of the official record when the request was created")
    base_version = models.PositiveIntegerField(null=True, blank=True)
    photo = models.ImageField(upload_to="requests/", null=True, blank=True,
                              help_text="Proposed school photo (applied on approval)")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT, db_index=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_requests")
    submitted_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "nsd_approval_requests"
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["region", "status"])]

    def __str__(self):
        return f"{self.reference} {self.title}"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        if creating and not self.reference:
            self.reference = "TMP"
        super().save(*args, **kwargs)
        if creating and self.reference == "TMP":
            self.reference = f"REQ-{self.pk:06d}"
            super().save(update_fields=["reference"])


class ApprovalHistory(models.Model):
    request = models.ForeignKey(ApprovalRequest, on_delete=models.CASCADE, related_name="history")
    action = models.CharField(max_length=20)
    from_status = models.CharField(max_length=10, blank=True)
    to_status = models.CharField(max_length=10)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "nsd_approval_history"
        ordering = ["created_at", "id"]
