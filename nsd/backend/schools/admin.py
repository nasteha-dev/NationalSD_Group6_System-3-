from django.contrib import admin

from .models import Building, District, EnrollmentRecord, Facility, Region, School, SchoolContact

for m in (Region, District, SchoolContact, Building, Facility, EnrollmentRecord):
    admin.site.register(m)


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "school_type", "ownership", "region", "district", "status")
    list_filter = ("region", "school_type", "ownership", "status")
    search_fields = ("code", "name")
