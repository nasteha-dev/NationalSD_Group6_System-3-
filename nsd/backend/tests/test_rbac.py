from schools.models import School

from .base import NSDTestCase


class AccessControlTests(NSDTestCase):
    def test_only_admin_manages_users(self):
        for u in ("dataentry.banaadir", "regional.banaadir", "ministry"):
            self.as_user(u)
            self.assertEqual(self.client.get("/api/users/").status_code, 403, u)
        self.as_user("admin")
        self.assertEqual(self.client.get("/api/users/").status_code, 200)

    def test_admin_creates_user_with_region_rule(self):
        self.login("admin")
        r = self.client.post("/api/users/", {"username": "new.de", "first_name": "New", "role_code": "DATA_ENTRY",
                                             "password": "Strong#Pass2026"}, format="json")
        self.assertEqual(r.status_code, 400)  # region required
        r = self.client.post("/api/users/", {"username": "new.de", "first_name": "New", "role_code": "DATA_ENTRY",
                                             "region": self.bn.id, "password": "Strong#Pass2026"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        r = self.client.post("/api/users/", {"username": "weak", "role_code": "MINISTRY", "password": "123"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_audit_log_admin_only(self):
        self.login("ministry")
        self.assertEqual(self.client.get("/api/audit-logs/").status_code, 403)
        self.as_user("admin")
        self.assertEqual(self.client.get("/api/audit-logs/").status_code, 200)

    def test_regional_users_only_see_their_region(self):
        self.login("dataentry.banaadir")
        r = self.client.get("/api/schools/?page_size=200")
        self.assertEqual(r.data["count"], School.objects.filter(region=self.bn).count())
        self.assertTrue(all(s["region"] == self.bn.id for s in r.data["results"]))
        other = School.objects.exclude(region=self.bn).first()
        self.assertEqual(self.client.get(f"/api/schools/{other.id}/").status_code, 404)

    def test_ministry_sees_national(self):
        self.login("ministry")
        self.assertEqual(self.client.get("/api/schools/").data["count"], School.objects.count())

    def test_ministry_cannot_create_requests(self):
        self.login("ministry")
        r = self.create(self.new_school_payload())
        self.assertEqual(r.status_code, 403)

    def test_data_entry_cannot_register_in_other_region(self):
        self.login("dataentry.bari")
        r = self.create(self.new_school_payload())  # Hodan is in Banaadir
        self.assertEqual(r.status_code, 403)

    def test_dashboard_scoped_for_regional_user(self):
        self.login("regional.bari")
        d = self.client.get("/api/dashboard/?region=%d" % self.bn.id).data  # tries to ask for another region
        self.assertEqual(d["kpis"]["total_schools"], School.objects.filter(region=self.br).count())
