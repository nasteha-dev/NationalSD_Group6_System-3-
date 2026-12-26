"""
Official (approved) school data. Rows in these tables are ONLY written by
approvals.services.apply_request() when a Ministry Officer approves a request.
Pending changes live in approvals.ApprovalRequest and never touch these tables.
"""
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

phone_validator = RegexValidator(r"^\+?[0-9 \-]{7,20}$", "Enter a valid phone number, e.g. +252 61 5551234")


class Region(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=80, unique=True)
    name_so = models.CharField(max_length=80, blank=True, help_text="Somali name")
    capital = models.CharField(max_length=80, blank=True)

    class Meta:
        db_table = "nsd_regions"
        ordering = ["name"]

    def __str__(self):
        return self.name


class District(models.Model):
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="districts")
    name = models.CharField(max_length=80)

    class Meta:
        db_table = "nsd_districts"
        ordering = ["region__name", "name"]
        constraints = [models.UniqueConstraint(fields=["region", "name"], name="uniq_district_per_region")]

    def __str__(self):
        return f"{self.name} ({self.region.name})"


class School(models.Model):
    TYPE_CHOICES = [
        ("ECE", "Early Childhood (Kindergarten)"),
        ("PRIMARY", "Primary"),
        ("SECONDARY", "Secondary"),
        ("COMBINED", "Combined (Primary & Secondary)"),
        ("TVET", "Technical / Vocational"),
    ]
    OWNERSHIP_CHOICES = [
        ("PUBLIC", "Public / Government"),
        ("PRIVATE", "Private"),
        ("COMMUNITY", "Community"),
        ("NGO", "NGO / Faith-based"),
    ]
    STATUS_CHOICES = [("ACTIVE", "Active"), ("INACTIVE", "Inactive"), ("CLOSED", "Closed")]

    code = models.CharField(max_length=12, unique=True, editable=False, help_text="Permanent code, e.g. SCH-000001")
    name = models.CharField(max_length=150)
    school_type = models.CharField(max_length=12, choices=TYPE_CHOICES)
    ownership = models.CharField(max_length=12, choices=OWNERSHIP_CHOICES)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="schools")
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name="schools")
    village = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=200, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                   validators=[MinValueValidator(Decimal("-2")), MaxValueValidator(Decimal("12.5"))])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                    validators=[MinValueValidator(Decimal("40.5")), MaxValueValidator(Decimal("51.5"))])
    phone = models.CharField(max_length=30, blank=True, validators=[phone_validator])
    email = models.EmailField(blank=True)
    established_year = models.PositiveSmallIntegerField(null=True, blank=True,
                                                        validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="ACTIVE")
    photo = models.ImageField(upload_to="schools/", null=True, blank=True)
    normalized_name = models.CharField(max_length=150, db_index=True, editable=False)
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1, help_text="Incremented on each approved change")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "nsd_schools"
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["district", "normalized_name"], name="uniq_school_name_per_district"),
        ]
        indexes = [models.Index(fields=["region", "school_type", "ownership"])]

    def __str__(self):
        return f"{self.code} {self.name}"

    @staticmethod
    def normalize(name):
        return " ".join((name or "").lower().replace(".", " ").replace("-", " ").split())

    def save(self, *args, **kwargs):
        self.normalized_name = self.normalize(self.name)
        if not self.code:
            self.code = SchoolCodeSequence.next_code()
        super().save(*args, **kwargs)


class SchoolCodeSequence(models.Model):
    """Single-row counter so codes are permanent and never reused (even if a school is deleted)."""

    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "nsd_school_code_sequence"

    @classmethod
    def next_code(cls):
        from django.db import transaction

        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(pk=1)
            seq.last_number += 1
            seq.save(update_fields=["last_number"])
            return f"SCH-{seq.last_number:06d}"


