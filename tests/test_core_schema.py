"""The shared LinkML core can be imported by future header types (spec 004)."""

import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_linkml import constraints


def skip_missing_history(message):
    """Skip a test that needs a release tag or commit this clone lacks, except in CI,
    where the workflow fetches every tag and a missing one is a failure (#331 review)."""
    if os.environ.get("CI"):
        raise AssertionError(f"{message} (CI fetches the full history, so this is a failure)")
    raise unittest.SkipTest(message)


spec = importlib.util.spec_from_file_location(
    "generator", ROOT / "json-schema-generator.py"
)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)

CORE_REQUIRED = [
    "schema", "schemaVersion", "taxon", "version", "metadataAuthor",
    "dateCreated", "checksum",
]
CORE_OPTIONAL = [
    "identifier", "accessionID", "scholarlyArticle", "documentation",
    "relatedLink", "funding", "reuseConditions", "voucherSpecimen",
]
FHR_ONLY = [
    "genome", "genomeSynonym", "assemblyAuthor", "instrument", "masking",
    "vitalStats", "assemblySoftware", "assemblyProtocol", "seqcol_id",
]
CHECKSUM = "A" * 43 + "="


class CoreSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.published = json.loads((ROOT / "fhr.json").read_text())
        cls.fhr = generator.generate()
        cls.stub = generator.generate_from(ROOT / "tests/fixtures/fhp_stub.yaml")
        cls.validator = Draft202012Validator(cls.stub, format_checker=FormatChecker())
        example = json.loads((ROOT / "examples/example.fhr.json").read_text())
        cls.instance = {key: example[key] for key in CORE_REQUIRED}
        cls.instance["proteome"] = "Example proteome"
        cls.instance["derivedFrom"] = [{
            "headerType": "FHR",
            "checksum": CHECKSUM,
            "seqcol_id": "a" * 32,
            "accessionID": {"name": "GCA_000001405.29"},
            "relationship": "translatedFrom",
        }]

    def test_stub_has_core_slots_and_derived_from(self):
        properties = set(self.stub["properties"])
        self.assertEqual(
            properties, set(CORE_REQUIRED + CORE_OPTIONAL + ["proteome", "derivedFrom"])
        )
        self.assertEqual(set(self.stub["required"]), set(CORE_REQUIRED + ["proteome"]))
        self.assertFalse(properties & set(FHR_ONLY))
        self.assertIn("DerivedFrom", self.stub["$defs"])

    def test_core_slots_keep_published_fhr_constraints(self):
        """The core keeps the FHR 2.x slot constraints, which FHT 1.0 also imports. The
        FHR 3.0, FHP 2.0 and FHGFF3 2.0 constraints (specs/016) are added after
        generation for those types only, so the core is compared with the last FHR 2.x
        release, v0.8.0, read from its tag."""
        shown = subprocess.run(["git", "show", "v0.8.0:fhr.json"], cwd=ROOT,
                               capture_output=True)
        if shown.returncode:
            skip_missing_history("v0.8.0 is not available; run git fetch --tags")
        released = json.loads(shown.stdout)
        stub = constraints(self.stub, self.stub)["properties"]
        published = constraints(released, released)["properties"]
        for name in CORE_REQUIRED + CORE_OPTIONAL:
            with self.subTest(slot=name):
                expected = dict(published[name])
                if name == "schemaVersion":
                    # The core gives the "MAJOR.MINOR" form; each header type pins its
                    # accepted values (docs/SCHEMA-VERSIONS.md).
                    self.assertEqual(expected.pop("enum"), ["2.0", "2.1"])
                self.assertEqual(stub[name], expected)

    def test_fhr_contract_has_no_derived_from(self):
        self.assertNotIn("derivedFrom", self.fhr["properties"])
        self.assertNotIn("derivedFrom", self.published["properties"])

    def test_derived_from_valid_and_invalid(self):
        self.validator.check_schema(self.stub)
        self.validator.validate(self.instance)
        minimal = copy.deepcopy(self.instance)
        minimal["derivedFrom"] = [
            {"headerType": "FHGFF3", "checksum": CHECKSUM, "relationship": "annotates"}
        ]
        self.validator.validate(minimal)
        for key, value in [
            ("headerType", "FHX"),
            ("relationship", "derivedFrom"),
            ("checksum", "A" * 43 + "\n"),
            ("seqcol_id", "a" * 32 + "\n"),
            ("unknownField", "x"),
        ]:
            with self.subTest(key=key):
                instance = copy.deepcopy(self.instance)
                instance["derivedFrom"][0][key] = value
                self.assertFalse(self.validator.is_valid(instance))
        for key in ("headerType", "checksum", "relationship"):
            with self.subTest(missing=key):
                instance = copy.deepcopy(self.instance)
                del instance["derivedFrom"][0][key]
                self.assertFalse(self.validator.is_valid(instance))



