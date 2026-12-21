# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The FHGFF3 schema (specs/007-gff3-header data-model.md, contracts/fhgff3-schema.md)."""

import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

from jsonschema import Draft202012Validator, FormatChecker
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_conformance  # noqa: E402

spec = importlib.util.spec_from_file_location("generator", ROOT / "json-schema-generator.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)

# The FHGFF3 2.0 contract in this tree (specs/016), prepared for v1.0.0. The parent
# checksum placeholder is canonical base64 (R4), which FHGFF3 2.0 checks.
URL = "https://w3id.org/fair-bioheaders/fhgff3/v1.0.0"
CHECKSUM = "A" * 43 + "="
GENOME = {"headerType": "FHR", "checksum": "Q" * 43 + "=", "relationship": "annotates"}
REFERENCE = {"accession": "SYNTHETIC_ASSEMBLY.1", "seqcol_id": "S" * 32}
MINIMAL = {
    "schema": URL,
    "schemaVersion": "2.0",
    "annotation": "Synthetic annotation (placeholder)",
    "taxon": {"name": "Homo sapiens", "uri": "https://identifiers.org/taxonomy:9606"},
    "version": "1.0",
    "metadataAuthor": [{"name": "Synthetic author (placeholder)"}],
    "dateCreated": "2026-10-13",
    "derivedFrom": [GENOME],
    "checksum": CHECKSUM,
}
RICH = dict(
    MINIMAL,
    genomeReference=dict(REFERENCE, assemblyName="SyntheticAssembly1"),
    derivedFrom=[GENOME, {"headerType": "FHT", "checksum": CHECKSUM,
                          "relationship": "filteredFrom"}],
    source=[{"name": "Synthetic evidence set", "setIdentifier": "SET-1",
             "description": "RNA-seq evidence"}],
    annotationSoftware=[{"name": "ExamplePredictor", "version": "1.0",
                         "uri": "https://example.org/predictor",
                         "commandLineOption": ["--species", "human"]}],
    annotationProtocol="https://example.org/protocol",
    soVersion="2026-08-07",
    featureCounts=[{"featureType": "gene", "count": 2}, {"featureType": "SO:0000234", "count": 3}],
    completeness={"lineageDataset": "primates_odb10", "completeSingle": 1,
                  "completeDuplicated": 0, "fragmented": 0, "missing": 1, "total": 2},
    documentation="Synthetic record for tests",
)
DELETE = object()


def changed(path, value, base=RICH):
    record = copy.deepcopy(base)
    *parents, last = path.split(".")
    node = record
    for part in parents:
        node = node[int(part)] if part.isdigit() else node[part]
    if value is DELETE:
        del node[int(last) if last.isdigit() else last]
    else:
        node[int(last) if last.isdigit() else last] = value
    return record


def without(record, *keys):
    return {key: value for key, value in record.items() if key not in keys}


REJECTED = [
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/Other-Specification/"
     "main/fhgff3.json", "only the two FAIR-bioHeaders specification repositories"),
    ("annotation", DELETE, "annotation is required"),
    ("schemaVersion", 1, "schemaVersion is the string 1.0"),
    ("schemaVersion", "3.0", "FHR's version is not FHGFF3's"),
    ("schemaVersion", "2.1", "FHGFF3 2.0 accepts only 2.0"),
    ("schemaVersion", "1.2", "an FHGFF3 1.x record is read against its own release"),
    ("schema", "https://w3id.org/fair-bioheaders/fhr/v0.4.0", "an FHR w3id URL"),
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/main/fhp.json",
     "an FHP schema URL is not an FHGFF3 schema URL"),
    ("genomeReference.seqcol_id", DELETE, "half a genome reference"),
    ("genomeReference.accession", DELETE, "half a genome reference"),
    ("genomeReference.accession", "GCA 1", "accession with whitespace"),
    ("genomeReference.seqcol_id", "short", "SeqCol digest of the wrong length"),
    ("genomeReference.extra", "x", "closed genome reference"),
    ("featureCounts.0.count", -1, "negative count"),
    ("featureCounts.0.featureType", "five prime UTR", "feature type with whitespace"),
    ("featureCounts.0.extra", 1, "closed feature count"),
    ("derivedFrom.0.relationship", "encodes", "relationship outside the vocabulary"),
    ("annotationSoftware.0.name", DELETE, "software without a name"),
    ("sourceType", "predicted", "FHP-only key"),
    ("genome", "x", "FHR-only key"),
    ("soVersion", None, "null is not a value"),
    ("completeness.lineageDataset", "primates_odb12.", "dotted version with no digits "
     "after the last dot"),
    ("completeness.lineageDataset", "Primates_odb12.2", "dataset names are lower case"),
    # FHGFF3 2.0 (specs/016, #330 items 3-8).
    ("annotation", "\u2028", "a required value is non-blank"),
    ("version", "", "a required value is non-blank"),
    ("metadataAuthor", [], "at least one metadata author"),
    ("taxon.uri", DELETE, "taxon.uri is required"),
    ("taxon.uri", "urn:lsid:itis.gov:itis_tsn:180092", "not one of the four forms"),
    ("metadataAuthor.0", {"name": "x", "nameType": "Organizational",
                          "uri": "https://orcid.org/0000-0002-1825-0097"},
     "ORCID identifies people"),
    ("annotationProtocol", "data:text/plain,x", "not an R14 link scheme"),
    ("annotationSoftware.0.name", "\ufeff", "a software name is non-blank"),
    ("derivedFrom.0.checksum", "Q" * 42 + "R=", "a noncanonical parent checksum (R4)"),
    ("checksum", "A" * 42 + "/=", "a noncanonical checksum (R4)"),
]
ACCEPTED = [
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/"
     "main/fhgff3.json", "the canonical repository name since #108"),
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/"
     "v0.4.0/fhgff3.json", "a release tag under the canonical name"),
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/main/fhgff3.json",
     "the raw-main URL"),
    ("schema", "https://raw.githubusercontent.com/FAIR-bioHeaders/FHR-Specification/v0.4.0/"
     "fhgff3.json", "a release's raw tag URL"),
    ("soVersion", "2.5.3", "an older numbered SO release"),
    ("featureCounts.0.featureType", "SO:0000704", "an SO accession as the type"),
    ("genomeReference.assemblyName", DELETE, "assemblyName is optional"),
    ("schemaVersion", "2.0", "the FHGFF3 2.0 contract this tree prepares (specs/016)"),
    ("completeness.lineageDataset", "enterobacterales_odb12.2", "dotted BUSCO dataset "
     "versions (#170) are part of 2.0 from its first minor"),
    ("taxon.uri", "https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN"
     "&search_value=180092", "an ITIS TSN (the ##species comparison is skipped, G-rules)"),
    ("metadataAuthor.0", {"name": "Synthetic organisation (placeholder)",
                          "nameType": "Organizational", "uri": "https://ror.org/02mhbdp94"},
     "an organisation with a ROR identifier"),
]
LINKS = {
    "checksum link only": (without(MINIMAL), True),
    "reference only": (dict(without(MINIMAL, "derivedFrom"), genomeReference=REFERENCE), True),
    "both forms": (dict(MINIMAL, genomeReference=REFERENCE), True),
    "reference and another parent": (
        dict(without(MINIMAL, "derivedFrom"), genomeReference=REFERENCE,
             derivedFrom=[{"headerType": "FHGFF3", "checksum": CHECKSUM,
                           "relationship": "filteredFrom"}]), True),
    "neither": (without(MINIMAL, "derivedFrom"), False),
    "a parent that is not the genome": (
        dict(MINIMAL, derivedFrom=[dict(GENOME, relationship="filteredFrom")]), False),
    "two annotates items": (
        dict(MINIMAL, derivedFrom=[GENOME, dict(GENOME, checksum=CHECKSUM)]), False),
    "annotates an FHP file": (
        dict(MINIMAL, derivedFrom=[dict(GENOME, headerType="FHP")]), False),
    "annotates an FHP file beside a reference": (
        dict(MINIMAL, genomeReference=REFERENCE,
             derivedFrom=[dict(GENOME, headerType="FHP")]), False),
    "annotates without a checksum": (
        dict(MINIMAL, derivedFrom=[without(GENOME, "checksum")]), False),
}


