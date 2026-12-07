# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Compatibility of the assessment report contract (feature 010) across versions.

Report contract 1.1.0 adds the not_assessed reason ``limit-outcome`` (FORMAT.md R13).
These tests compare the current contract with a frozen copy of the 1.0.0 contract
(tests/fixtures/assessment-report/provenance.json) and check, with real reports, that:

- the only differences from 1.0.0 are the ones 1.1.0 declares;
- a 1.1.0 reader reads every 1.0.0 report;
- a 1.0.0 reader keeps reading every report that does not use ``limit-outcome``,
  and rejects one that does at ``report_version``;
- a report records the earliest contract it satisfies.
"""

import copy
import hashlib
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "specs" / "010-fair-header-assessment" / "contracts" / "assessment-report.schema.json"
FIXTURES = ROOT / "tests" / "fixtures" / "assessment-report"
PROVENANCE = json.loads((FIXTURES / "provenance.json").read_text(encoding="utf-8"))
NEW_REASON = "limit-outcome"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def validator(schema):
    return Draft202012Validator(schema, format_checker=FormatChecker())


def errors(schema, report):
    return sorted(error.json_path for error in validator(schema).iter_errors(report))


def not_assessed_reasons(schema):
    for rule in schema["$defs"]["result"]["allOf"]:
        if rule["if"]["properties"]["status"] == {"const": "not_assessed"}:
            return rule["then"]["properties"]["reason"]["enum"]
    raise AssertionError("no not_assessed rule")


class AssessmentReportContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = json.loads(CONTRACT.read_text(encoding="utf-8"))
        cls.v100 = load("assessment-report-1.0.0.schema.json")
        cls.old_report = load("report-1.0.0.json")
        cls.limit_report = load("report-1.1.0-limit-outcome.json")
        cls.diagnostic_report = load("report-1.0.0-invalid-diagnostic.json")

    def test_fixture_bytes_match_their_provenance(self):
        for name, entry in PROVENANCE["files"].items():
            with self.subTest(file=name):
                digest = hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest()
                self.assertEqual(digest, entry["sha256"])

    def test_the_contract_is_well_formed(self):
        Draft202012Validator.check_schema(self.current)
        Draft202012Validator.check_schema(self.v100)

    def test_1_1_0_differs_from_1_0_0_only_as_declared(self):
        """Undo the three declared 1.1.0 changes and the 1.0.0 contract remains."""
        reverted = copy.deepcopy(self.current)
        reverted["description"] = self.v100["description"]
        self.assertEqual(reverted["properties"]["report_version"]["enum"], ["1.0.0", "1.1.0"])
        reverted["properties"]["report_version"] = {"const": "1.0.0"}
        version_rule = reverted["allOf"].pop()
        self.assertEqual(len(version_rule["if"]["anyOf"]), 2)
        self.assertEqual(version_rule["then"], {"properties": {"report_version": {"const": "1.1.0"}}})
        self.assertEqual(version_rule["else"], {"properties": {"report_version": {"const": "1.0.0"}}})
        reasons = not_assessed_reasons(reverted)
        self.assertEqual(reasons[-1], NEW_REASON)
        reasons.pop()
        self.assertEqual(reverted, self.v100)

    def test_reasons_are_only_added(self):
        old, new = not_assessed_reasons(self.v100), not_assessed_reasons(self.current)
        self.assertEqual(new[: len(old)], old)
        self.assertEqual(new[len(old):], [NEW_REASON])

    def test_a_1_0_0_report_is_valid_under_both_contracts(self):
        self.assertEqual(self.old_report["report_version"], "1.0.0")
        self.assertEqual(errors(self.v100, self.old_report), [])
        self.assertEqual(errors(self.current, self.old_report), [])

    def test_a_limit_outcome_report_is_1_1_0(self):
        report = self.limit_report
        self.assertEqual(report["report_version"], "1.1.0")
        self.assertEqual(errors(self.current, report), [])
        conformance = report["conformance"]
        self.assertEqual((conformance["result"], conformance["reason"]), ("not_assessed", NEW_REASON))
        cited = sorted(r["indicator"] for r in report["results"] if r["reason"] == NEW_REASON)
        self.assertEqual(cited, ["RDA-R1.3-01M", "RDA-R1.3-02M"])
        header = [e for e in report["evidence"] if e["convention"] == "fair-bioheaders"]
        self.assertTrue(header)
        for evidence in header:
            self.assertEqual(evidence["concepts"], ["fair-bioheaders-limit-outcome"])

    def test_a_1_0_0_reader_rejects_a_limit_outcome_report_at_its_version(self):
        found = errors(self.v100, self.limit_report)
        self.assertIn("$.report_version", found)
        reasons = {f"$.results[{i}].reason" for i, r in enumerate(self.limit_report["results"])
                   if r["reason"] == NEW_REASON}
        self.assertEqual(set(found) - {"$.report_version"}, reasons)

    def test_a_report_records_the_earliest_contract_it_satisfies(self):
        relabelled = dict(self.old_report, report_version="1.1.0")
        self.assertEqual(errors(self.current, relabelled), ["$.report_version"])
        relabelled = dict(self.limit_report, report_version="1.0.0")
        self.assertEqual(errors(self.current, relabelled), ["$.report_version"])
        relabelled = dict(self.old_report, report_version="1.2.0")
        self.assertIn("$.report_version", errors(self.current, relabelled))

    def test_a_conformance_limit_outcome_alone_requires_1_1_0(self):
        report = copy.deepcopy(self.old_report)
        report["conformance"] = dict(report["conformance"], result="not_assessed",
                                     reason=NEW_REASON, header_type=None, cited_schema=None,
                                     cited_schema_version=None, schema_used=None)
        self.assertEqual(errors(self.current, report), ["$.report_version"])
        report["report_version"] = "1.1.0"
        self.assertEqual(errors(self.current, report), [])

    def test_free_text_limit_outcome_does_not_select_1_1_0(self):
        """Review of #323: under 1.0.0 an invalid conformance carries a free-text reader
        diagnostic. A diagnostic that is, or mentions, "limit-outcome" is not the R13
        reason, so the report stays a valid 1.0.0 report under both contracts."""
        report = self.diagnostic_report
        self.assertEqual(report["report_version"], "1.0.0")
        self.assertEqual((report["conformance"]["result"], report["conformance"]["reason"]),
                         ("invalid", NEW_REASON))
        self.assertEqual(errors(self.v100, report), [])
        self.assertEqual(errors(self.current, report), [])
        self.assertIn("$.report_version", errors(self.current, dict(report, report_version="1.1.0")))
        for text in ("reader error: limit-outcome", "limit-outcome exceeded at x-big", "LIMIT-OUTCOME"):
            for result in ("invalid", "not_assessed"):
                with self.subTest(result=result, reason=text):
                    variant = copy.deepcopy(self.old_report)
                    variant["conformance"] = dict(variant["conformance"], result=result,
                                                  reason=text)
                    self.assertEqual(errors(self.current, variant), [])

    def test_limit_outcome_is_not_assessed_only(self):
        report = copy.deepcopy(self.limit_report)
        index = next(i for i, r in enumerate(report["results"]) if r["reason"] == NEW_REASON)
        report["results"][index]["status"] = "not_applicable"
        self.assertIn(f"$.results[{index}].reason", errors(self.current, report))


if __name__ == "__main__":
    unittest.main()
