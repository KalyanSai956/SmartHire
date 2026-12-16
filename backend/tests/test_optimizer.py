import unittest

from backend.services.resume_rewriter import matching, optimizer, report, service
from backend.services.resume_rewriter.extractor import _normalise_pdf_bullets


class OptimizerTests(unittest.TestCase):
    def test_long_project_description_keeps_tool_and_subject(self):
        line = "Built a reporting platform that scores records against internal criteria across six distinct areas of business activity, using Python scripts to check every field in the source."
        self.assertIn(
            line.replace(", using Python", ". The platform uses Python"),
            service.variants(line, {"python"}),
        )
        uncertain = line.replace("that scores", "that could score")
        self.assertFalse(
            any(
                "The platform uses" in v
                for v in service.variants(uncertain, {"python"})
            )
        )

    def test_wrapped_tool_names_stay_with_bullet(self):
        from backend.services.resume_rewriter.extractor import _classify, _RawLine

        lines = [
            _RawLine(t)
            for t in [
                "Example Person",
                "Projects",
                "- Replaced the test harness with",
                "ONNX and WeasyPrint.",
            ]
        ]
        blocks = _classify(lines, merge_wrapped=True)
        self.assertEqual(blocks[-1].kind, "bullet")
        self.assertTrue(blocks[-1].text.endswith("with ONNX and WeasyPrint."))

    def test_only_first_person_cleanup_is_free(self):
        self.assertFalse(
            service.changed(
                {
                    "blocks": [
                        {
                            "text": "I developed Python tools",
                            "proposal": "Developed Python tools.",
                        }
                    ]
                }
            )
        )

    def test_profile_removes_filler_and_separates_roles(self):
        jd = "Requirements\nPython and RESTful APIs\nResponsibilities\nMaintain SQL dashboards\nBenefits\nPaid holidays\nPreferred\nK8s and Postgres"
        profile = matching.job_profile(jd, matching.requirements(jd))
        self.assertEqual(profile["required"], ["python", "rest api"])
        self.assertEqual(profile["responsibilities"], ["sql", "dashboard"])
        self.assertEqual(profile["preferred"], ["kubernetes", "postgresql"])
        jd += "\n" + " ".join("description" + str(i) for i in range(155))
        profile = matching.job_profile(jd, matching.requirements(jd))
        self.assertLessEqual(sum(map(len, profile.values())), 40)
        self.assertIn("python", profile["required"])

    def test_metrics_and_pdf_bullets(self):
        self.assertEqual(
            _normalise_pdf_bullets("\u2219Built Python tools"),
            "\u2022 Built Python tools",
        )
        for noun in ("participants", "active users"):
            data = self.document(f"Supported 120 {noun} at a Python workshop.")
            self.assertIn(
                "1 include a measure",
                report.score(data, "text")["categories"][-2]["detail"],
            )

    def document(self, text):
        return {
            "blocks": [
                {
                    "idx": 0,
                    "text": text,
                    "kind": "paragraph",
                    "section_key": "experience",
                    "rewritable": True,
                }
            ],
            "warnings": [],
            "evidence": [[0]],
            "terms": ["python", "azure"],
            "profile": {"required": ["python"]},
        }

    def test_preserves_facts_and_reject_restores_format(self):
        data = self.document("I provided assistance with Python testing for users.")
        facts = {0: [("Number of users", "25")]}
        choices = service.candidates(data, facts)
        service.verify(data, choices, service.local_rewrite(data, choices))
        optimizer.select(data, choices, facts)
        b = data["blocks"][0]
        self.assertIn("25 users", b["current"])
        self.assertGreater(data["compared"], 1)
        self.assertEqual(report.display_kind(b), "bullet")
        self.assertEqual(
            report.score(data, "current")["points"]["ATS formatting (10)"]
            - report.score(data, "text")["points"]["ATS formatting (10)"],
            4,
        )
        self.assertEqual(report.display_kind(b, "text"), "paragraph")
        self.assertEqual(report.score(data, "current")["missing"], ["azure"])
        self.assertGreaterEqual(
            report.score(data, "current")["score"], report.score(data, "text")["score"]
        )
        b["current"] = b["text"]
        self.assertEqual(report.score(data, "current"), report.score(data, "text"))

    def test_retrieval_keeps_every_direct_match(self):
        from unittest.mock import patch

        data = self.document("Built Python tools for users.")
        data["requirements"] = ["Python"]
        data["blocks"] = [
            dict(data["blocks"][0], idx=i, section="Experience") for i in range(10)
        ]
        with patch.object(service.hybrid, "index"):
            service.index(data)
        self.assertEqual(set(service.retrieve(data)[0]), set(range(10)))

    def test_invented_reply_cannot_win(self):
        data = self.document("I developed Python tools for users.")
        choices = service.candidates(data, {})
        service.verify(data, choices, {"0": "Led Azure migration for 400 customers."})
        optimizer.select(data, choices, {})
        self.assertFalse(service.changed(data))

    def test_no_gain_for_unverified_skill_or_weaker_draft(self):
        data = self.document("Built dashboards using Python.")
        choices = service.candidates(data, {})
        service.verify(data, choices, service.local_rewrite(data, choices))
        optimizer.select(data, choices, {})
        self.assertFalse(service.changed(data))
        self.assertEqual(report.score(data, "text"), report.score(data, "current"))