class FHGFF3SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.published = json.loads((ROOT / "fhgff3.json").read_text(encoding="utf-8"))
        cls.validator = Draft202012Validator(cls.published, format_checker=FormatChecker())

    def errors(self, record):
        return list(self.validator.iter_errors(record))

    def test_published_schema_is_the_generator_output(self):
        self.assertEqual(self.published, generator.generate_fhgff3())
        Draft202012Validator.check_schema(self.published)

    def test_required_fields(self):
        self.assertEqual(self.published["required"], [
            "schema", "schemaVersion", "annotation", "taxon", "version", "metadataAuthor",
            "dateCreated", "checksum"])

    def test_minimal_and_rich_records_are_valid(self):
        self.assertEqual(self.errors(MINIMAL), [])
        self.assertEqual(self.errors(RICH), [])

    def test_dotted_busco_versions_are_held_to_1_2(self):
        """#170 mirrors FHP: in the released FHGFF3 1.2 contract (v0.8.0, read from its
        tag) a dotted dataset version requires schemaVersion "1.2"; records stating
        "1.0" or "1.1" keep the single-integer suffix. FHGFF3 2.0 has the dotted
        pattern from its first minor."""
        released = check_conformance.load_schema("v0.8.0", "fhgff3.json")
        validator = Draft202012Validator(released, format_checker=FormatChecker())
        old = dict(RICH, schema="https://w3id.org/fair-bioheaders/fhgff3/v0.8.0")
        old["derivedFrom"] = [dict(GENOME, checksum="B" * 43 + "=")] + RICH["derivedFrom"][1:]
        for version in ("1.0", "1.1"):
            with self.subTest(schemaVersion=version):
                record = changed("schemaVersion", version, old)
                record = changed("completeness.lineageDataset",
                                 "enterobacterales_odb12.2", record)
                self.assertTrue(list(validator.iter_errors(record)))
        for dataset in ("enterobacterales_odb12.2", "bacteria_odb12.2"):
            for label, check, base, version in (("v0.8.0", validator, old, "1.2"),
                                                ("2.0", self.validator, RICH, "2.0")):
                with self.subTest(schema=label, dataset=dataset):
                    record = changed("schemaVersion", version, base)
                    record = changed("completeness.lineageDataset", dataset, record)
                    self.assertEqual(list(check.iter_errors(record)), [])
        for dataset in ("primates_odb12.", "primates_odb.12", "primates_odb12..2",
                        "primates_odb12.2b", "Primates_odb12.2"):
            with self.subTest(schemaVersion="2.0", dataset=dataset):
                record = changed("completeness.lineageDataset", dataset)
                self.assertTrue(self.errors(record))

    def test_genome_link_rule(self):
        for name, (record, valid) in LINKS.items():
            with self.subTest(case=name):
                self.assertEqual(not self.errors(record), valid)

    def test_genome_link_rule_is_on_the_root_and_the_class(self):
        for node in (self.published, self.published["$defs"]["FHGFF3"]):
            self.assertIn("anyOf", node)
            self.assertIn("allOf", node)

    def test_rejected_values(self):
        for path, value, reason in REJECTED:
            with self.subTest(path=path, reason=reason):
                self.assertTrue(self.errors(changed(path, value)), reason)

    def test_accepted_values(self):
        for path, value, reason in ACCEPTED:
            with self.subTest(path=path, reason=reason):
                self.assertEqual(self.errors(changed(path, value)), [], reason)

    def test_every_object_is_closed(self):
        for name, definition in self.published["$defs"].items():
            if definition.get("type") == "object" and "properties" in definition \
                    and not name.startswith("Annotates"):
                with self.subTest(definition=name):
                    self.assertIs(definition.get("additionalProperties"), False)
        self.assertIs(self.published.get("additionalProperties"), False)

    def test_no_fhr_or_fhp_only_keys(self):
        fhr = json.loads((ROOT / "fhr.json").read_text(encoding="utf-8"))
        fhp = json.loads((ROOT / "fhp.json").read_text(encoding="utf-8"))
        own = set(self.published["properties"])
        self.assertEqual((set(fhr["properties"]) - set(fhp["properties"])) & own, set())
        self.assertEqual({"proteome", "sourceType", "geneticCode", "isoformPolicy",
                          "predictionSoftware", "sequenceStats"} & own, set())
        self.assertNotIn("seqcol_id", own)

    def test_other_schemas_do_not_accept_fhgff3_records(self):
        for name in ("fhr.json", "fhp.json"):
            schema = json.loads((ROOT / name).read_text(encoding="utf-8"))
            with self.subTest(schema=name):
                self.assertTrue(list(Draft202012Validator(schema).iter_errors(MINIMAL)))

    def test_fhr_and_fhp_are_unchanged(self):
        # FHGFF3 and the shared module must not change FHR or FHP.
        fhr = generator.generate()
        self.assertNotIn("annotation", fhr["properties"])
        self.assertNotIn("GenomeReference", fhr["$defs"])
        published_fhp = json.loads((ROOT / "fhp.json").read_text(encoding="utf-8"))
        self.assertEqual(generator.generate_fhp(), published_fhp)


