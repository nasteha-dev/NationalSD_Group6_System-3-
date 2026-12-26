from types import SimpleNamespace
from unittest import mock

from django.db.models import Sum
from django.test import override_settings

from approvals.models import ApprovalRequest
from schools.models import EnrollmentRecord, School

from .base import NSDTestCase


class DashboardReportTests(NSDTestCase):
    def test_dashboard_matches_database(self):
        self.login("ministry")
        d = self.client.get("/api/dashboard/").data
        k = d["kpis"]
        self.assertEqual(k["total_schools"], School.objects.count())
        year = EnrollmentRecord.objects.order_by("-academic_year").first().academic_year
        agg = EnrollmentRecord.objects.filter(academic_year=year).aggregate(m=Sum("male_students"), f=Sum("female_students"))
        self.assertEqual(k["total_students"], agg["m"] + agg["f"])
        self.assertEqual(k["pending_approvals"], ApprovalRequest.objects.filter(status__in=["PENDING", "REVIEW"]).count())
        self.assertEqual(sum(r["schools"] for r in d["schools_by_region"]), School.objects.count())
        self.assertEqual(sum(x["count"] for x in d["ownership"]), School.objects.count())

    def test_exports_produce_real_files(self):
        self.login("ministry")
        for rep in ("national", "directory", "enrollment", "infrastructure", "approvals"):
            pdf = self.client.get(f"/api/reports/{rep}/?export=pdf")
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.content.startswith(b"%PDF"), rep)
            xl = self.client.get(f"/api/reports/{rep}/?export=xlsx")
            self.assertTrue(xl.content.startswith(b"PK"), rep)
        r = self.client.get(f"/api/reports/regional/?region={self.bn.id}")
        self.assertEqual(len(r.data["rows"]), School.objects.filter(region=self.bn).count())

    def test_directory_filters(self):
        self.login("ministry")
        r = self.client.get(f"/api/reports/directory/?region={self.br.id}&ownership=PUBLIC")
        self.assertEqual(len(r.data["rows"]), School.objects.filter(region=self.br, ownership="PUBLIC").count())


class ChatbotTests(NSDTestCase):
    def ask(self, q, sid=None):
        r = self.client.post("/api/chat/sessions/ask/", {"message": q, "session_id": sid}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        return r.data

    def test_counts_come_from_database(self):
        self.login("ministry")
        n = School.objects.filter(region=self.bn).count()
        a = self.ask("How many schools are registered in Banaadir?")["message"]["content"]
        self.assertIn(f"**{n}**", a)
        a = self.ask("How many schools are registered nationally?")["message"]["content"]
        self.assertIn(f"**{School.objects.count()}**", a)

    def test_pending_requests_are_not_counted_as_schools(self):
        self.login("dataentry.banaadir")
        self.create(self.new_school_payload("Ghost Pending School"), submit=True)
        self.as_user("ministry")
        a = self.ask("How many schools are registered in Banaadir?")["message"]["content"]
        self.assertIn(f"**{School.objects.filter(region=self.bn).count()}**", a)
        a = self.ask("tell me about Ghost Pending School")["message"]["content"]
        self.assertIn("No approved school", a)

    def test_regional_user_cannot_query_other_region(self):
        self.login("dataentry.bari")
        a = self.ask("How many schools are registered in Banaadir?")["message"]["content"]
        self.assertIn("restricted", a.lower())

    def test_somali_question_and_followup_context(self):
        self.login("ministry")
        d = self.ask("Imisa dugsi ayaa ka diiwaan gashan Bari?")
        self.assertIn(f"**{School.objects.filter(region=self.br).count()}**", d["message"]["content"])
        self.assertIn("dugsi", d["message"]["content"])
        d2 = self.ask("what about Banaadir?", d["session_id"])
        self.assertIn(f"**{School.objects.filter(region=self.bn).count()}**", d2["message"]["content"])

    def test_unrelated_question_not_answered_with_made_up_data(self):
        self.login("ministry")
        a = self.ask("Who won the football match yesterday?")["message"]["content"]
        self.assertIn("only answer", a)

    @override_settings(AI_PROVIDER="anthropic", ANTHROPIC_API_KEY="test-key")
    def test_llm_mode_uses_safe_tools(self):
        """Simulate the LLM: it asks for the count_schools tool, then answers from the tool result."""
        calls = []

        def fake_create(**kw):
            calls.append(kw)
            if len(calls) == 1:
                block = mock.Mock(type="tool_use", id="t1", input={"region": "Banaadir"})
                block.name = "count_schools"
                block.model_dump.return_value = {"type": "tool_use", "id": "t1", "name": "count_schools",
                                                 "input": {"region": "Banaadir"}}
                return SimpleNamespace(stop_reason="tool_use", content=[block])
            tool_result = kw["messages"][-1]["content"][0]["content"]
            return SimpleNamespace(stop_reason="end_turn",
                                   content=[SimpleNamespace(type="text", text=f"From database: {tool_result}")])

        fake_client = mock.Mock()
        fake_client.messages.create.side_effect = fake_create
        with mock.patch("anthropic.Anthropic", return_value=fake_client):
            self.login("ministry")
            d = self.ask("How many schools in Banaadir?")
        self.assertEqual(d["message"]["engine"], "anthropic")
        self.assertIn(f'"count": {School.objects.filter(region=self.bn).count()}', d["message"]["content"])
        self.assertEqual(d["message"]["tools_used"][0]["tool"], "count_schools")
        self.assertIn("tools", calls[0])

    @override_settings(AI_PROVIDER="anthropic", ANTHROPIC_API_KEY="bad-key")
    def test_llm_failure_falls_back(self):
        with mock.patch("anthropic.Anthropic", side_effect=RuntimeError("network down")):
            self.login("ministry")
            d = self.ask("How many schools are registered nationally?")
        self.assertIn("builtin", d["message"]["engine"])
        self.assertIn(f"**{School.objects.count()}**", d["message"]["content"])
