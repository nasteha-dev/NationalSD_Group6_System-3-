from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.dashboard),
    path("reports/", views.report_types),
    path("reports/<str:report_type>/", views.report),
]
