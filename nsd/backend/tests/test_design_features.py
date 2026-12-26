import io
import tempfile

from django.test import override_settings

from PIL import Image

from approvals.models import ApprovalRequest
from schools.models import Building, School

from .base import PW, NSDTestCase


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (20, 120, 200)).save(buf, "PNG")
    buf.seek(0)
    buf.name = "school.png"
    return buf


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="nsd_test_media_"))
class DesignFeatureTests(NSDTestCase):
    def test_login_with_email(self):
        u = self.user("ministry")
        r = self.client.post("/api/auth/login/", {"username": u.email.upper(), "password": PW}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_photo_applied_only_on_approval(self):
        self.login("dataentry.banaadir")
        rid = self.create(self.new_school_payload("Photo Test School")).data["id"]
        r = self.client.post(f"/api/requests/{rid}/photo/", {"photo": png_bytes()}, format="multipart")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["photo"].startswith("/media/requests/"))
        bad = io.BytesIO(b"not an image"); bad.name = "x.png"
        self.assertEqual(self.client.post(f"/api/requests/{rid}/photo/", {"photo": bad}, format="multipart").status_code, 400)
        self.client.post(f"/api/requests/{rid}/submit/")
        self.as_user("regional.banaadir")
        self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        self.as_user("ministry")
        self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve"}, format="json")
        school = ApprovalRequest.objects.get(pk=rid).school
        self.assertTrue(school.photo.name.startswith("requests/"))

    def test_cross_school_lists_are_scoped(self):
        self.login("dataentry.bari")
        r = self.client.get("/api/buildings/?page_size=500")
        self.assertEqual(r.data["count"], Building.objects.filter(school__region=self.br).count())
        st = self.client.get("/api/buildings/stats/").data
        self.assertEqual(sum(x["count"] for x in st["by_condition"]), st["total"])
        r = self.client.get("/api/facility-overview/?page_size=500")
        self.assertEqual(r.data["count"], School.objects.filter(region=self.br).count())
        r = self.client.get("/api/enrollments/?page_size=500")
        self.assertTrue(all(x["region"] == "Bari" for x in r.data["results"]))

    def test_notifications(self):
        self.login("regional.banaadir")
        items = self.client.get("/api/requests/notifications/").data
        self.assertTrue(any(i["kind"] == "action" for i in items))
