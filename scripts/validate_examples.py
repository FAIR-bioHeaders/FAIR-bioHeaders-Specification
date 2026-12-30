"""Validate the published schema and its JSON/YAML examples.

Each example is validated against the contract its ``schema`` value selects
(docs/SCHEMA-VERSIONS.md V1-V8): an example that cites a release is checked against
that release's schema, read from its tag, and one that selects the current contract
against ``--schema``, which must be the contract of the type the example selects.
While a later contract is prepared (specs/016), the examples keep citing the
authoring release (schemas/versions.json); the ``prepared/`` directories hold
examples that cite the prepared release, which select the working-tree contracts.
"""

import argparse
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
import yaml

ROOT = Path(__file__).resolve().parents[1]
DIALECT = "https://json-schema.org/draft/2020-12/schema"
sys.path.insert(0, str(ROOT / "scripts"))
import check_conformance  # noqa: E402
sys.path.pop(0)


# The required root key that names each header type's contract.
SUBJECT_TYPES = {"genome": "FHR", "proteome": "FHP", "annotation": "FHGFF3"}


def schema_type(schema):
    """The header type whose contract ``schema`` is, from its required root key."""
    required = set(schema.get("required", []))
    found = [kind for key, kind in SUBJECT_TYPES.items() if key in required]
    return found[0] if len(found) == 1 else None


def load_document(path):
    with path.open(encoding="utf-8") as stream:
        if path.suffix == ".json":
            return json.load(stream)
        return yaml.safe_load(stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, default=ROOT / "fhr.json")
    parser.add_argument("--examples", type=Path, default=ROOT / "examples")
    args = parser.parse_args()

    try:
        schema = load_document(args.schema)
        if not isinstance(schema, dict) or schema.get("$schema") != DIALECT:
            raise ValueError(f"expected $schema: {DIALECT}")
        Draft202012Validator.check_schema(schema)
    except (OSError, ValueError, yaml.YAMLError, SchemaError) as error:
        print(f"{args.schema}: invalid schema: {error}", file=sys.stderr)
        return 1

    examples = sorted(
        path for path in args.examples.glob("*")
        if path.is_file() and path.suffix in {".json", ".yaml", ".yml"}
    )
    if not examples:
        print(f"{args.examples}: no JSON/YAML examples found", file=sys.stderr)
        return 1

    validator = check_conformance.schema_validator(schema)
    expected_type = schema_type(schema)
    registry = json.loads(check_conformance.REGISTRY_PATH.read_text(encoding="utf-8"))
    selected = {}
    failed = False
    for path in examples:
        try:
            instance = load_document(path)
        except (OSError, ValueError, yaml.YAMLError) as error:
            print(f"{path}: parse error: {error}", file=sys.stderr)
            failed = True
            continue
        check = validator
        if isinstance(instance, dict) and "schema" in instance:
            header_type, release, name = check_conformance.select_record(instance, registry)
            if release is None:
                print(f"{path}: unsupported schema version: {instance['schema']}",
                      file=sys.stderr)
                failed = True
                continue
            if expected_type is not None and header_type != expected_type:
                print(f"{path}: selects the {header_type} contract ({name}), but "
                      f"{args.schema} is the {expected_type} contract", file=sys.stderr)
                failed = True
                continue
            if release not in ("main", registry["current"]):
                if (release, name) not in selected:
                    selected[release, name] = check_conformance.schema_validator(
                        check_conformance.load_schema(release, name, registry))
                check = selected[release, name]
        errors = sorted(check.iter_errors(instance), key=lambda error: error.json_path)
        for error in errors:
            print(f"{path}: {error.json_path}: {error.message}", file=sys.stderr)
        if errors:
            failed = True
        else:
            print(f"{path}: valid")

    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
