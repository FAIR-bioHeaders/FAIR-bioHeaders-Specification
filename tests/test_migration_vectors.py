# SPDX-License-Identifier: MPL-2.0
"""Exercise the migration corpus independently of an installed engine."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("migration", ROOT / "scripts/check_migration.py")
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def metadata(data):
    return yaml.safe_load(b"\n".join(line[2:] for line in data.splitlines()
                                     if line.startswith((b";~", b"#~"))))


class MigrationVectors(unittest.TestCase):
    def test_contract_deltas(self):
        cases, files, stamps = migration.load()
        targets = {"genome-v3.fasta": ("fhr", "3.0"), "graph-v3.gfa": ("fhr", "3.0"),
                   "protein-v2.fasta": ("fhp", "2.0"), "linked-v2.fasta": ("fhp", "2.0"),
                   "annotation-v2.gff3": ("fhgff3", "2.0")}
        for case in cases:
            with self.subTest(case=case["id"]):
                source = metadata(files[case["input"]])
                dst = case["output"]
                if dst is None:
                    continue
                family, version = targets[dst]
                source.update(schema=f"https://w3id.org/fair-bioheaders/{family}/v1.0.0",
                              schemaVersion=version, checksum=stamps[dst])
                if case["id"] == "supply-uri":
                    self.assertNotIn("uri", source["taxon"])
                    self.assertEqual(case["operations"], [{"op": "add", "path": "/taxon/uri",
                                      "value": "https://identifiers.org/taxonomy:9606"}])
                    source["taxon"]["uri"] = case["operations"][0]["value"]
                if case["id"] == "graph":
                    self.assertEqual(source["taxon"]["uri"], "https://identifiers.org/taxonomy:009606")
                    source["taxon"]["uri"] = "https://identifiers.org/taxonomy:9606"
                if dst == "linked-v2.fasta":
                    self.assertEqual(case["ledger_from"], "parent")
                    source["derivedFrom"][0]["checksum"] = stamps["genome-v3.fasta"]
                self.assertEqual(source, metadata(files[dst]))

    def test_control_inputs(self):
        _, files, _ = migration.load()
        self.assertEqual(files["tamper.fasta"], files["genome.fasta"].replace(b"ACGTACGT", b"ACGTACGA"))
        self.assertIn(b"\r\n", files["genome-v3.fasta"])
        self.assertTrue(files["annotation-v2.gff3"].startswith(b"##gff-version 3\n"))
        self.assertIn("x-fhgm-models", metadata(files["models.gff3"]))
        self.assertNotIn("uri", metadata(files["missing.fasta"])["taxon"])
        self.assertEqual(metadata(files["transcript.fasta"])["schemaVersion"], "1.0")
        self.assertEqual(metadata(files["legacy.fasta"])["schemaVersion"], 1)

    def test_wrong_link_even_after_restamping(self):
        # A valid file checksum does not establish parent identity.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "migration"
            shutil.copytree(migration.CORPUS, root)
            _, files, stamps = migration.load(root)
            name = "linked-v2.fasta"
            data = files[name].replace(stamps["genome-v3.fasta"].encode(),
                                       stamps["graph-v3.gfa"].encode())
            covered = b"".join(line for line in data.splitlines(keepends=True)
                               if not line.startswith(b";~checksum: "))
            stamp = base64.b64encode(hashlib.new("sha512_256", covered).digest())
            data = data.replace(stamps[name].encode(), stamp)
            (root / "files" / name).write_bytes(data)
            path = root / "cases.json"
            doc = json.loads(path.read_bytes())
            doc["files"][name] = hashlib.sha256(data).hexdigest()
            path.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "wrong parent"):
                migration.load(root)

    def test_inventory_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "migration"
            shutil.copytree(migration.CORPUS, root)
            path = root / "cases.json"
            doc = json.loads(path.read_bytes())
            cases = doc["cases"]
            for broken in ([], cases[:-1], cases[:-1] + cases[:1], [dict(cases[0], status="skipped")] + cases[1:]):
                path.write_text(json.dumps(dict(doc, cases=broken)), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "case or status"):
                    migration.load(root)
            path.write_text(json.dumps(doc), encoding="utf-8")
            file = root / "files/genome.fasta"
            file.write_bytes(file.read_bytes().replace(b"ACGTACGT", b"TCGTACGT"))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                migration.load(root)
            doc["files"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
            path.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "checksum"):
                migration.load(root)
            file.unlink()
            with self.assertRaisesRegex(ValueError, "inventory"):
                migration.load(root)