class SchoolContact(models.Model):
    ROLE_CHOICES = [
        ("HEAD_TEACHER", "Head Teacher / Principal"),
        ("DEPUTY", "Deputy Head"),
        ("ADMIN", "School Administrator"),
        ("CEC_CHAIR", "Community Education Committee Chair"),
        ("OTHER", "Other"),
    ]
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="contacts")
    full_name = models.CharField(max_length=120)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="HEAD_TEACHER")
    phone = models.CharField(max_length=30, validators=[phone_validator])
    email = models.EmailField(blank=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = "nsd_school_contacts"
        ordering = ["-is_primary", "full_name"]
        # "only one primary contact per school" is enforced in approvals.services
        # (MySQL does not support partial unique indexes).


class Building(models.Model):
    TYPE_CHOICES = [
        ("CLASSROOM_BLOCK", "Classroom block"),
        ("ADMIN_BLOCK", "Administration block"),
        ("LIBRARY", "Library"),
        ("LABORATORY", "Laboratory"),
        ("HALL", "Hall / Multipurpose"),
        ("DORMITORY", "Dormitory"),
        ("OTHER", "Other"),
    ]
    CONDITION_CHOICES = [("GOOD", "Good"), ("FAIR", "Fair"), ("POOR", "Poor"), ("CRITICAL", "Critical / Unsafe")]
    MAINTENANCE_CHOICES = [
        ("NONE", "No maintenance needed"),
        ("SCHEDULED", "Maintenance scheduled"),
        ("IN_PROGRESS", "Maintenance in progress"),
        ("NEEDED", "Maintenance needed (not scheduled)"),
        ("COMPLETED", "Recently completed"),
    ]
    MATERIAL_CHOICES = [("CONCRETE", "Concrete / Block"), ("IRON_SHEET", "Iron sheet"), ("WOOD", "Wood"),
                        ("TEMPORARY", "Temporary / Tent"), ("OTHER", "Other")]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="buildings")
    name = models.CharField(max_length=100)
    building_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="CLASSROOM_BLOCK")
    material = models.CharField(max_length=12, choices=MATERIAL_CHOICES, default="CONCRETE")
    classrooms = models.PositiveSmallIntegerField(default=0)
    floors = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    year_built = models.PositiveSmallIntegerField(null=True, blank=True,
                                                  validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES)
    maintenance_status = models.CharField(max_length=12, choices=MAINTENANCE_CHOICES, default="NONE")
    last_inspection_date = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "nsd_buildings"
        ordering = ["school__code", "name"]
        constraints = [models.UniqueConstraint(fields=["school", "name"], name="uniq_building_name_per_school")]


class Facility(models.Model):
    TYPE_CHOICES = [
        ("WATER", "Safe drinking water"),
        ("TOILETS", "Toilets / Latrines"),
        ("ELECTRICITY", "Electricity / Power"),
        ("INTERNET", "Internet"),
        ("LIBRARY", "Library"),
        ("SCIENCE_LAB", "Science laboratory"),
        ("COMPUTER_LAB", "Computer lab"),
        ("PLAYGROUND", "Playground / Sports field"),
        ("FIRST_AID", "First aid / Health room"),
        ("FENCE", "Boundary wall / Fence"),
    ]
    CONDITION_CHOICES = [("GOOD", "Good"), ("FAIR", "Fair"), ("POOR", "Poor"), ("NOT_FUNCTIONAL", "Not functional")]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="facilities")
    facility_type = models.CharField(max_length=15, choices=TYPE_CHOICES)
    is_available = models.BooleanField(default=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    condition = models.CharField(max_length=15, choices=CONDITION_CHOICES, default="GOOD")
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "nsd_facilities"
        ordering = ["school__code", "facility_type"]
        constraints = [models.UniqueConstraint(fields=["school", "facility_type"], name="uniq_facility_type_per_school")]


class EnrollmentRecord(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="enrollments")
    academic_year = models.CharField(max_length=9, validators=[RegexValidator(r"^\d{4}-\d{4}$", "Use the format 2025-2026")])
    male_students = models.PositiveIntegerField(default=0)
    female_students = models.PositiveIntegerField(default=0)
    students_with_disability = models.PositiveIntegerField(default=0)
    teachers = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "nsd_enrollment_records"
        ordering = ["school__code", "-academic_year"]
        constraints = [models.UniqueConstraint(fields=["school", "academic_year"], name="uniq_enrollment_per_year")]

    @property
    def total_students(self):
        return self.male_students + self.female_students
