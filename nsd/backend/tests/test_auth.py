from django.conf import settings

from audit.models import AuditLog

from .base import PW, NSDTestCase


class AuthTests(NSDTestCase):
    def test_login_returns_tokens_and_role(self):
        data = self.login("dataentry.banaadir")
        self.assertIn("access", data)
        self.assertEqual(data["user"]["role"], "DATA_ENTRY")
        self.assertIn("school.propose", data["user"]["permissions"])

    def test_passwords_are_hashed(self):
        u = self.user("ministry")
        self.assertNotEqual(u.password, PW)
        self.assertTrue(u.password.startswith("pbkdf2_sha256$"))

    def test_account_locks_after_three_failures(self):
        for i in range(settings.MAX_FAILED_LOGINS - 1):
            r = self.client.post("/api/auth/login/", {"username": "dataentry.bari", "password": "wrong"}, format="json")
            self.assertEqual(r.status_code, 401)
        r = self.client.post("/api/auth/login/", {"username": "dataentry.bari", "password": "wrong"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(r.data["locked"])
        # even the right password is refused now
        r = self.client.post("/api/auth/login/", {"username": "dataentry.bari", "password": PW}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(AuditLog.objects.filter(action="ACCOUNT_LOCKED").exists())
        # admin unlocks
        self.login("admin")
        u = self.user("dataentry.bari")
        self.assertEqual(self.client.post(f"/api/users/{u.id}/unlock/").status_code, 200)
        self.client.credentials()
        self.login("dataentry.bari")

    def test_successful_login_resets_counter(self):
        self.client.post("/api/auth/login/", {"username": "ministry", "password": "x"}, format="json")
        self.login("ministry")
        self.assertEqual(self.user("ministry").failed_login_attempts, 0)

    def test_logout_blacklists_refresh_token(self):
        data = self.login("ministry")
        self.client.post("/api/auth/logout/", {"refresh": data["refresh"]}, format="json")
        r = self.client.post("/api/auth/refresh/", {"refresh": data["refresh"]}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_unauthenticated_access_denied(self):
        self.assertEqual(self.client.get("/api/schools/").status_code, 401)
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 401)

    def test_change_password(self):
        self.login("ministry2")
        r = self.client.post("/api/auth/change-password/", {"current_password": PW, "new_password": "Better#Pass2027"},
                             format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(self.user("ministry2").check_password("Better#Pass2027"))
