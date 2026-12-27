import json
import subprocess
import sys
import unittest
from pathlib import Path

from citation_audit import audit

ROOT = Path(__file__).resolve().parents[1]


def example(name="counterexample"):
    return json.loads(
        (ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8")
    )


class AuditTests(unittest.TestCase):
    def test_export(self):
        self.assertEqual(
            audit(example("trace")), dict(rounds=2, findings=5, attributed=5, issues=[])
        )

    def test_future_source_and_second_quote(self):
        report = audit(example())
        self.assertEqual(report["attributed"], 1)
        self.assertEqual(
            report["issues"],
            [
                dict(round=1, finding=1, evidence=1, source=2, code="future_source"),
                dict(round=2, finding=1, evidence=2, source=2, code="quote_mismatch"),
            ],
        )
        self.assertNotIn("性能提升", json.dumps(report, ensure_ascii=False))

    def test_bounds(self):
        for value in (-1, 0, 3):
            t = example()
            t["history"][0]["draft"]["findings"][0]["evidence"][0]["source"] = value
            self.assertEqual(audit(t)["issues"][0]["code"], "invalid_source")

    def test_empty_quote_and_absent_evidence(self):
        for evidence, code in (
            ([], "missing_evidence"),
            ([{"source": 1, "quote": " "}], "empty_quote"),
        ):
            t = example()
            t["history"][0]["draft"]["findings"][0]["evidence"] = evidence
            self.assertEqual(audit(t)["issues"][0]["code"], code)

    def test_no_claims_is_not_a_pass(self):
        t = dict(sources=[], history=[dict(added=0, draft=dict(findings=[]))])
        self.assertEqual(audit(t)["issues"], [dict(code="no_findings")])

    def test_bad_counts_and_types(self):
        for n in (True, -1, 0, 2, 3, "1"):
            t = example()
            t["history"][0]["added"] = n
            with self.assertRaises(ValueError):
                audit(t)

    def test_boolean_is_not_a_source_id(self):
        t = example()
        t["history"][0]["draft"]["findings"][0]["evidence"][0]["source"] = True
        with self.assertRaises(ValueError):
            audit(t)

    def test_cli(self):
        for name, status in (("trace", 0), ("counterexample", 1), ("missing", 2)):
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "citation_audit.py"),
                    str(ROOT / "examples" / (name + ".json")),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, status)
            if status != 2:
                self.assertEqual(json.loads(result.stdout), audit(example(name)))
