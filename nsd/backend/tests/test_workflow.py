from approvals.models import ApprovalRequest
from audit.models import AuditLog
from schools.models import School

from .base import NSDTestCase


class WorkflowTests(NSDTestCase):
    def _full_flow(self, payload):
        self.login("dataentry.banaadir")
        r = self.create(payload)
        self.assertEqual(r.status_code, 201, r.data)
        rid = r.data["id"]
        self.assertEqual(r.data["status"], "DRAFT")
        self.assertEqual(self.client.post(f"/api/requests/{rid}/submit/").data["status"], "PENDING")
        self.as_user("regional.banaadir")
        r = self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        self.assertEqual(r.data["status"], "REVIEW", r.data)
        self.as_user("ministry")
        r = self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve", "comment": "OK"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        return ApprovalRequest.objects.get(pk=rid)

    def test_new_school_full_workflow(self):
        before = School.objects.count()
        req = self._full_flow(self.new_school_payload())
        self.assertEqual(req.status, "APPROVED")
        self.assertEqual(School.objects.count(), before + 1)
        s = req.school
        self.assertRegex(s.code, r"^SCH-\d{6}$")
        self.assertEqual(s.contacts.count(), 1)
        self.assertTrue(s.contacts.first().is_primary)
        self.assertEqual(s.buildings.count(), 1)
        self.assertEqual(s.facilities.count(), 1)
        self.assertEqual(s.enrollments.get().total_students, 190)
        self.assertEqual([h.action for h in req.history.all()], ["CREATED", "SUBMITTED", "VERIFIED", "APPROVED"])
        self.assertTrue(AuditLog.objects.filter(action="REQUEST_APPROVED", entity_id=req.reference).exists())

    def test_school_codes_unique_and_sequential(self):
        a = self._full_flow(self.new_school_payload("Alpha Test School")).school
        b = self._full_flow(self.new_school_payload("Beta Test School")).school
        self.assertEqual(int(b.code[4:]), int(a.code[4:]) + 1)

    def test_pending_school_not_created_before_approval(self):
        self.login("dataentry.banaadir")
        before = School.objects.count()
        self.create(self.new_school_payload(), submit=True)
        self.assertEqual(School.objects.count(), before)

    def test_duplicate_school_blocked(self):
        existing = School.objects.filter(region=self.bn).first()
        self.login("dataentry.banaadir")
        payload = self.new_school_payload(name=existing.name.upper() + " ", district=existing.district)
        r = self.create(payload, submit=True)
        self.assertEqual(r.status_code, 400)
        self.assertIn("duplicate", str(r.data).lower())
        r = self.client.post("/api/schools/check-duplicate/", {"name": existing.name, "district": existing.district_id},
                             format="json")
        self.assertTrue(r.data["blocking"])

    def test_duplicate_open_registration_blocked(self):
        self.login("dataentry.banaadir")
        self.assertEqual(self.create(self.new_school_payload("Twin Test School"), submit=True).status_code, 201)
        self.assertEqual(self.create(self.new_school_payload("Twin Test School"), submit=True).status_code, 400)

    def test_update_does_not_touch_official_until_approved(self):
        school = School.objects.filter(region=self.bn, status="ACTIVE").exclude(
            requests__status__in=ApprovalRequest.OPEN_STATUSES).first()
        old_village, old_version = school.village, school.version
        self.login("dataentry.banaadir")
        r = self.create({"village": "Changed Village"}, "SCHOOL_UPDATE", "UPDATE", school_id=school.id, submit=True)
        self.assertEqual(r.status_code, 201, r.data)
        school.refresh_from_db()
        self.assertEqual(school.village, old_village)
        self.assertEqual(r.data["original"]["village"], old_village)
        rid = r.data["id"]
        self.as_user("regional.banaadir")
        self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        school.refresh_from_db()
        self.assertEqual(school.village, old_village)
        self.as_user("ministry")
        self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve"}, format="json")
        school.refresh_from_db()
        self.assertEqual(school.village, "Changed Village")
        self.assertEqual(school.version, old_version + 1)

    def test_return_and_reject_require_reason_and_resubmit(self):
        self.login("dataentry.banaadir")
        rid = self.create(self.new_school_payload("Return Test School"), submit=True).data["id"]
        self.as_user("regional.banaadir")
        self.assertEqual(self.client.post(f"/api/requests/{rid}/verify/", {"decision": "return"}, format="json").status_code, 400)
        r = self.client.post(f"/api/requests/{rid}/verify/", {"decision": "return", "comment": "Fix GPS"}, format="json")
        self.assertEqual(r.data["status"], "RETURNED")
        self.as_user("dataentry.banaadir")
        payload = self.new_school_payload("Return Test School")
        payload["school"]["latitude"] = "2.06"
        r = self.client.patch(f"/api/requests/{rid}/", {"payload": payload, "submit": True}, format="json")
        self.assertEqual(r.data["status"], "PENDING", r.data)
        self.as_user("regional.banaadir")
        self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        self.as_user("ministry")
        self.assertEqual(self.client.post(f"/api/requests/{rid}/decide/", {"decision": "reject"}, format="json").status_code, 400)
        r = self.client.post(f"/api/requests/{rid}/decide/", {"decision": "reject", "comment": "Not a real school"}, format="json")
        self.assertEqual(r.data["status"], "REJECTED")
        self.assertFalse(School.objects.filter(name="Return Test School").exists())

    def test_wrong_roles_cannot_act(self):
        self.login("dataentry.banaadir")
        rid = self.create(self.new_school_payload("Role Test School"), submit=True).data["id"]
        # data entry cannot verify; other region officer cannot verify; ministry cannot decide before verification
        self.assertEqual(self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json").status_code, 403)
        self.as_user("regional.bari")
        self.assertIn(self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json").status_code, (403, 404))
        self.as_user("ministry")
        self.assertEqual(self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve"}, format="json").status_code, 400)
        self.as_user("admin")
        self.assertEqual(self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve"}, format="json").status_code, 403)

    def test_regional_officer_submission_goes_to_review(self):
        self.login("regional.banaadir")
        r = self.create(self.new_school_payload("RO Direct School"), submit=True)
        self.assertEqual(r.data["status"], "REVIEW")

    def test_one_open_request_per_record_and_version_conflict(self):
        school = School.objects.filter(region=self.bn).exclude(
            requests__status__in=ApprovalRequest.OPEN_STATUSES).first()
        self.login("dataentry.banaadir")
        self.assertEqual(self.create({"village": "A"}, "SCHOOL_UPDATE", "UPDATE", school_id=school.id).status_code, 201)
        self.assertEqual(self.create({"village": "B"}, "SCHOOL_UPDATE", "UPDATE", school_id=school.id).status_code, 400)
        # building change approved first → school version changes → pending profile update can't be approved
        b = school.buildings.first()
        rid_profile = ApprovalRequest.objects.get(school=school, request_type="SCHOOL_UPDATE", status="DRAFT").id
        self.client.post(f"/api/requests/{rid_profile}/submit/")
        data = {"name": b.name, "building_type": b.building_type, "classrooms": b.classrooms + 1,
                "condition": "GOOD", "maintenance_status": "NONE"}
        rid_b = self.create(data, "BUILDING", "UPDATE", school_id=school.id, target_id=b.id, submit=True).data["id"]
        self.as_user("regional.banaadir")
        for rid in (rid_profile, rid_b):
            self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        self.as_user("ministry")
        self.assertEqual(self.client.post(f"/api/requests/{rid_b}/decide/", {"decision": "approve"}, format="json").status_code, 200)
        r = self.client.post(f"/api/requests/{rid_profile}/decide/", {"decision": "approve"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("changed", str(r.data))

    def test_child_records_are_linked_to_school(self):
        school = School.objects.filter(region=self.bn).first()
        self.login("dataentry.banaadir")
        r = self.create({"facility_type": "INTERNET", "is_available": True, "quantity": 1, "condition": "GOOD"},
                        "FACILITY", "CREATE", school_id=school.id, submit=True)
        if r.status_code == 400:  # school already has an INTERNET row → update instead
            self.assertIn("already has", str(r.data))
            return
        rid = r.data["id"]
        self.as_user("regional.banaadir")
        self.client.post(f"/api/requests/{rid}/verify/", {"decision": "verify"}, format="json")
        self.as_user("ministry")
        self.client.post(f"/api/requests/{rid}/decide/", {"decision": "approve"}, format="json")
        self.assertTrue(school.facilities.filter(facility_type="INTERNET").exists())

    def test_enrollment_validation(self):
        school = School.objects.filter(region=self.bn).first()
        self.login("dataentry.banaadir")
        bad = self.create({"academic_year": "2025-2027", "male_students": 1, "female_students": 1, "teachers": 1},
                          "ENROLLMENT", "CREATE", school_id=school.id)
        self.assertEqual(bad.status_code, 400)
        y = school.enrollments.first()
        if y:
            dup = self.create({"academic_year": y.academic_year, "male_students": 1, "female_students": 1},
                              "ENROLLMENT", "CREATE", school_id=school.id)
            self.assertEqual(dup.status_code, 400)

    def test_poor_building_requires_maintenance_status(self):
        school = School.objects.filter(region=self.bn).first()
        self.login("dataentry.banaadir")
        r = self.create({"name": "New Block Z", "condition": "CRITICAL", "maintenance_status": "NONE"},
                        "BUILDING", "CREATE", school_id=school.id)
        self.assertEqual(r.status_code, 400)
