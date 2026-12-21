# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Community profiles layered on a header type (issue #51, spec 008 FR-004).

The profile is a proposal: it adds requirements on top of the unchanged
published FHR contract without editing it. These tests check the mechanism, the
worked AgBioData example, the conformance cases under
``profiles/examples/agbiodata-fhr/``, and the loader's base-type/import checks.
"""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "profiles"))
sys.path.insert(0, str(ROOT / "scripts"))
import profile_schema as profiles  # noqa: E402
from check_linkml import constraints  # noqa: E402

PROFILE = "agbiodata-fhr"
EXAMPLES = ROOT / "profiles" / "examples" / PROFILE
# Test-only paths, relative to profiles/ as the loader requires.
FHGFF3_PROFILE = Path("tests") / "fhgff3-profile.yaml"
FHP_PROFILE = Path("tests") / "fhp-profile.yaml"
FHGFF3_EXAMPLE = ROOT / "examples" / "fhgff3" / "minimal-reference.fhgff3.json"
# The paths the worked profile intentionally changes; every other published
# constraint must survive unchanged.
CHANGED_PATHS = (
    ("properties", "accessionID"),
    ("properties", "identifier"),
    ("properties", "sampleIdentifier"),
    ("required",),
)


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def without_paths(document, paths):
    """Return a deep copy with the given key paths removed (missing is fine)."""
    result = copy.deepcopy(document)
    for path in paths:
        node = result
        for part in path[:-1]:
            if not isinstance(node, dict) or part not in node:
                node = None
                break
            node = node[part]
        if isinstance(node, dict):
            node.pop(path[-1], None)
    return result


def entry(**changes):
    value = copy.deepcopy(profiles.load_registry()[PROFILE])
    value.update(changes)
    return {PROFILE: value}


class ProfileMechanismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = profiles.load_registry()
        cls.published = json.loads((ROOT / "fhr.json").read_text(encoding="utf-8"))
        cls.generated = profiles.generate_profile(PROFILE)
        cls.validator = Draft202012Validator(cls.generated, format_checker=FormatChecker())
        cls.base = Draft202012Validator(cls.published, format_checker=FormatChecker())

    def test_registry_entry_is_a_draft_that_names_the_issue(self):
        item = self.registry[PROFILE]
        self.assertEqual(item["header_type"], "FHR")
        self.assertEqual(item["status"], "draft")
        self.assertIn("issues/51", item["issue"])
        self.assertIn("not consulted", item["community"])
        self.assertNotIn(item["status"], {"reviewed", "adopted"})

    def test_registry_records_version_and_applicability(self):
        item = self.registry[PROFILE]
        self.assertRegex(item["profileVersion"], r"^\d+\.\d+\.\d+$")
        self.assertIn("FHR", item["applicability"])
        self.assertIn("Does not apply", item["applicability"])

    def test_registry_entries_match_the_published_models(self):
        """The registry is checked as data, not only as prose."""
        for profile_id, item in self.registry.items():
            with self.subTest(profile=profile_id):
                spec = profiles.PUBLISHED_BASES[item["header_type"]]
                self.assertEqual(item["base_model"], spec["model"])
                model_path = profiles.PROFILES_DIR / item["model"]
                model = profiles.load_yaml(model_path)
                imports = {Path(name).stem for name in model.get("imports") or []}
                self.assertIn(Path(spec["model"]).stem, imports)
                root = profiles.root_class(model_path, model)
                self.assertEqual(model["classes"][root].get("is_a"), spec["root"])

    def test_profile_model_imports_the_published_type_model(self):
        model = profiles.load_yaml(ROOT / "profiles" / "agbiodata-fhr.yaml")
        self.assertIn("fhr_linkml", model["imports"])
        self.assertEqual(model["classes"]["AgBioDataFHR"]["is_a"], "FHR")

    def test_unknown_profile_is_reported_not_silently_passed(self):
        with self.assertRaises(profiles.UnsupportedProfileError) as caught:
            profiles.generate_profile("other-community-fhr")
        self.assertIn(PROFILE, str(caught.exception))
        self.assertIn("registry.yaml", str(caught.exception))

    def test_profile_schema_is_a_valid_draft_2020_12_schema(self):
        self.assertEqual(self.generated["$schema"], profiles.DIALECT)
        self.validator.check_schema(self.generated)
        self.assertIs(self.generated["additionalProperties"], False)

    def test_profile_layers_on_fhr_without_changing_base_constraints(self):
        """Compare the full constraint tree, not only root properties.

        Only the documented changed paths are removed: the two tightened slots,
        the profile-only slot and the root ``required`` list, which is checked
        separately below.
        """
        profile = constraints(self.generated, self.generated)
        published = constraints(self.published, self.published)
        self.assertEqual(
            without_paths(profile, CHANGED_PATHS),
            without_paths(published, CHANGED_PATHS),
        )
        self.assertTrue(set(published["required"]) <= set(profile["required"]))
        self.assertEqual(
            set(profile["required"]) - set(published["required"]),
            {"accessionID"},
        )
        self.assertEqual(
            set(profile["properties"]) - set(published["properties"]),
            {"sampleIdentifier"},
        )

    def test_profile_adds_required_accession_and_naming_rules(self):
        self.assertIn("accessionID", self.generated["required"])
        self.assertNotIn("accessionID", self.published["required"])
        # The profile does not relax any inherited required slot.
        self.assertTrue(set(self.published["required"]) <= set(self.generated["required"]))

        accession = self.generated["$defs"]["AgBioDataAssemblyAccession"]
        self.assertEqual(accession["required"], ["name"])
        patterns = [branch["pattern"] for branch in accession["properties"]["name"]["anyOf"]]
        self.assertEqual(
            patterns, [r"^GC[AF]_[0-9]{9}\.[0-9]+$", r"^[a-z][a-z0-9]*:[A-Za-z0-9._-]+$"]
        )
        self.assertEqual(
            self.generated["properties"]["identifier"]["items"]["pattern"],
            r"^[a-z][a-z0-9]*:[A-Za-z0-9._-]+$",
        )
        self.assertEqual(
            self.generated["properties"]["sampleIdentifier"]["items"]["pattern"],
            r"^[a-z][a-z0-9]*:[A-Za-z0-9._-]+$",
        )

    def test_profile_generation_is_deterministic(self):
        self.assertEqual(profiles.generate_profile(PROFILE), self.generated)


class ProfileConformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated = profiles.generate_profile(PROFILE)
        cls.validator = Draft202012Validator(cls.generated, format_checker=FormatChecker())
        cls.published = json.loads((ROOT / "fhr.json").read_text(encoding="utf-8"))
        cls.base = Draft202012Validator(cls.published, format_checker=FormatChecker())

    def test_profile_accepts_valid_instances(self):
        for name in ("valid.json", "valid-with-sample-identifiers.json"):
            with self.subTest(example=name):
                self.assertEqual(list(self.validator.iter_errors(load(name))), [])

    def test_profile_rejects_invalid_instances_naming_the_field(self):
        cases = {
            "invalid-missing-accession.json": "$",
            "invalid-accession-name.json": "$.accessionID.name",
            "invalid-identifier-name.json": "$.identifier[0]",
            "invalid-sample-identifier.json": "$.sampleIdentifier[0]",
        }
        for name, path in cases.items():
            with self.subTest(example=name):
                errors = list(self.validator.iter_errors(load(name)))
                self.assertTrue(errors, "profile accepted an invalid instance")
                self.assertIn(path, [error.json_path for error in errors])

    def test_base_valid_records_can_be_profile_invalid(self):
        """A record can satisfy the published contract but not the community one."""
        for name in (
            "invalid-missing-accession.json",
            "invalid-accession-name.json",
            "invalid-identifier-name.json",
        ):
            with self.subTest(example=name):
                self.assertEqual(list(self.base.iter_errors(load(name))), [])
                self.assertNotEqual(list(self.validator.iter_errors(load(name))), [])

    def test_profile_only_field_is_outside_the_published_contract(self):
        """The extension boundary: a community field is not in the base contract."""
        instance = load("valid-with-sample-identifiers.json")
        self.assertEqual(list(self.validator.iter_errors(instance)), [])
        errors = list(self.base.iter_errors(instance))
        self.assertTrue(errors)
        self.assertTrue(any("'sampleIdentifier' does not match any of the regexes"
                            in error.message for error in errors))
        self.assertNotIn("sampleIdentifier", self.published["properties"])
        self.assertNotIn("AgBioDataFHR", self.published.get("$defs", {}))

    def test_relaxed_case_needs_a_derived_schema_not_this_profile(self):
        """A relaxed profile cannot remove a base requirement (see docs/PROFILES.md)."""
        instance = load("relaxed-nucleotide-set.json")
        self.assertNotEqual(list(self.base.iter_errors(instance)), [])
        self.assertNotEqual(list(self.validator.iter_errors(instance)), [])
        for slot in ("genome", "assemblyAuthor", "masking"):
            with self.subTest(slot=slot):
                self.assertIn(slot, self.generated["required"])


class INSDCFHRProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = profiles.generate_profile("insdc-fhr")
        Draft202012Validator.check_schema(schema)
        cls.schema = schema
        cls.profile = Draft202012Validator(schema, format_checker=FormatChecker())
        cls.base = Draft202012Validator(
            json.loads((ROOT / "fhr.json").read_text()), format_checker=FormatChecker()
        )
        fixtures = EXAMPLES.parent / "insdc-fhr"
        cls.valid = json.loads((fixtures / "valid.json").read_text())
        cls.missing_sample = json.loads(
            (fixtures / "invalid-missing-sample.json").read_text()
        )

    def test_fixtures(self):
        self.base.validate(self.valid)
        self.profile.validate(self.valid)
        self.base.validate(self.missing_sample)
        self.assertFalse(self.profile.is_valid(self.missing_sample))

    def test_supported_archive_links_and_instrument_fallback(self):
        for project, sample in (
            ("www.ebi.ac.uk/ena/browser/view/PRJEB1",
             "www.ncbi.nlm.nih.gov/biosample/SAMN1"),
            ("ddbj.nig.ac.jp/search/entry/bioproject/PRJDB1",
             "ddbj.nig.ac.jp/resource/biosample/SAMD1"),
            ("identifiers.org/bioproject:PRJNA1",
             "ddbj.nig.ac.jp/search/entry/biosample/SAMD1"),
        ):
            with self.subTest(project=project, sample=sample):
                record = copy.deepcopy(self.valid)
                del record["vitalStats"]
                record["instrument"] = ["Example sequencing platform"]
                record["relatedLink"] = ["https://" + project, "https://" + sample]
                self.base.validate(record)
                self.profile.validate(record)

    def test_sample_resolver_and_biosamples_links(self):
        """identifiers.org and EBI BioSamples URLs satisfy the BioSample check."""
        project = self.valid["relatedLink"][0]
        for sample in (
            "https://identifiers.org/biosample:SAMN1",
            "https://identifiers.org/biosample:SAMEA10",
            "https://identifiers.org/biosample:SAMD100",
            "https://www.ebi.ac.uk/biosamples/samples/SAMN1",
            "https://www.ebi.ac.uk/biosamples/samples/SAMEA10/",
            "https://www.ebi.ac.uk/biosamples/samples/SAMD100",
        ):
            with self.subTest(sample=sample):
                record = dict(self.valid, relatedLink=[project, sample])
                self.base.validate(record)
                self.profile.validate(record)

    def test_unusable_sample_links_fail_the_profile(self):
        project = self.valid["relatedLink"][0]
        for sample in (
            "https://identifiers.org/biosample:PRJNA1",
            "https://identifiers.org/biosample:",
            "https://identifiers.org/bioproject:SAMN1",
            "http://identifiers.org/biosample:SAMN1",
            "https://identifiers.org/biosample:SAMN1/",
            "https://www.ebi.ac.uk/biosamples/samples/PRJEB1",
            "https://www.ebi.ac.uk/biosamples/samples?text=SAMN1",
            "https://www.ebi.ac.uk/biosamples/SAMN1",
        ):
            with self.subTest(sample=sample):
                record = dict(self.valid, relatedLink=[project, sample])
                self.base.validate(record)
                self.assertFalse(self.profile.is_valid(record))

    def test_zero_and_leading_zero_accessions_fail_the_profile(self):
        project, sample = self.valid["relatedLink"][:2]
        for links in (
            [f"https://www.ncbi.nlm.nih.gov/bioproject/{accession}", sample]
            for accession in ("PRJNA0", "PRJNA01", "PRJEB0", "PRJDB00")
        ):
            with self.subTest(links=links):
                record = dict(self.valid, relatedLink=links)
                self.base.validate(record)
                self.assertFalse(self.profile.is_valid(record))
        for url in (
            "https://identifiers.org/bioproject:PRJNA0",
            "https://www.ebi.ac.uk/ena/browser/view/PRJEB012",
        ):
            with self.subTest(project=url):
                record = dict(self.valid, relatedLink=[url, sample])
                self.assertFalse(self.profile.is_valid(record))
        for url in (
            "https://www.ncbi.nlm.nih.gov/biosample/SAMN0",
            "https://www.ncbi.nlm.nih.gov/biosample/SAMN01",
            "https://www.ebi.ac.uk/ena/browser/view/SAMEA0",
            "https://ddbj.nig.ac.jp/search/entry/biosample/SAMD0",
            "https://identifiers.org/biosample:SAMN0",
            "https://www.ebi.ac.uk/biosamples/samples/SAMEA007",
        ):
            with self.subTest(sample=url):
                record = dict(self.valid, relatedLink=[project, url])
                self.base.validate(record)
                self.assertFalse(self.profile.is_valid(record))
        # The smallest non-zero numbers are still accepted.
        record = dict(self.valid, relatedLink=[
            "https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1",
            "https://www.ncbi.nlm.nih.gov/biosample/SAMN10",
        ])
        self.profile.validate(record)

    def test_profile_accepts_the_schema_versions_of_fhr_json(self):
        """The profile covers the schemaVersions fhr.json accepts: from v1.0.0, FHR 3.0
        only, with extension fields from its first minor (specs/016)."""
        self.assertEqual(self.schema["properties"]["schemaVersion"]["enum"], ["3.0"])
        record = dict(self.valid)
        record["x-note"] = "extension"
        self.base.validate(record)
        self.profile.validate(record)
        for version in ("2.0", "2.1", "3.1"):
            record["schemaVersion"] = version
            self.assertFalse(self.base.is_valid(record))
            self.assertFalse(self.profile.is_valid(record))

    def test_base_valid_records_can_fail_the_profile(self):
        for field, value in (
            # FHR 3.0 requires taxon.uri and accepts ITIS and the OBO PURL form; the
            # profile accepts only the identifiers.org NCBI form (specs/016).
            ("taxon", {"uri": "https://www.itis.gov/servlet/SingleRpt/SingleRpt"
                              "?search_topic=TSN&search_value=23041"}),
            ("taxon", {"uri": "http://purl.obolibrary.org/obo/NCBITaxon_3702"}),
            ("relatedLink", []),
            ("relatedLink", [self.valid["relatedLink"][1]]),
            ("relatedLink", [self.valid["relatedLink"][0],
                             "https://example.org/biosample/SAMN1"]),
            ("relatedLink", [self.valid["relatedLink"][0],
                             "https://www.ncbi.nlm.nih.gov/biosample/PRJNA1"]),
            ("assemblySoftware", "Legacy assembler"),
            ("assemblySoftware", []),
            ("assemblySoftware", [{"name": "Assembler"}]),
            ("assemblySoftware", [{"name": "Assembler", "version": " "}]),
            ("vitalStats", {"readTechnology": " "}),
        ):
            with self.subTest(field=field, value=value):
                record = dict(self.valid, **{field: value})
                self.base.validate(record)
                self.assertFalse(self.profile.is_valid(record))

    def test_itis_identifier_fails_the_profile(self):
        record = dict(self.valid, taxon={"uri": "https://identifiers.org/itis:1"})
        self.assertFalse(self.profile.is_valid(record))


class OtherTypeProfileTests(unittest.TestCase):
    """A profile on FHP or FHGFF3 keeps that type's post-generated constraints.

    FHGFF3 adds its genome-link rule after LinkML generation. A profile root that
    subclasses FHGFF3 must receive the same rule, or the profile silently accepts
    records the base contract rejects (issue #51 review).
    """

    @classmethod
    def setUpClass(cls):
        cls.fhgff3 = profiles.generate_profile(FHGFF3_PROFILE, allow_path=True)
        cls.fhp = profiles.generate_profile(FHP_PROFILE, allow_path=True)
        cls.published_fhgff3 = json.loads(
            (ROOT / "fhgff3.json").read_text(encoding="utf-8")
        )
        cls.published_fhp = json.loads((ROOT / "fhp.json").read_text(encoding="utf-8"))
        cls.fhgff3_validator = Draft202012Validator(
            cls.fhgff3, format_checker=FormatChecker()
        )
        cls.fhgff3_base = Draft202012Validator(
            cls.published_fhgff3, format_checker=FormatChecker()
        )
        cls.instance = json.loads(FHGFF3_EXAMPLE.read_text(encoding="utf-8"))

    def record(self, relationship="annotates", header_type="FHR"):
        instance = copy.deepcopy(self.instance)
        # The example cites the authoring release; the profile layers on the
        # FHGFF3 model in this tree, 2.0 from v1.0.0 (specs/016).
        instance["schema"] = "https://w3id.org/fair-bioheaders/fhgff3/v1.0.0"
        instance["schemaVersion"] = "2.0"
        instance.pop("genomeReference", None)
        instance["derivedFrom"] = [
            {
                "headerType": header_type,
                "checksum": "A" * 43 + "=",
                "relationship": relationship,
            }
        ]
        return instance

    def test_fhgff3_profile_keeps_the_post_generated_genome_link_rule(self):
        self.assertEqual(self.fhgff3["anyOf"], self.published_fhgff3["anyOf"])
        self.assertEqual(self.fhgff3["allOf"], self.published_fhgff3["allOf"])
        self.assertIn("AnnotatesGenome", self.fhgff3["$defs"])
        self.assertIn("AnnotatesAny", self.fhgff3["$defs"])
        # The whole published constraint set survives, not only the added rule.
        self.assertEqual(
            constraints(self.fhgff3, self.fhgff3),
            constraints(self.published_fhgff3, self.published_fhgff3),
        )

    def test_fhp_profile_keeps_published_constraints(self):
        # FHP has no type-specific post-generation rules; this audit pins that
        # a profile inherits the entire published FHP contract.
        self.assertEqual(
            constraints(self.fhp, self.fhp),
            constraints(self.published_fhp, self.published_fhp),
        )

    def test_fhgff3_profile_rejects_a_record_without_a_genome_link(self):
        instance = copy.deepcopy(self.instance)
        del instance["genomeReference"]
        self.assertTrue(list(self.fhgff3_base.iter_errors(instance)))
        self.assertTrue(list(self.fhgff3_validator.iter_errors(instance)))

    def test_fhgff3_profile_accepts_one_annotates_parent(self):
        instance = self.record()
        self.assertEqual(list(self.fhgff3_base.iter_errors(instance)), [])
        self.assertEqual(list(self.fhgff3_validator.iter_errors(instance)), [])

    def test_fhgff3_profile_rejects_multiple_annotates_parents(self):
        instance = self.record()
        instance["derivedFrom"] = [self.record()["derivedFrom"][0]] * 2
        self.assertTrue(list(self.fhgff3_base.iter_errors(instance)))
        self.assertTrue(list(self.fhgff3_validator.iter_errors(instance)))

    def test_fhgff3_profile_rejects_an_annotates_parent_that_is_not_fhr(self):
        instance = self.record(header_type="FHP")
        self.assertTrue(list(self.fhgff3_base.iter_errors(instance)))
        self.assertTrue(list(self.fhgff3_validator.iter_errors(instance)))


class ProfileSecurityTests(unittest.TestCase):
    """A profile cannot invent or shadow the published base it claims to layer on."""

    def write_profile(self, directory, name, text):
        path = Path(directory) / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_fake_base_profile_is_rejected(self):
        """Importing only linkml:types and defining a class FHR is not a base."""
        with tempfile.TemporaryDirectory(dir=profiles.PROFILES_DIR) as directory:
            path = self.write_profile(
                directory,
                "fake-base.yaml",
                "id: https://example.org/fake-base\n"
                "name: FakeBase\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n"
                "classes:\n  FHR:\n    tree_root: true\n",
            )
            with self.assertRaises(profiles.UnsupportedProfileError) as caught:
                profiles.generate_profile(
                    path.relative_to(profiles.PROFILES_DIR), allow_path=True
                )
        self.assertIn("imports no published header type", str(caught.exception))

    def test_shadowed_import_is_ignored(self):
        """A sibling fhr_linkml.yaml must not replace the published model."""
        with tempfile.TemporaryDirectory(dir=profiles.PROFILES_DIR) as directory:
            self.write_profile(
                directory,
                "fhr_linkml.yaml",
                "id: https://example.org/shadow-fhr\n"
                "name: ShadowFHR\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n"
                "slots:\n  fakeBaseRequired:\n    required: true\n"
                "classes:\n  FHR:\n    tree_root: true\n"
                "    slots:\n    - fakeBaseRequired\n",
            )
            path = self.write_profile(
                directory,
                "shadow-profile.yaml",
                "id: https://example.org/shadow-profile\n"
                "name: ShadowProfile\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n- fhr_linkml\n"
                "classes:\n  ShadowFHR:\n    is_a: FHR\n    tree_root: true\n",
            )
            generated = profiles.generate_profile(
                path.relative_to(profiles.PROFILES_DIR), allow_path=True
            )
            published = json.loads((ROOT / "fhr.json").read_text(encoding="utf-8"))
            self.assertEqual(
                constraints(generated, generated),
                constraints(published, published),
            )
            self.assertNotIn("fakeBaseRequired", generated["properties"])

    def test_profile_class_may_not_shadow_a_published_base_class(self):
        with tempfile.TemporaryDirectory(dir=profiles.PROFILES_DIR) as directory:
            path = self.write_profile(
                directory,
                "shadow-class.yaml",
                "id: https://example.org/shadow-class\n"
                "name: ShadowClass\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n- fhr_linkml\n"
                "classes:\n  FHR:\n    tree_root: true\n",
            )
            with self.assertRaises(profiles.UnsupportedProfileError) as caught:
                profiles.generate_profile(
                    path.relative_to(profiles.PROFILES_DIR), allow_path=True
                )
        self.assertIn("shadowing", str(caught.exception))

    def test_profile_root_must_inherit_the_published_base_class(self):
        with tempfile.TemporaryDirectory(dir=profiles.PROFILES_DIR) as directory:
            path = self.write_profile(
                directory,
                "wrong-root.yaml",
                "id: https://example.org/wrong-root\n"
                "name: WrongRoot\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n- fhr_linkml\n"
                "classes:\n  WrongRoot:\n    is_a: Taxon\n    tree_root: true\n",
            )
            with self.assertRaises(profiles.UnsupportedProfileError) as caught:
                profiles.generate_profile(
                    path.relative_to(profiles.PROFILES_DIR), allow_path=True
                )
        self.assertIn("does not inherit the published FHR class", str(caught.exception))

    def test_base_model_identity_mismatch_is_rejected(self):
        with mock.patch.dict(
            profiles.PUBLISHED_BASES["FHR"], {"id": "https://example.org/not-fhr"}
        ):
            with self.assertRaises(profiles.UnsupportedProfileError) as caught:
                profiles.generate_profile(PROFILE)
        self.assertIn("expected FHR identity", str(caught.exception))

    def test_registry_header_type_mismatch_is_rejected(self):
        with self.assertRaises(profiles.UnsupportedProfileError) as caught:
            profiles.generate_profile(
                PROFILE,
                registry=entry(header_type="FHP", base_model="fhp_linkml.yml"),
            )
        self.assertIn("header_type", str(caught.exception))

    def test_registry_base_model_must_match_header_type(self):
        with self.assertRaises(profiles.ProfileRegistryError) as caught:
            profiles.resolve_profile(
                PROFILE, registry=entry(base_model="fhp_linkml.yml")
            )
        self.assertIn("base_model", str(caught.exception))

    def test_registry_requires_version_and_applicability(self):
        for field in ("profileVersion", "applicability"):
            with self.subTest(field=field):
                value = entry()
                del value[PROFILE][field]
                with self.assertRaises(profiles.ProfileRegistryError) as caught:
                    profiles.resolve_profile(PROFILE, registry=value)
                self.assertIn(field, str(caught.exception))

    def test_registry_model_path_traversal_is_rejected(self):
        with self.assertRaises(profiles.ProfileRegistryError) as caught:
            profiles.resolve_profile(
                PROFILE, registry=entry(model="../fhr.json")
            )
        self.assertIn("..", str(caught.exception))

    def test_profile_path_traversal_is_rejected(self):
        for name in (
            "../registry.yaml",
            "sub/../../fhr.json",
            str(profiles.PROFILES_DIR / "agbiodata-fhr.yaml"),
        ):
            with self.subTest(path=name):
                with self.assertRaises(profiles.UnsupportedProfileError):
                    profiles.resolve_profile(name, allow_path=True)

    def test_path_loading_is_explicit_and_registry_is_the_default(self):
        """Without allow_path, a path string is only a profile id, not a file."""
        with self.assertRaises(profiles.UnsupportedProfileError) as caught:
            profiles.generate_profile(str(FHGFF3_PROFILE))
        self.assertIn("not in registry.yaml", str(caught.exception))

    def test_profile_without_a_published_header_type_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=profiles.PROFILES_DIR) as directory:
            path = self.write_profile(
                directory,
                "orphan-profile.yaml",
                "id: https://example.org/orphan\n"
                "name: OrphanProfile\n"
                "prefixes:\n  linkml: https://w3id.org/linkml/\n"
                "default_range: string\n"
                "imports:\n- linkml:types\n"
                "classes:\n  Orphan:\n    tree_root: true\n",
            )
            with self.assertRaises(profiles.UnsupportedProfileError) as caught:
                profiles.generate_profile(
                    path.relative_to(profiles.PROFILES_DIR), allow_path=True
                )
        self.assertIn("imports no published header type", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