class FHGFF3ExampleTests(unittest.TestCase):
    """The FHGFF3 examples (spec FR-018, SC-001, SC-005)."""

    EXAMPLES = ROOT / "examples" / "fhgff3"

    @staticmethod
    def errors(record):
        """Errors under the contract the record cites (V1-V8): the examples cite the
        authoring release, not the FHGFF3 2.0 contract prepared in this tree."""
        _, release, name = check_conformance.select_record(record)
        schema = check_conformance.load_schema(release, name)
        return list(Draft202012Validator(schema, format_checker=FormatChecker())
                    .iter_errors(record))

    def metadata(self, name):
        data = (self.EXAMPLES / name).read_bytes()
        stated, computed = check_conformance.fhr_checksum(data, "fhgff3")
        header = "\n".join(line[2:] for line in data.decode("utf-8").splitlines()
                           if line.startswith("#~"))
        return data, stated, computed, yaml.safe_load(header)

    def test_metadata_examples_are_valid(self):
        names = ["annotation.fhgff3.yaml", "minimal-reference.fhgff3.json", "rich.fhgff3.yaml"]
        for name in names:
            text = (self.EXAMPLES / name).read_text(encoding="utf-8")
            record = json.loads(text) if name.endswith(".json") else yaml.safe_load(text)
            with self.subTest(example=name):
                self.assertEqual(self.errors(record), [])

    def test_minimal_reference_adds_only_the_subject_and_the_link(self):
        record = json.loads((self.EXAMPLES / "minimal-reference.fhgff3.json").read_text())
        core = {"schema", "schemaVersion", "taxon", "version", "metadataAuthor",
                "dateCreated", "checksum", "documentation"}
        self.assertEqual(set(record) - core, {"annotation", "genomeReference"})

    def test_headed_examples(self):
        genome = (self.EXAMPLES / "genome.fhr.fasta").read_bytes()
        genome_checksum = check_conformance.fhr_checksum(genome, "fasta")
        self.assertEqual(genome_checksum[0], genome_checksum[1])
        for name in ("annotation.fhgff3.gff3", "embedded-fasta.fhgff3.gff3",
                     "stale-parent.fhgff3.gff3", "header-invalid.fhgff3.gff3"):
            data, stated, computed, record = self.metadata(name)
            with self.subTest(example=name):
                self.assertTrue(data.startswith(b"##gff-version 3\n#~"))
                self.assertEqual(stated, computed)
                errors = self.errors(record)
                if name == "header-invalid.fhgff3.gff3":
                    self.assertTrue(errors)
                    continue
                self.assertEqual(errors, [])
                link = record["derivedFrom"][0]["checksum"]
                if name == "stale-parent.fhgff3.gff3":
                    self.assertNotEqual(link, genome_checksum[1])
                else:
                    self.assertEqual(link, genome_checksum[1])
        _, _, _, record = self.metadata("annotation.fhgff3.gff3")
        companion = yaml.safe_load((self.EXAMPLES / "annotation.fhgff3.yaml").read_text())
        self.assertEqual(record, companion)
        self.assertIn(b"##FASTA", (self.EXAMPLES / "embedded-fasta.fhgff3.gff3").read_bytes())

    def test_plain_example_has_no_header(self):
        data = (self.EXAMPLES / "no-header.gff3").read_bytes()
        self.assertTrue(data.startswith(b"##gff-version 3\n"))
        self.assertNotIn(b"#~", data)


if __name__ == "__main__":
    unittest.main()