class TrailingLineFeedGuardTests(unittest.TestCase):
    """Every "$"-anchored string pattern of FHR 3.0, FHP 2.0 and FHGFF3 2.0 is guarded
    against a final line feed (#331): Python re, PCRE and Java match "$" before one."""

    @staticmethod
    def anchored(node, pointer=""):
        if isinstance(node, dict):
            pattern = node.get("pattern")
            if isinstance(pattern, str) and pattern.endswith("$"):
                yield pointer, node
            for key, value in node.items():
                if key not in ("not", "propertyNames"):
                    yield from TrailingLineFeedGuardTests.anchored(value, f"{pointer}/{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from TrailingLineFeedGuardTests.anchored(value, f"{pointer}/{index}")

    def test_every_anchored_pattern_has_a_bound(self):
        for name in ("fhr.json", "fhp.json", "fhgff3.json"):
            schema = json.loads((ROOT / name).read_text(encoding="utf-8"))
            found = list(self.anchored(schema))
            self.assertTrue(found, name)
            for pointer, node in found:
                with self.subTest(schema=name, pointer=pointer):
                    bounded = {"maxLength", "enum", "const"} & set(node)
                    self.assertTrue(bounded or node.get("not") == {"pattern": "\n"},
                                    "no maxLength, enum, const or line-feed guard")

    def test_python_re_rejects_a_trailing_line_feed(self):
        # Plain Python jsonschema (Python re "$", format asserted), no ECMA-262 shim:
        # the record is valid, and each value with a line feed appended is not.
        def appended(record, *path):
            record = copy.deepcopy(record)
            node = record
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] += "\n"
            return record

        fhr = json.loads((ROOT / "examples/prepared/minimal.fhr.json").read_text(encoding="utf-8"))
        fhr["identifier"] = ["doi:10.0000/synthetic"]
        fhp = json.loads((ROOT / "examples/fhp/prepared/minimal-predicted.fhp.json")
                         .read_text(encoding="utf-8"))
        fhp["completeness"] = {"lineageDataset": "primates_odb10", "completeSingle": 1,
                               "completeDuplicated": 0, "fragmented": 0, "missing": 1,
                               "total": 2}
        cases = {"fhr.json": (fhr, [("masking",), ("identifier", 0), ("taxon", "uri"),
                                    ("schema",), ("relatedLink", 0), ("accessionID", "url"),
                                    ("metadataAuthor", 0, "uri"), ("assemblyAuthor", 0, "uri")]),
                 "fhp.json": (fhp, [("completeness", "lineageDataset"), ("taxon", "uri"),
                                    ("predictionSoftware", 0, "uri")])}
        for name, (record, paths) in cases.items():
            schema = json.loads((ROOT / name).read_text(encoding="utf-8"))
            validator = Draft202012Validator(schema, format_checker=FormatChecker())
            self.assertTrue(validator.is_valid(record), name)
            for path in paths:
                with self.subTest(schema=name, path=path):
                    self.assertFalse(validator.is_valid(appended(record, *path)))

if __name__ == "__main__":
    unittest.main()
