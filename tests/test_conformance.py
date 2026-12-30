"""Exercise the conformance vectors, their generator and their checker."""

import gzip
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFORMANCE = ROOT / "conformance"

spec = importlib.util.spec_from_file_location("conformance_checker", ROOT / "scripts/check_conformance.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class EcmaPatternTests(unittest.TestCase):
    def test_empty_classes_keep_their_ecma_meaning(self):
        cases = [
            ("[]a$]", "a]", False), ("[^]$a]", "xa]", False),
            ("[]", "", False), ("[]", "]", False),
            ("[^]", "\n", True), ("[^]", "", False),
            ("^[^]$", "a\n", False), ("^[^]$", "\n", True),
            ("[$]]", "$]", True), (r"[\]$]", "$", True),
            ("a$]", "a]", False), ("[]]$", "]", False),
            (r"\[\]$", "[]", True), ("[a-z]$", "z\n", False),
        ]
        for pattern, value, expected in cases:
            with self.subTest(pattern=pattern, value=value):
                self.assertEqual(checker.schema_validator({"pattern": pattern}).is_valid(value), expected)

    def test_untranslatable_patterns_are_validation_findings(self):
        # An ECMA named capture is deliberately outside this bounded adapter.
        errors = list(checker.schema_validator({"pattern": "(?<word>a)"}).iter_errors("a"))
        self.assertEqual(len(errors), 1)
        self.assertIn("cannot evaluate contract pattern", errors[0].message)
        self.assertEqual(errors[0].validator, "pattern")
        self.assertTrue(checker.schema_validator({"pattern": "(?<word>a)"}).is_valid(7))

    @unittest.skipUnless(shutil.which("node"), "Node is the independent ECMA oracle")
    def test_translation_agrees_with_an_ecma_executor(self):
        patterns = ["[]", "[^]", "[]a$]", "[^]$a]", "[]]$", "[^]$", "[$]]",
                    r"[\]$]", "a$]", r"\[\]$", "[a-z]$", "(^|$)", "^a.b$", "[.]", r"\."]
        values = ["", "a", "a\n", "\n", "\r", "]", "$", "$]", "[]", "xa]", "a]",
                  "a.b", "axb", "a\rb", "a\u2028b", "a\u2029b", "a\u0085b"]
        cases = [[p, v] for p in patterns for v in values]
        result = subprocess.run(["node", "-e", (
            "let s='';process.stdin.on('data',c=>s+=c);process.stdin.on('end',()=>"
            "console.log(JSON.stringify(JSON.parse(s).map(([p,v])=>new RegExp(p).test(v)))));"
        )], input=json.dumps(cases), capture_output=True, text=True, check=True)
        expected = json.loads(result.stdout)
        for (pattern, value), matched in zip(cases, expected):
            with self.subTest(pattern=pattern, value=value):
                self.assertEqual(checker.schema_validator({"pattern": pattern}).is_valid(value), matched)


    @unittest.skipUnless(shutil.which("node"), "Node is the independent ECMA oracle")
    def test_contract_patterns_agree_with_an_ecma_executor(self):
        """Every pattern of the three working-tree contracts, run with the u flag, gives
        the shim's answer on probes for the known dialect differences (#264, #331 N1)."""
        def patterns(node, found):
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == "pattern" and isinstance(value, str):
                        found.add(value)
                    else:
                        patterns(value, found)
            elif isinstance(node, list):
                for value in node:
                    patterns(value, found)
            return found
        found = set()
        for name in ("fhr.json", "fhp.json", "fhgff3.json"):
            patterns(json.loads((ROOT / name).read_text(encoding="utf-8")), found)
        probes = ["doi:a", "doi:a\rb", "doi:\ra", "doi:a\u2028b", "x: \r a", "doi:a\u0085b",
                  "10.1/a\ufeff", "10.1/a\u0085", "a\u001c", "a\n", "a\r", "a\u2028",
                  "https://example.org/x", "https://example.org/x\n",
                  "https://identifiers.org/taxonomy:9606\r", "\ufeff", "\u0085", "\u200b"]
        cases = [[p, v] for p in sorted(found) for v in probes]
        result = subprocess.run(["node", "-e", (
            "let s='';process.stdin.on('data',c=>s+=c);process.stdin.on('end',()=>"
            "console.log(JSON.stringify(JSON.parse(s).map(([p,v])=>new RegExp(p,'u').test(v)))));"
        )], input=json.dumps(cases), capture_output=True, text=True, check=True)
        for (pattern, value), matched in zip(cases, json.loads(result.stdout)):
            with self.subTest(pattern=pattern, value=value):
                self.assertEqual(checker.schema_validator({"pattern": pattern}).is_valid(value),
                                 matched)


class R11LineCheckTests(unittest.TestCase):
    """The standard-library R11 check (review of #331, M6 and N6)."""

    def r11(self, *lines):
        data = b"".join(b";~" + line + b"\n" for line in lines) + b">r\nACGT\n"
        return checker.r11_error(data, "fasta")

    def test_version_forms(self):
        schema = b"schema: https://w3id.org/fair-bioheaders/fhr/v1.0.0"
        marker = b"documentation: 'a@b'"
        self.assertTrue(self.r11(schema, b"schemaVersion: '3.0'", marker))
        self.assertTrue(self.r11(schema, b'"schemaVersion": \'3.0\'', marker))
        self.assertTrue(self.r11(schema, b"schemaVersion: '3.0'  # a comment", marker))
        self.assertTrue(self.r11(schema, b"schemaVersion: '3.0'", b"version: '1'  # ask a@b"))
        self.assertTrue(self.r11(schema, b"schemaVersion: '3.0'", b"documentation: >-", b"  x"))
        self.assertFalse(self.r11(schema, b"schemaVersion: 3.0", marker))  # a number
        self.assertFalse(self.r11(schema, b"schemaVersion: '3'", marker))
        self.assertFalse(self.r11(schema, b"schemaVersion: '2.1'", marker))
        self.assertFalse(self.r11(schema, b"schemaVersion: '3.0'"))

    def test_undecidable_headers_are_not_passed(self):
        flow = b"{schema: https://w3id.org/fair-bioheaders/fhr/v1.0.0, schemaVersion: '3.0'}"
        self.assertIsNone(self.r11(flow, b"documentation: 'a@b'"))
        self.assertIsNone(self.r11(b"documentation: 'a@b'"))


def run(*arguments):
    return subprocess.run([sys.executable, *map(str, arguments)], capture_output=True, text=True)


def feature_vectors(manifest, kind=None):
    """Feature assertions follow explicit retirements; iteration stays current-only."""
    replacements = {r['id']: r.get('replacedBy') for r in manifest.get('retired', [])}
    class CurrentVectors(dict):
        def __missing__(self, identity):
            replacement = replacements.get(identity)
            if replacement and replacement in self:
                return self[replacement]
            raise KeyError(identity)
    return CurrentVectors((v['id'], v) for v in manifest['vectors']
                          if kind is None or v['format'] == kind)


class ConformanceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.manifest = json.loads((CONFORMANCE / "manifest.json").read_text())

    def check(self, *extra, conformance=CONFORMANCE):
        return run(ROOT / "scripts/check_conformance.py", "--conformance", conformance, *extra)

    def copy_vectors(self):
        copy = self.root / "conformance"
        shutil.copytree(CONFORMANCE, copy)
        return copy

    def test_committed_vectors_pass_stdlib_and_schema_checks(self):
        result = self.check("--schema")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: vectors match the generator", result.stdout)
        self.assertIn("ok: valid metadata matches fhr.json (fhp.json for FHP)", result.stdout)

    def test_generator_is_deterministic(self):
        outputs = [self.root / "first", self.root / "second"]
        for output in outputs:
            result = run(ROOT / "scripts/make_conformance.py", "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
        first, second = ({path.relative_to(output): path.read_bytes()
                          for path in output.rglob("*") if path.is_file()} for output in outputs)
        self.assertEqual(first, second)

    def test_modified_vector_is_reported(self):
        copy = self.copy_vectors()
        vector = copy / "valid/fasta-lf.fhr.fasta"
        vector.write_bytes(vector.read_bytes().replace(b"ACGT", b"ACGA", 1))
        result = self.check(conformance=copy)
        self.assertEqual(result.returncode, 1)
        self.assertIn("valid/fasta-lf.fhr.fasta: differs from the generator output", result.stderr)
        self.assertIn("fasta-lf: manifest", result.stderr)

    def test_line_ending_normalization_is_reported(self):
        copy = self.copy_vectors()
        vector = copy / "valid/gfa-crlf.fhr.gfa"
        vector.write_bytes(vector.read_bytes().replace(b"\r\n", b"\n"))
        result = self.check("--skip-regeneration", conformance=copy)
        self.assertEqual(result.returncode, 1)
        self.assertIn("gfa-crlf: manifest", result.stderr)

    def test_extra_file_is_reported(self):
        copy = self.copy_vectors()
        (copy / "invalid/stray.fhr.fasta").write_bytes(b">x\nA\n")
        result = self.check(conformance=copy)
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid/stray.fhr.fasta: not produced by the generator", result.stderr)

    def test_every_rule_is_labelled_and_covered(self):
        labels = [label for document in ("docs/FORMAT.md", "docs/MICRODATA.md", "docs/JSONLD.md",
                                         "docs/FHP.md", "docs/FHGFF3.md",
                                         "docs/SCHEMA-VERSIONS.md")
                  for label in re.findall(r"\[([RMJPGV]\d+)\]", (ROOT / document).read_text())]
        self.assertEqual(labels, list(self.manifest["rules"]))
        for rule, details in self.manifest["rules"].items():
            outcomes = {
                vector["expected"] for vector in self.manifest["vectors"]
                if rule in vector.get("rules", [vector.get("rule")])
            }
            if "notApplicable" in details:
                # No invalid input exists (J7 constrains writers); valid vectors may cite it.
                self.assertNotIn("invalid", outcomes, rule)
            else:
                self.assertEqual(outcomes, {"valid", "invalid"}, rule)

    def test_manifest_fields(self):
        required = json.loads((ROOT / "fhr.json").read_text())["required"]
        for vector in self.manifest["vectors"]:
            # Traceability (conformance/README.md): valid vectors cite `rules` and a
            # `description`; invalid vectors cite one `rule` and a `reason`.
            if vector["expected"] == "valid":
                self.assertTrue(vector["rules"], vector["id"])
                self.assertLessEqual(set(vector["rules"]), self.manifest["rules"].keys(),
                                     vector["id"])
                self.assertTrue(vector["description"].strip(), vector["id"])
                self.assertFalse({"rule", "reason"} & vector.keys(), vector["id"])
            else:
                self.assertIn(vector["rule"], self.manifest["rules"], vector["id"])
                self.assertTrue(vector["reason"].strip(), vector["id"])
                self.assertFalse({"rules", "description"} & vector.keys(), vector["id"])
            self.assertIn(vector["format"],
                          {"fasta", "gfa", "microdata", "jsonld", "fhp-fasta", "fhgff3"})
            self.assertTrue((CONFORMANCE / vector["file"]).is_file(), vector["file"])
            self.assertEqual(vector["file"].split("/")[0], vector["expected"])
            if vector["format"] in {"microdata", "jsonld"}:
                suffix = ".html" if vector["format"] == "microdata" else ".jsonld"
                self.assertTrue(vector["file"].endswith(suffix), vector["file"])
                self.assertNotIn("checksum", vector)
                if vector["expected"] == "valid":
                    self.assertTrue(set(required) <= vector["metadata"].keys(), vector["id"])
                else:
                    self.assertTrue(vector["reason"])
                continue
            if vector["expected"] == "valid":
                self.assertRegex(vector["checksum"], r"^[A-Za-z0-9+/]{43}=$")
                subject = {"fhp-fasta": "proteome", "fhgff3": "annotation"}.get(
                    vector["format"], "genome")
                self.assertTrue({subject, "version"} <= vector["metadata"].keys())
            else:
                self.assertIn(vector["rule"], self.manifest["rules"])
                self.assertTrue(vector["reason"])

    def test_numeric_vectors_cite_r13(self):
        vectors = feature_vectors(self.manifest)
        for name, value in (("fasta-nan-vital-stats", b"gcContent: .nan"),
                            ("fasta-infinity-vital-stats", b"gcContent: .inf")):
            with self.subTest(vector=name):
                vector = vectors[name]
                self.assertEqual((vector["expected"], vector["rule"]), ("invalid", "R13"))
                self.assertIn(value, (CONFORMANCE / vector["file"]).read_bytes())

    def test_huge_integers_and_float_overflow_decision_10(self):
        """R13, decision 10 on #296: integers are exact, only floats overflow."""
        vectors = feature_vectors(self.manifest)
        for name in ("fasta-extension-huge-integer",):
            with self.subTest(vector=name):
                self.assertEqual(vectors[name]["expected"], "valid")
                self.assertIn("R13", vectors[name]["rules"])
                self.assertRegex((CONFORMANCE / vectors[name]["file"]).read_text(), r": 10{399}\n")
                self.assertEqual(vectors[name]["metadata"]["x-big"], int("1" + "0" * 399))
        for name in ("fasta-extension-float-overflow", "fasta-float-overflow-vital-stats"):
            with self.subTest(vector=name):
                vector = vectors[name]
                self.assertEqual((vector["expected"], vector["rule"]), ("invalid", "R13"))
                self.assertIn(b": 1.0e+400", (CONFORMANCE / vector["file"]).read_bytes())

    def test_fhp_vectors(self):
        """specs/006-protein-header contracts/conformance.md."""
        vectors = feature_vectors(self.manifest, "fhp-fasta")
        self.assertEqual(self.manifest["fhpSpecification"], "docs/FHP.md")
        self.assertEqual(len([v for v in vectors.values() if v["expected"] == "valid"]), 25)  # 9 FHP 2.0 and V8 vectors (#330)
        self.assertEqual(len([v for v in vectors.values() if v["expected"] == "invalid"]), 51)  # 2 FHP 2.0 trailing line feed vectors (#331)
        for vector in vectors.values():
            self.assertTrue(vector["file"].endswith(".fhp.fasta")
                            or vector["file"].endswith(".fhp.fasta.gz"), vector["file"])
        body = (CONFORMANCE / vectors["fhp-fasta-lf-canonical-parent"]["file"]).read_bytes().split(b"\n>", 1)[1]
        for residue in (b"*", b"U", b"O", b"B", b"Z", b"J", b"X", b"m", b"-"):
            self.assertIn(residue, body)
        for vector in vectors.values():
            if vector["expected"] == "invalid" and vector["rule"] in {"P1", "P2"}:
                self.assertIn("metadata", vector, vector["id"])
        self.assertEqual(vectors["fhp-fasta-cites-fhr-schema-canonical-parent"]["rule"], "P2")
        # #170: dotted dataset versions state "1.2" and cite the released
        # v0.6.0; malformed dot forms are P1 near misses with v0.4.0 citations.
        self.assertEqual(vectors["fhp-fasta-busco-lineage-dotted-canonical-parent"]["expected"], "valid")
        self.assertNotIn("converterResults", vectors["fhp-fasta-busco-lineage-dotted-canonical-parent"])
        self.assertEqual(vectors["fhp-fasta-busco-lineage-trailing-dot-canonical-parent"]["rule"], "P1")

    def test_dotted_busco_rejection_depends_on_stated_minor(self):
        """#244: reject the field, not a broken checksum or unrelated schema value."""
        from jsonschema import Draft202012Validator, FormatChecker

        vectors = feature_vectors(self.manifest)
        sys.path.insert(0, str(ROOT / "scripts"))
        import check_conformance
        for family, prefix, rule in (("fhp", "fhp-fasta", "P1"),
                                      ("fhgff3", "fhgff3", "G2")):
            # The last 1.x contract (v0.8.0): the working tree holds the 2.0 contract
            # prepared by specs/016, which accepts only schemaVersion "2.0".
            validator = Draft202012Validator(
                check_conformance.load_schema("v0.8.0", f"{family}.json"),
                format_checker=FormatChecker())
            for minor in ("1.0", "1.1"):
                name = f"{prefix}-busco-lineage-dotted-version-{minor.replace('.', '-')}"
                with self.subTest(vector=name):
                    vector = vectors[name]
                    self.assertEqual((vector["expected"], vector["rule"]), ("invalid", rule))
                    metadata = vector["metadata"]
                    self.assertEqual(metadata["schema"],
                                     f"https://w3id.org/fair-bioheaders/{family}/v0.6.0")
                    self.assertEqual(metadata["schemaVersion"], minor)
                    errors = list(validator.iter_errors(metadata))
                    self.assertTrue(errors)
                    self.assertTrue(all(list(e.path) == ["completeness", "lineageDataset"]
                                        and e.validator == "pattern" for e in errors), errors)
                    # An engine ignoring if/then would wrongly accept the original.
                    validator.validate(dict(metadata, schemaVersion="1.2"))
                    undotted = dict(metadata, completeness=dict(
                        metadata["completeness"], lineageDataset="primates_odb10"))
                    validator.validate(undotted)

    def test_pre_release_converter_expectations_are_retired(self):
        # The converterResults tolerance landed with the staged v0.6.0 schemas (#222)
        # and left with the pin to fair-bioheaders 0.11.0, the release that bundles
        # them: no vector may accept an unsupported-version outcome any more.
        marked = {vector["id"] for vector in self.manifest["vectors"]
                  if "converterResults" in vector}
        self.assertEqual(marked, set())

    def test_every_released_vector_id_is_a_vector_or_retired(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import check_conformance
        finally:
            sys.path.pop(0)
        released = check_conformance.released_manifests()
        # The validation workflow checks out every tag; a tagless clone must not pass quietly.
        self.assertIn("v0.4.1", released, "fetch the git tags to check released vector ids")
        self.assertEqual(check_conformance.check_released_ids(self.manifest, released), [])
        retired = {entry["id"]: entry for entry in self.manifest["retired"]}
        self.assertEqual(retired["jsonld-schemaorg-vocab-compaction"]["replacedBy"],
                         "jsonld-context-schemaorg-vocab")
        # Negative control: a released id that silently disappears is reported.
        dropped = dict(self.manifest, retired=[
            entry for entry in self.manifest["retired"]
            if entry["id"] != "jsonld-schemaorg-vocab-compaction"])
        problems = check_conformance.check_released_ids(dropped, released)
        self.assertTrue(problems)
        self.assertTrue(all(problem.startswith("jsonld-schemaorg-vocab-compaction ")
                            for problem in problems), problems)
        self.assertEqual(check_conformance.check_released_ids(self.manifest, {}),
                         ["no release tag has conformance/manifest.json; fetch the git tags "
                          "(git fetch --tags) so released vector ids can be checked"])

    def test_selection_vectors(self):
        """specs/012-schema-versioning: V1-V6 and the registry they rely on."""
        vectors = [v for v in self.manifest["vectors"]
                   if any(rule.startswith("V") for rule in v.get("rules", [v.get("rule", "")]))]
        self.assertEqual(self.manifest["schemaVersionsSpecification"], "docs/SCHEMA-VERSIONS.md")
        unsupported = {v["id"] for v in vectors if v.get("result") == "unsupported-version"}
        self.assertEqual(unsupported, {"fasta-schema-unknown-release", "fasta-schema-branch-ref",
                                       "fasta-schema-raw-refs-heads-main",
                                       "fhp-fasta-schema-release-without-type-canonical-parent",
                                       "fhgff3-schema-unknown-release-canonical-parent"})
        for vector in vectors:
            if vector["id"] in unsupported:
                self.assertEqual((vector["expected"], vector["rule"]), ("invalid", "V4"))
        selected = {v["id"]: v for v in vectors if v["expected"] == "valid"}
        self.assertEqual(selected["fasta-schema-v0.3.1"]["metadata"]["schemaVersion"], 1)
        self.assertEqual(selected["fasta-schema-raw-main"]["metadata"]["schemaVersion"], "2.0")
        sys.path.insert(0, str(ROOT / "scripts"))
        import check_conformance
        cases = {
            "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/main/fhp.json":
                ("FHP", "main"),
            "https://w3id.org/fair-bioheaders/fhgff3/v0.4.0/": ("FHGFF3", "v0.4.0"),
            "https://w3id.org/fair-bioheaders/fhr/v0.3.1": ("FHR", "v0.3.1"),
            "https://w3id.org/fair-bioheaders/fhp/v0.3.1": ("FHP", None),
            "https://w3id.org/fair-bioheaders/fhr/v0.4.0/fhr.json": ("FHR", "main"),
            "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/abc123/fhr.json":
                ("FHR", None),
            None: ("FHR", "main"),
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(check_conformance.select_schema(value)[:2], expected)

    def test_fhr1_raw_main_vectors(self):
        """docs/SCHEMA-VERSIONS.md V6: FHR 1 records citing raw-main are read as v0.3.1."""
        vectors = feature_vectors(self.manifest)
        fhr1 = {name for name, v in vectors.items() if "V6" in v.get("rules", [v.get("rule")])}
        self.assertEqual(fhr1, {
            "fasta-schema-raw-main-version-1-0", "fasta-schema-raw-main-version-1-integer",
            "fasta-schema-canonical-raw-main-version-1", "fasta-schema-raw-main-version-1-invalid",
            "microdata-schema-raw-main-version-1", "jsonld-schema-raw-main-version-1"})
        # The FHR 1 writers' form, 1.0, was invalid before V6. Its old id is retired, never
        # reused, and the same record is the new valid vector.
        self.assertEqual(vectors["fasta-schema-raw-main-version-1-0"]["expected"], "valid")
        self.assertIn(b";~schemaVersion: 1.0\n",
                      (CONFORMANCE / vectors["fasta-schema-raw-main-version-1-0"]["file"]).read_bytes())
        retired = {entry["id"]: entry for entry in self.manifest["retired"]}
        self.assertNotIn("fasta-schema-raw-main-version-1", vectors)
        self.assertEqual(retired["fasta-schema-raw-main-version-1"]["expected"], "invalid")
        self.assertEqual(retired["fasta-schema-raw-main-version-1"]["replacedBy"],
                         "fasta-schema-raw-main-version-1-0")
        self.assertFalse(retired.keys() & vectors.keys())
        for name in fhr1 - {"fasta-schema-raw-main-version-1-invalid"}:
            self.assertEqual(vectors[name]["expected"], "valid", name)
            self.assertEqual(vectors[name]["metadata"]["schemaVersion"], 1, name)
        self.assertEqual(vectors["fasta-schema-raw-main-version-1-invalid"]["expected"], "invalid")
        # V6 needs the number 1: the string and a boolean stay with V1, and raw-main "2.0"
        # is unchanged.
        for name in ("fasta-schema-raw-main-version-string-1", "fasta-schema-raw-main-version-true"):
            self.assertEqual((vectors[name]["expected"], vectors[name]["rule"]), ("invalid", "V1"))
        self.assertEqual(vectors["fasta-schema-raw-main"]["metadata"]["schemaVersion"], "2.0")
        sys.path.insert(0, str(ROOT / "scripts"))
        import check_conformance
        raw = "https://raw.githubusercontent.com/FAIR-bioHeaders/{}/main/{}"
        cases = [
            (raw.format("FHR-Specification", "fhr.json"), 1, ("FHR", "v0.3.1")),
            (raw.format("FHR-Specification", "fhr.json"), 1.0, ("FHR", "v0.3.1")),
            (raw.format("FAIR-bioHeaders-Specification", "fhr.json"), 1, ("FHR", "v0.3.1")),
            (raw.format("FHR-Specification", "fhr.json"), "1", ("FHR", "main")),
            (raw.format("FHR-Specification", "fhr.json"), True, ("FHR", "main")),
            (raw.format("FHR-Specification", "fhr.json"), 2, ("FHR", "main")),
            # V8 (specs/016): raw-main with a version of an earlier major reads the last
            # release of that major; the current major reads main.
            (raw.format("FHR-Specification", "fhr.json"), "2.0", ("FHR", "v0.8.0")),
            (raw.format("FHR-Specification", "fhr.json"), "3.0", ("FHR", "main")),
            (raw.format("FHR-Specification", "fhp.json"), 1, ("FHP", "main")),
            ("https://w3id.org/fair-bioheaders/fhr/v0.4.0", 1, ("FHR", "v0.4.0")),
            ("https://example.org/fhr.json", 1, ("FHR", "main")),
        ]
        for schema, version, expected in cases:
            with self.subTest(schema=schema, version=version):
                record = {"schema": schema, "schemaVersion": version}
                self.assertEqual(check_conformance.select_record(record)[:2], expected)

    def test_fhgff3_vectors(self):
        """specs/007-gff3-header contracts/conformance.md."""
        vectors = feature_vectors(self.manifest, "fhgff3")
        self.assertEqual(self.manifest["fhgff3Specification"], "docs/FHGFF3.md")
        self.assertEqual(len([v for v in vectors.values() if v["expected"] == "valid"]), 29)
        self.assertEqual(len([v for v in vectors.values() if v["expected"] == "invalid"]), 47)  # 2 FHGFF3 2.0 trailing line feed vectors (#331)
        for vector in vectors.values():
            self.assertTrue(vector["file"].endswith((".fhgff3.gff3", ".fhgff3.gff3.gz")),
                            vector["file"])
            data = (CONFORMANCE / vector["file"]).read_bytes()
            if not vector["compressed"] and vector["id"] != "fhgff3-header-before-version-canonical-parent":
                self.assertTrue(data.startswith(b"##gff-version 3"), vector["id"])
            if vector["expected"] == "invalid" and vector["rule"] in {"G2", "G3"}:
                self.assertIn("metadata", vector, vector["id"])
        self.assertIn(b"##FASTA", (CONFORMANCE / vectors["fhgff3-embedded-fasta-canonical-parent"]["file"]).read_bytes())
        self.assertEqual(vectors["fhgff3-header-before-version-canonical-parent"]["rule"], "G1")
        self.assertEqual(vectors["fhgff3-header-after-fasta-canonical-parent"]["rule"], "G1")
        self.assertEqual(vectors["fhgff3-cites-fhr-schema-canonical-parent"]["rule"], "G3")
        self.assertEqual(vectors["fhgff3-busco-lineage-dotted-canonical-parent"]["expected"], "valid")
        # Invalid near misses for the G1 grammar, enforced from fair-bioheaders
        # 0.8.2 (FAIR-bioHeaders-Tools#91).
        for name in ("fhgff3-version-30-canonical-parent", "fhgff3-version-3x-canonical-parent", "fhgff3-version-3-1-canonical-parent"):
            self.assertEqual(vectors[name]["expected"], "invalid", name)
            self.assertEqual(vectors[name]["rule"], "G1", name)
        self.assertEqual(vectors["fhgff3-version-3-1-26-canonical-parent"]["expected"], "valid")
        self.assertEqual(vectors["fhgff3-version-3-trailing-whitespace-canonical-parent"]["expected"], "valid")

    def test_g1_version_grammar_rejects_near_misses(self):
        """docs/FHGFF3.md G1: only 3 or 3.x.y is a valid ##gff-version line."""
        text = (ROOT / "docs" / "FHGFF3.md").read_text(encoding="utf-8")
        documented = re.search(r"`\^##gff-version[^`]+`", text)
        self.assertIsNotNone(documented, "G1 does not state the version grammar")
        grammar = re.compile(documented.group(0).strip("`"))
        for line in ("##gff-version 3", "##gff-version 3.1.26", "##gff-version 3 \t"):
            with self.subTest(valid=line):
                self.assertRegex(line, grammar)
        for line in ("##gff-version 30", "##gff-version 3x", "##gff-version 3.1"):
            with self.subTest(invalid=line):
                self.assertNotRegex(line, grammar)

    def test_compressed_vectors_share_the_plain_checksum(self):
        vectors = feature_vectors(self.manifest)
        compressed = [vector for vector in vectors.values()
                      if vector["compressed"] and vector["expected"] == "valid"]
        self.assertGreaterEqual(len(compressed), 4)
        for vector in compressed:
            kind = vector["format"]
            plain = vectors[{"fhgff3": "fhgff3-minimal-checksum-link-canonical-parent"}.get(kind, f"{kind}-lf")]
            data = (CONFORMANCE / vector["file"]).read_bytes()
            self.assertEqual(data[3] & 0x08, 0, "no stored file name")
            self.assertEqual(data[4:8], b"\0\0\0\0", "mtime 0")
            self.assertEqual(gzip.decompress(data), (CONFORMANCE / plain["file"]).read_bytes())
            self.assertEqual(vector["checksum"], plain["checksum"])

    def test_missing_warnings_needs_a_complete_rule_token(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import check_conformance
        finally:
            sys.path.pop(0)
        for line in ("FHR: warning: R14 link scheme", "FHR: warning: (FORMAT.md R14)",
                     "warning: R14: link", "warning: rule R14."):
            self.assertEqual(check_conformance.missing_warnings(["R14"], line), [], line)
        for line in ("FHR: warning: R140 is not a rule", "FHR: warning: R14A unrelated warning",
                     "FHR: warning: R14a", "FHR: warning: R14_b", "FHR: warning: XR14",
                     "FHR: warning: 1R14", "FHR: error: R14 link scheme"):
            self.assertEqual(check_conformance.missing_warnings(["R14"], line), ["R14"], line)

    def test_converter_that_accepts_everything_fails(self):
        bin_directory = self.root / "bin"
        bin_directory.mkdir()
        for name in ("fhr-fasta-validate", "fhr-gfa-validate"):
            script = bin_directory / name
            script.write_text(f"#!{sys.executable}\nraise SystemExit(0)\n")
            script.chmod(0o755)
        # A converter that extracts only the genome from every HTML file.
        script = bin_directory / "fhr-convert"
        script.write_text(f"#!{sys.executable}\nimport sys\n"
                          "open(sys.argv[2], 'w').write('{\"genome\": \"Synthetic FHR "
                          "conformance genome\"}')\n")
        script.chmod(0o755)
        result = self.check("--skip-regeneration", "--converter", bin_directory)
        self.assertEqual(result.returncode, 1)
        self.assertIn("fasta-u2028-in-header: converter accepted; expected invalid, R6",
                      result.stderr)
        self.assertIn("microdata-type-mismatch: converter accepted; expected invalid, M3",
                      result.stderr)
        self.assertIn("microdata-canonical: converter extracted different metadata for "
                      "assemblyAuthor,", result.stderr)
        self.assertIn("jsonld-type-object: converter accepted; expected invalid, J1",
                      result.stderr)
        self.assertIn("jsonld-canonical-embedded: converter extracted different metadata",
                      result.stderr)
        self.assertNotIn("fasta-lf:", result.stderr)
        # R14 vectors are valid, but a validator must also warn about them.
        self.assertIn("fasta-link-scheme-warning: converter printed no warning; expected one "
                      "under R14", result.stderr)
        skipped = self.check("--skip-regeneration", "--skip-format", "jsonld",
                             "--converter", bin_directory)
        self.assertEqual(skipped.returncode, 1)
        self.assertNotIn("jsonld-", skipped.stderr)
        self.assertIn("microdata-type-mismatch", skipped.stderr)
        # These fake converters have no fhr-gff3-validate, so FHGFF3 is also left out.
        self.assertIn("(116 vectors left out: fhgff3 not supported by this converter; "
                      "jsonld skipped)", skipped.stdout)

    def test_converter_without_a_format_is_skipped_unless_required(self):
        # An older converter: correct on every format except JSON-LD, which it
        # rejects as an unsupported file extension (as fhr 0.3.3 does).
        bin_directory = self.root / "bin"
        bin_directory.mkdir()
        manifest = json.dumps({v["file"]: v for v in self.manifest["vectors"]})
        body = (
            f"#!{sys.executable}\nimport json, sys\n"
            f"vectors = {{v.rsplit('/', 1)[-1]: m for v, m in json.loads({manifest!r}).items()}}\n"
            "vector = vectors[sys.argv[1].rsplit('/', 1)[-1]]\n"
            "if vector['format'] == 'jsonld':\n"
            "    print('FHR: Unsupported file extension: ' + sys.argv[1], file=sys.stderr)\n"
            "    raise SystemExit(1)\n"
            "if vector.get('result') == 'unsupported-version':\n"
            "    print('FHR: unsupported schema version: ' + sys.argv[1], file=sys.stderr)\n"
            "if vector['expected'] != 'valid':\n"
            "    print('FHR: invalid metadata: ' + sys.argv[1], file=sys.stderr)\n"
            "    raise SystemExit(1)\n"
            "if vector.get('warnings'):\n"
            "    print('FHR: warning: link scheme (docs/FORMAT.md R14)', file=sys.stderr)\n"
            "if len(sys.argv) > 2:\n"
            "    json.dump(vector['metadata'], open(sys.argv[2], 'w'))\n"
        )
        for name in ("fhr-fasta-validate", "fhr-gfa-validate", "fhr-convert"):
            script = bin_directory / name
            script.write_text(body)
            script.chmod(0o755)
        lenient = self.check("--skip-regeneration", "--converter", bin_directory)
        self.assertEqual(lenient.returncode, 0, lenient.stderr)
        self.assertIn("(116 vectors left out: fhgff3 not supported by this converter; "
                      "jsonld not supported by this converter)",
                      lenient.stdout)

        # Known converter gaps: a listed vector must get the wrong outcome, and a
        # converter that now gets it right, or a listed id that is no vector, fails.
        gaps = self.root / "gaps.json"
        gaps.write_text(json.dumps({"knownGaps": {"microdata-itemref": "test",
                                                  "no-such-vector": "test"}}))
        fixed = self.check("--skip-regeneration", "--converter", bin_directory,
                           "--known-gaps", gaps)
        self.assertEqual(fixed.returncode, 1)
        self.assertIn("microdata-itemref: converter now gets this known gap right",
                      fixed.stderr)
        self.assertIn("no-such-vector: listed as a known gap but is not a vector", fixed.stderr)
        gap_bin = self.root / "gap-bin"
        gap_bin.mkdir()
        gap_body = body.replace("if vector['expected'] != 'valid':",
                                "if vector['expected'] != 'valid' and "
                                "vector['id'] != 'microdata-itemref':").replace(
            "vector['metadata']", "vector.get('metadata', {})")
        for name in ("fhr-fasta-validate", "fhr-gfa-validate", "fhr-convert"):
            script = gap_bin / name
            script.write_text(gap_body)
            script.chmod(0o755)
        unlisted = self.check("--skip-regeneration", "--converter", gap_bin)
        self.assertEqual(unlisted.returncode, 1)
        self.assertIn("microdata-itemref: converter accepted; expected invalid, M1",
                      unlisted.stderr)
        gaps.write_text(json.dumps({"knownGaps": {"microdata-itemref": "test"}}))
        listed = self.check("--skip-regeneration", "--converter", gap_bin, "--known-gaps", gaps)
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("(1 known converter gaps: microdata-itemref)", listed.stdout)

        wrong_version_bin = self.root / "wrong-version-bin"
        wrong_version_bin.mkdir()
        wrong_body = body.replace("FHR: unsupported schema version:",
                                  "FHR: invalid metadata:")
        for name in ("fhr-fasta-validate", "fhr-gfa-validate", "fhr-convert"):
            script = wrong_version_bin / name
            script.write_text(wrong_body)
            script.chmod(0o755)
        wrong_version = self.check("--skip-regeneration", "--converter", wrong_version_bin)
        self.assertEqual(wrong_version.returncode, 1)
        # The V4 vectors must be rejected with an unsupported-schema-version
        # message; this converter rejects them with a generic one.
        self.assertIn("fasta-schema-unknown-release: converter rejected it without "
                      "an unsupported schema version message (FHR: invalid metadata:",
                      wrong_version.stderr)
        self.assertIn("fhp-fasta-schema-release-without-type-canonical-parent: converter rejected it "
                      "without an unsupported schema version message",
                      wrong_version.stderr)

        # R14 vectors need a warning that names R14, not just any warning line,
        # and not a longer token that starts or ends with it (R140, R14A, XR14).
        for token in ("R140", "R14A", "R14_x", "XR14"):
            with self.subTest(token=token):
                unrelated_warning_bin = self.root / f"unrelated-warning-bin-{token}"
                unrelated_warning_bin.mkdir()
                unrelated_body = body.replace(
                    "FHR: warning: link scheme (docs/FORMAT.md R14)",
                    f"FHR: warning: {token} unrelated warning")
                self.assertNotEqual(unrelated_body, body)
                for name in ("fhr-fasta-validate", "fhr-gfa-validate", "fhr-convert"):
                    script = unrelated_warning_bin / name
                    script.write_text(unrelated_body)
                    script.chmod(0o755)
                unrelated = self.check("--skip-regeneration", "--converter",
                                       unrelated_warning_bin)
                self.assertEqual(unrelated.returncode, 1, unrelated.stderr)
                self.assertIn("fasta-link-scheme-warning: converter printed no warning; "
                              "expected one under R14", unrelated.stderr)
                self.assertNotIn("jsonld-link-scheme-warning", unrelated.stderr)  # skipped

        strict = self.check("--skip-regeneration", "--require-format", "jsonld",
                            "--converter", bin_directory)
        self.assertEqual(strict.returncode, 1)
        self.assertIn("jsonld-canonical-embedded: converter rejected (FHR: Unsupported file "
                      "extension", strict.stderr)
        # A converter without fhr-gff3-validate predates FHGFF3: skipped, unless required.
        gff3 = self.check("--skip-regeneration", "--require-format", "fhgff3",
                          "--converter", bin_directory)
        self.assertEqual(gff3.returncode, 1)
        self.assertIn("fhgff3-minimal-checksum-link-canonical-parent: converter rejected (Unsupported file "
                      "extension (no fhr-gff3-validate))", gff3.stderr)

    def test_warning_rule_ids_require_complete_tokens(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "warning_checker", ROOT / "scripts/check_conformance.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        for token in ("R140", "R14A", "R14x", "R14_", "AR14", "_R14"):
            with self.subTest(token=token):
                self.assertEqual(checker.missing_warnings(
                    ["R14"], f"FHR: warning: {token} unrelated warning"), ["R14"])
        for message in ("FHR: warning: R14 link scheme",
                        "FHR: warning: link scheme (docs/FORMAT.md R14)"):
            with self.subTest(message=message):
                self.assertEqual(checker.missing_warnings(["R14"], message), [])

    def test_jsonld_vectors(self):
        vectors = feature_vectors(self.manifest, "jsonld")
        self.assertEqual(self.manifest["jsonldSpecification"], "docs/JSONLD.md")
        self.assertEqual(len(vectors), 40)
        self.assertIn("notApplicable", self.manifest["rules"]["J7"])
        self.assertIn("notApplicable", self.manifest["rules"]["J8"])
        self.assertNotIn("notApplicable", self.manifest["rules"]["R14"])  # invalid from FHR 3.0
        # J3: only the FHR context alone, at the top level.
        self.assertEqual(
            sorted(v["id"] for v in vectors.values()
                   if v["expected"] == "invalid" and v["rule"] == "J3"),
            ["jsonld-context-extended", "jsonld-context-import", "jsonld-context-nested",
             "jsonld-context-remapped", "jsonld-context-schemaorg-vocab", "jsonld-nest",
             "jsonld-remote-context"])
        self.assertEqual(vectors["jsonld-context-url-array"]["expected"], "valid")
        # J8: the escaped text holds no '<', '>' or '&' but reads back to them.
        script = vectors["jsonld-script-escaped"]
        text = (CONFORMANCE / script["file"]).read_text(encoding="utf-8")
        self.assertFalse(set("<>&\u2028\u2029") & set(text))
        self.assertIn("</script>", script["metadata"]["genomeSynonym"])
        self.assertIn("<!--<script>", script["metadata"]["genomeSynonym"])
        self.assertEqual(json.loads(text)["genomeSynonym"], script["metadata"]["genomeSynonym"])
        # R14: valid, with a warning; a non-web documentation value stays text.
        self.assertEqual(vectors["jsonld-link-scheme-warning"]["warnings"], ["R14"])
        other = json.loads((CONFORMANCE / vectors["jsonld-documentation-other-scheme"]["file"])
                           .read_text())
        self.assertNotIn("subjectOf", other)
        self.assertTrue(other["documentation"].startswith("file:"))
        for vector in vectors.values():
            document = json.loads((CONFORMANCE / vector["file"]).read_text(encoding="utf-8")) \
                if vector["id"] != "jsonld-duplicate-key" else None
            if vector["expected"] == "valid":
                if vector["id"] != "jsonld-expanded":
                    self.assertIn("@context", document)
                self.assertTrue(set(vector["metadata"]) >= {"genome", "checksum"})
        exported = json.loads((CONFORMANCE / vectors["jsonld-export-terms"]["file"]).read_text())
        self.assertEqual(exported["conformsTo"],
                         "https://bioschemas.org/profiles/Dataset/1.0-RELEASE")
        self.assertNotIn("conformsTo", vectors["jsonld-export-terms"]["metadata"])
        self.assertEqual(vectors["jsonld-export-terms"]["expected"], "valid")
        self.assertEqual(vectors["jsonld-root-id"]["rule"], "J4")
        linked = json.loads((CONFORMANCE / vectors["jsonld-documentation-url"]["file"]).read_text())
        self.assertNotIn("documentation", linked)
        self.assertEqual(linked["subjectOf"],
                         vectors["jsonld-documentation-url"]["metadata"]["documentation"])

    @unittest.skipUnless(os.environ.get("FHR_CONVERTER"), "set FHR_CONVERTER to test a converter")
    def test_converter_agrees_with_manifest(self):
        result = self.check("--skip-regeneration", "--converter", os.environ["FHR_CONVERTER"])
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
