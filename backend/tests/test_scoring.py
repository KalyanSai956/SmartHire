"""Synthetic cases for the shared ATS estimator. No model downloads or database."""

import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pdfplumber
from fastapi.testclient import TestClient

from backend import main
from backend.services.resume_rewriter import matching, report, service
from bench.local import resume


def document(*examples):
    blocks = [
        {
            "idx": i,
            "kind": "bullet",
            "section_key": section,
            "section": section.title(),
            "text": text,
            "current": text,
            "rewritable": True,
        }
        for i, (section, text) in enumerate(examples)
    ]
    return {
        "blocks": blocks,
        "terms": ["python", "azure"],
        "profile": {"required": ["python"], "preferred": ["azure"]},
        "requirements": ["Python", "Azure"],
        "warnings": [],
        "version": report.VERSION,
    }


class ScoringTests(unittest.TestCase):
    def test_project_and_work_weights_are_fixed_by_original(self):
        for section, caps, limit in [
            ("projects", [20, 20, 15, 20, 15, 10], 75),
            ("experience", [20, 20, 15, 10, 15, 10, 10], 80),
        ]:
            data = document((section, "Built Python tools for 100 users."))
            before = report.score(data, "text")
            self.assertEqual([c["max"] for c in before["categories"]], caps)
            self.assertEqual(sum(caps), 100)
            self.assertEqual(before["alignment_cap"], limit)
            self.assertEqual(before["points"]["Job keywords (15)"], 10)
            self.assertEqual(before["score"], sum(before["points"].values()))
            self.assertEqual(before, report.score(data, "current"))
            data["blocks"][0]["current"] = ""
            after = report.score(data, "current")
            self.assertEqual(after["track"], before["track"])
            self.assertEqual(after["job_match"], 0)
            self.assertLess(after["score"], before["score"])

    def test_semantic_snapshot_excludes_negation_and_removed_examples(self):
        data = document(
            ("projects", "Built Python tools."),
            ("experience", "No experience with Azure."),
        )
        with patch.object(service.hybrid, "index"):
            service.index(data)
        sims = {(0, 0): 0.8, (0, 1): 0.9, (1, 0): 0.4, (1, 1): 1.0}
        with patch.object(service.hybrid, "similarity", return_value=sims):
            service.retrieve(data)
        data = json.loads(json.dumps(data))
        before = report.score(data, "text")
        self.assertEqual(before["points"]["Semantic relevance (20)"], 12)
        self.assertEqual(before["missing"], ["azure"])
        self.assertEqual(before["points"]["Work experience (15)"], 0)
        data["blocks"][0]["current"] = ""
        after = report.score(data, "current")
        self.assertEqual(after["points"]["Semantic relevance (20)"], 0)
        self.assertEqual(before, report.score(data, "text"))

    def test_no_false_matches_from_skill_lists_or_repetition(self):
        data = document(("projects", "Python, Python, Python"))
        before = report.score(data, "text")
        self.assertEqual(before["points"]["Skill evidence (20)"], 7)
        self.assertEqual(before["points"]["Project relevance (20)"], 0)
        self.assertEqual(before["points"]["Evidence relevance (20)"], 0)
        data["blocks"][0]["current"] = "Python"
        self.assertEqual(
            before["job_match"], report.score(data, "current")["job_match"]
        )

    def test_legacy_report_and_fallback_are_stable(self):
        data = document(("projects", "Used Python for testing."))
        data.update(version=5, after={"score": 49})
        data["terms"] += ["actually", "through", "what", "it"]
        report.refresh_report(data)
        self.assertEqual(data["previous_score"], 49)
        self.assertEqual(data["terms"], ["python", "azure"])
        self.assertEqual(data["after"]["categories"][0]["name"], "Evidence relevance")
        self.assertEqual(data["before"], data["after"])
        saved = json.dumps(data)
        self.assertEqual(json.dumps(report.refresh_report(data)), saved)

    def test_jd_filters_observed_noise_and_preserves_real_technologies(self):
        jd = (
            "At Accenture, what actually happens inside? Go beyond it through AI.\n"
            "Required: LLMs, RAG, front-end, deployment, testing, PostgreSQL"
        )
        profile = matching.job_profile(jd, matching.requirements(jd))
        self.assertEqual(profile["responsibilities"], ["ai"])
        self.assertEqual(
            set(profile["required"]),
            {"llm", "rag", "frontend", "deployment", "testing", "postgresql"},
        )
        self.assertEqual(matching.tokens("Golang"), matching.tokens("Go"))

    def test_quality_is_independent_of_job_and_impact_is_not_a_keyword(self):
        data = document(("projects", "Built Python tools."))
        data["blocks"][0]["current"] = "Built Python tools for 200 users."
        before, after = report.score(data, "text"), report.score(data, "current")
        self.assertGreater(after["resume_quality"], before["resume_quality"])
        self.assertEqual(after["job_match"], before["job_match"])
        data["terms"] = ["java"]
        other = report.score(data, "current")
        self.assertEqual(other["resume_quality"], after["resume_quality"])
        self.assertLess(other["job_match"], after["job_match"])

    def test_saved_result_edit_and_export(self):
        # Exercise the actual API with a synthetic JSON round trip at the DB boundary.
        records = {}
        user = SimpleNamespace(id=uuid4())

        def save(uid, run, data, finish=False):
            self.assertEqual(uid, user.id)
            records[run] = json.dumps(data)

        def read(uid, run, complete=True):
            self.assertEqual(uid, user.id)
            return json.loads(records[run])

        def create(uid, run, data):
            self.assertFalse({"vectors", "idf", "dense"}.intersection(data))
            self.assertTrue(
                {"prompts", "evidence", "relevance", "semantic_hits"} <= data.keys()
            )
            self.assertNotIn(run, records)
            save(uid, run, data)

        def last(response):
            return json.loads(response.text.splitlines()[-1])

        main.app.dependency_overrides[main.get_current_user] = lambda: user
        self.addCleanup(main.app.dependency_overrides.pop, main.get_current_user)
        with (
            TestClient(main.app) as client,
            patch.object(
                main,
                "store",
                SimpleNamespace(
                    create=create,
                    read=read,
                    save=save,
                    quota=lambda *args: None,
                    release=lambda *args: None,
                ),
            ),
            patch.object(service, "groq", return_value={}),
            patch.object(service.hybrid, "index"),
            patch.object(service.hybrid, "grammar"),
        ):
            draft = last(
                client.post(
                    "/api/runs",
                    data={"jd": "Python SQL Kubernetes"},
                    files={"file": ("test.docx", resume())},
                )
            )
            url = "/api/runs/" + draft["id"]
            result = last(client.post(url, json={}))["result"]
            self.assertEqual(result, client.get(url).json())
            self.assertTrue(result["charged"])
            edits = {
                str(b["idx"]): b["text"]
                for b in result["blocks"]
                if b["current"] != b["text"]
            }
            self.assertTrue(edits)
            restored = client.patch(url, json={"edits": edits}).json()
            self.assertEqual(restored["before"], restored["after"])
            self.assertEqual(restored["before"], result["before"])
            self.assertIn("kubernetes", restored["after"]["missing"])
            pdf = client.get(url + "/report/pdf")
            with pdfplumber.open(io.BytesIO(pdf.content)) as report_pdf:
                text = " ".join(page.extract_text() for page in report_pdf.pages)
                self.assertIn("Job match", text)
                self.assertIn("Resume quality", text)
