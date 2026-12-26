from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("regions", views.RegionViewSet, basename="region")
router.register("districts", views.DistrictViewSet, basename="district")
router.register("schools", views.SchoolViewSet, basename="school")
router.register("buildings", views.BuildingViewSet, basename="building")
router.register("facility-overview", views.FacilityOverviewViewSet, basename="facility-overview")
router.register("enrollments", views.EnrollmentViewSet, basename="enrollment")
urlpatterns = router.urls
