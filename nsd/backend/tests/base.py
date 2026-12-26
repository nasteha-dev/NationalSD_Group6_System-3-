from django.core.management import call_command
from rest_framework.test import APITestCase

from accounts.models import User
from schools.models import District, Region, School

PW = "Nsd@2026demo"


class NSDTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", schools=40, password=PW, verbosity=0)
        cls.bn = Region.objects.get(code="BN")
        cls.br = Region.objects.get(code="BR")
        cls.hodan = District.objects.get(region=cls.bn, name="Hodan")

    def login(self, username):
        r = self.client.post("/api/auth/login/", {"username": username, "password": PW}, format="json")
        assert r.status_code == 200, r.data
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])
        return r.data

    def as_user(self, username):
        self.client.credentials()
        return self.login(username)

    def user(self, username):
        return User.objects.get(username=username)

    def new_school_payload(self, name="Test Unity Primary School", district=None, email=""):
        d = district or self.hodan
        return {"school": {"name": name, "school_type": "PRIMARY", "ownership": "PUBLIC", "region": d.region_id,
                           "district": d.id, "village": "Test", "latitude": "2.05", "longitude": "45.30",
                           "phone": "+252 61 1234567", "email": email, "established_year": 2024, "status": "ACTIVE"},
                "contacts": [{"full_name": "Ali Test", "role": "HEAD_TEACHER", "phone": "+252 61 7654321"}],
                "buildings": [{"name": "Block A", "building_type": "CLASSROOM_BLOCK", "classrooms": 4,
                               "condition": "GOOD", "maintenance_status": "NONE"}],
                "facilities": [{"facility_type": "WATER", "is_available": True, "quantity": 1, "condition": "GOOD"}],
                "enrollments": [{"academic_year": "2025-2026", "male_students": 100, "female_students": 90,
                                 "teachers": 6}]}

    def create(self, payload, request_type="NEW_SCHOOL", action="CREATE", school_id=None, target_id=None, submit=False):
        return self.client.post("/api/requests/", {"request_type": request_type, "action": action, "payload": payload,
                                                   "school_id": school_id, "target_id": target_id, "submit": submit},
                                format="json")
