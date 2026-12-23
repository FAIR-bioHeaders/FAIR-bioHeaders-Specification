"""Generate the FHR, FHP and FHGFF3 JSON Schemas from their LinkML models.

FHR's output must stay validation-equivalent to the hand-written fhr.json;
FHP's and FHGFF3's outputs are the published fhp.json and fhgff3.json
(specs/006-protein-header D-01, specs/007-gff3-header D-01).
"""

import argparse
import copy
import json
from pathlib import Path
import re

from linkml.generators.jsonschemagen import JsonSchemaGenerator
from linkml_runtime import SchemaView

ROOT = Path(__file__).resolve().parent
DIALECT = "https://json-schema.org/draft/2020-12/schema"
# The release that publishes the contracts generated here (schemas/versions.json
# "current"); it names their versioned $id (#246).
REGISTRY = json.loads((ROOT / "schemas" / "versions.json").read_text(encoding="utf-8"))


def _release_key(release):
    return tuple(int(part) for part in release.lstrip("v").split("."))


def first_release(header_type, schema_version):
    """The earliest release whose row carries ``schema_version`` for ``header_type``: the
    release that publishes the contract, and so its versioned identity (#246), as for
    FHT 1.0 (v0.7.0). Later releases that repeat the row do not change it."""
    releases = [release for release, row in REGISTRY["releases"].items()
                if row.get(header_type) == schema_version]
    if not releases:
        raise ValueError(f"schemas/versions.json has no release with {header_type} "
                         f"{schema_version!r}")
    return min(releases, key=_release_key)
# Core string slots whose exact length LinkML cannot express.
EXACT_LENGTHS = {"checksum": 44, "seqcol_id": 32}
# FHGFF3 genome link (specs/007-gff3-header research D-03). LinkML cannot say
# "derivedFrom contains an item with these values", so the rule is added after
# generation and reused for profiles that subclass FHGFF3.
GENOME_LINK_DEFINITIONS = {
    "AnnotatesGenome": {
        "description": "A derivedFrom item that links the annotated FHR genome by checksum",
        "type": "object",
        "required": ["headerType", "relationship"],
        "properties": {"headerType": {"const": "FHR"}, "relationship": {"const": "annotates"}},
    },
    "AnnotatesAny": {
        "description": "A derivedFrom item with the relationship annotates",
        "type": "object",
        "required": ["relationship"],
        "properties": {"relationship": {"const": "annotates"}},
    },
}
GENOME_LINK_RULE = {
    "anyOf": [
        {"required": ["genomeReference"]},
        {
            "required": ["derivedFrom"],
            "properties": {
                "derivedFrom": {"contains": {"$ref": "#/$defs/AnnotatesGenome"}}
            },
        },
    ],
    "allOf": [
        {
            "not": {
                "required": ["derivedFrom"],
                "properties": {
                    "derivedFrom": {
                        "contains": {"$ref": "#/$defs/AnnotatesAny"},
                        "minContains": 2,
                    }
                },
            }
        },
        {
            "properties": {
                "derivedFrom": {
                    "items": {
                        "if": {"$ref": "#/$defs/AnnotatesAny"},
                        "then": {"properties": {"headerType": {"const": "FHR"}}},
                    }
                }
            }
        },
    ],
}


# Extension fields (docs/FORMAT.md R15, specs/015-extension-fields). LinkML cannot
# express patternProperties, propertyNames or a conditional, so they are added to
# each header type's root after generation. Nested objects stay closed.
EXTENSION_PATTERN = "^x-[A-Za-z0-9][A-Za-z0-9_.-]*$"
EXTENSION_FIELD = {
    "description": (
        "Extension field (docs/FORMAT.md R15): any value; it means nothing to the standard"
    )
}
# Python's "$" also matches before a final line feed, ECMA-262's does not; no key
# may contain one, so both dialects accept the same keys (research R-01). The majors
# of specs/016 put the same guard beside every "$"-anchored value pattern too
# (_no_trailing_line_feed).
NO_LINE_FEED = {"not": {"pattern": "\n"}}
# The first schemaVersion of each type's current major, when that minor has no
# extension fields (specs/015 research R-02). Extension fields arrived in FHR 2.1
# and FHP/FHGFF3 1.1; the majors of specs/016 (FHR 3.0, FHP 2.0, FHGFF3 2.0) have
# them from their first minor, so no type needs the gate today.
FIRST_MINOR = {}


def extension_gate(version):
    """The rule that a record stating ``version`` has no extension fields."""
    return {
        "description": (
            f"A record that states schemaVersion {version} has no extension fields "
            "(docs/SCHEMA-VERSIONS.md)"
        ),
        "if": {
            "required": ["schemaVersion"],
            "properties": {"schemaVersion": {"const": version}},
        },
        "then": {"propertyNames": {"not": {"pattern": "^x-"}}},
    }


# Dotted BUSCO dataset versions (FAIR-bioHeaders-Specification#170, proposed
# FHP/FHGFF3 1.2). schemas/shared.yaml carries the widened 1.2 pattern; LinkML
# cannot condition a nested slot on the record's schemaVersion, so the gates
# for the earlier minors are added here, after generation, like the extension
# rule above. A record that states "1.0" or "1.1" is held to that minor: the
# single-integer suffix it saw (docs/SCHEMA-VERSIONS.md). FHR has no
# completeness slot, so only FHP and FHGFF3 get this rule.
# FHP and FHGFF3 2.0 (specs/016) accept only schemaVersion "2.0", whose pattern is
# the widened one, so the gates are no longer needed; they stay defined for the
# record and for a later major that might need them again.
LINEAGE_BASE_PATTERN = "^[a-z0-9_]+_odb[0-9]+$"
MINORS_WITHOUT_DOTTED_LINEAGE = ()


def lineage_gate(version):
    """The rule that a record stating ``version`` has no dotted dataset version."""
    return {
        "description": (
            f"A record that states schemaVersion {version} has no dotted BUSCO dataset "
            "version (#170; docs/SCHEMA-VERSIONS.md)"
        ),
        "if": {
            "required": ["schemaVersion", "completeness"],
            "properties": {"schemaVersion": {"const": version}},
        },
        "then": {
            "properties": {
                "completeness": {
                    "properties": {"lineageDataset": {"pattern": LINEAGE_BASE_PATTERN}}
                }
            }
        },
    }


def _nodes(generated, root_names):
    """The schema root plus the named ``$defs`` entries, without duplicates."""
    yield generated
    definitions = generated.get("$defs", {})
    for name in dict.fromkeys(root_names):
        if name in definitions and definitions[name] is not generated:
            yield definitions[name]


def apply_common_rules(generated):
    """Post-process every generated type: schemaVersion enum, exact lengths, dialect."""
    # All nested objects are closed (v0.4). The published contract writes the
    # schemaVersion restriction as an enum so later versions can be listed.
    for node in (generated, *generated["$defs"].values()):
        version = node.get("properties", {}).get("schemaVersion", {})
        if "const" in version:
            version["enum"] = [version.pop("const")]
        # A trailing newline satisfies "$" in Python regexes; pin the exact length.
        for name, length in EXACT_LENGTHS.items():
            if name in node.get("properties", {}):
                node["properties"][name].update(minLength=length, maxLength=length)
    generated["$schema"] = DIALECT
    return generated


def apply_extension_rules(generated, header_type, *root_names):
    """Allow top-level extension fields (R15) on the root and the named roots.

    A record that states the type's first minor ``schemaVersion`` may not use them,
    when that minor predates extension fields (``FIRST_MINOR``).
    """
    for node in _nodes(generated, root_names):
        node["patternProperties"] = {EXTENSION_PATTERN: copy.deepcopy(EXTENSION_FIELD)}
        node["propertyNames"] = copy.deepcopy(NO_LINE_FEED)
        if header_type in FIRST_MINOR:
            node.setdefault("allOf", []).append(extension_gate(FIRST_MINOR[header_type]))
    return generated


def apply_lineage_rules(generated, *root_names):
    """Hold records stating FHP/FHGFF3 1.0 or 1.1 to the undotted lineage pattern (#170)."""
    for node in _nodes(generated, root_names):
        if "completeness" not in node.get("properties", {}):
            continue
        for version in MINORS_WITHOUT_DOTTED_LINEAGE:
            node.setdefault("allOf", []).append(lineage_gate(version))
    return generated


# The majors of specs/016 (FHR 3.0, FHP 2.0, FHGFF3 2.0; #330 items 3-8). The LinkML
# models express every constraint LinkML can: the root slot_usage of each model and the
# type-local subclasses of schemas/major.yaml and schemas/major-shared.yaml
# (IdentifiedTaxon, NamedAuthor, LinkedAccessionID, CanonicalDerivedFrom,
# NamedSoftware, NamedSource), which exist because schemas/core.yaml and
# schemas/shared.yaml are also imported by the published FHT 1.0 contract and must not
# change. This post-processing adds only what LinkML cannot express, as FHT 1.0 does
# (drafts/fht/upstream/json-schema-generator.py): minLength 1 beside every non-blank
# pattern, the nameType/uri coupling of an author (if/then), a not-line-feed guard beside
# every "$"-anchored pattern (_no_trailing_line_feed), and descriptions. It then
# checks that the generated schema carries the whole set, so the models and this table
# cannot drift apart silently.
#
# "Contains a non-blank character", the class FHT 1.0 uses: the union of the
# whitespace of Python's re and of ECMA-262, so that a value is blank in one dialect
# exactly when it is blank in the other ("\\S" differs between them).
NON_BLANK_CLASS = (
    "[^\\t-\\r \\x1c-\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a"
    "\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff]"
)
NON_BLANK = {"minLength": 1, "pattern": NON_BLANK_CLASS}
# docs/FORMAT.md R14 as a pattern (#330 item 5, maintainer rulings of 2026-12-20):
# printable ASCII only ("!" to "~"; non-ASCII is percent-encoded, RFC 3986), and
# either http, https or ftp (any letter case) with "//" and a first authority
# character that is a letter, a digit, "[" (an IP literal) or one of _~%!$&'()*+,;=
# (so not / ? # : @ . -), or urn:, doi: or info: with at least one character after
# the colon. No lookaround and no \u escape, so the pattern reads the same in
# ECMA-262 (with or without the u or v flag), Python re and RE2, with ECMA "$"
# semantics (the toolkit and check_conformance translate "$" for Python).
LINK_PATTERN = (
    "^(?:(?:[Hh][Tt][Tt][Pp][Ss]?|[Ff][Tt][Pp])://[A-Za-z0-9_~%!$&'\\(\\)*+,;=\\[]"
    "|(?:[Uu][Rr][Nn]|[Dd][Oo][Ii]|[Ii][Nn][Ff][Oo]):[!-~])[!-~]*$"
)
LINK_DESCRIPTION = (
    " The value has an accepted link scheme (docs/FORMAT.md R14): http, https or ftp "
    "with // and then a character other than / ? # : @ . - (a first-character check, "
    "not a host parse), or a urn:, doi: or info: identifier, in printable ASCII "
    "(percent-encode anything else)."
)
# taxon.uri (#189, #330 item 4): an NCBI Taxonomy taxid in one of five URL forms, or
# an ITIS TSN in the ITIS report URL form. The number has no leading zero.
TAXON_URI_PATTERN = (
    "^(?:(?:https://identifiers\\.org/taxonomy:"
    "|https?://purl\\.obolibrary\\.org/obo/NCBITaxon_"
    "|https://www\\.ncbi\\.nlm\\.nih\\.gov/Taxonomy/Browser/wwwtax\\.cgi\\?id="
    "|https://www\\.itis\\.gov/servlet/SingleRpt/SingleRpt\\?search_topic=TSN&search_value="
    ")[1-9][0-9]*"
    "|https://www\\.ncbi\\.nlm\\.nih\\.gov/datasets/taxonomy/[1-9][0-9]*/)$"
)
TAXON_URI_DESCRIPTION = (
    "Required taxonomy identifier: an NCBI Taxonomy taxid as "
    "https://identifiers.org/taxonomy:<taxid>, "
    "http://purl.obolibrary.org/obo/NCBITaxon_<taxid> (or https), "
    "https://www.ncbi.nlm.nih.gov/datasets/taxonomy/<taxid>/ or "
    "https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=<taxid>, or an ITIS TSN as "
    "https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=<TSN>. "
    "The URL form names the system; NCBI taxids and ITIS TSNs are different numbers."
)
ORCID_PATTERN = "^https://orcid\\.org/[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$"
# A ROR identifier: 0, six Crockford base32 characters (no i, l, o or u), two digits.
ROR_PATTERN = "^https://ror\\.org/0[0-9a-hjkmnp-tv-z]{6}[0-9]{2}$"
AGENT_URI_PATTERN = (
    "^https://(?:orcid\\.org/[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]"
    "|ror\\.org/0[0-9a-hjkmnp-tv-z]{6}[0-9]{2})$"
)


def author_identifier_rule(name_type, pattern, what):
    """An author with ``nameType`` ``name_type`` has a ``uri`` of ``pattern`` only."""
    return {
        "description": f"An author with nameType {name_type} has a uri that is {what} (#330 item 6)",
        "if": {"required": ["nameType"], "properties": {"nameType": {"const": name_type}}},
        "then": {"properties": {"uri": {"pattern": pattern}}},
    }


AUTHOR_RULES = [
    author_identifier_rule("Personal", ORCID_PATTERN, "an ORCID iD"),
    author_identifier_rule("Organizational", ROR_PATTERN, "a ROR identifier"),
]
# Canonical padded base64 of 32 bytes (docs/FORMAT.md R4): the two unused bits are
# zero, so the character before "=" is one of AEIMQUYcgkosw048 (#258 option 2).
CANONICAL_CHECKSUM_PATTERN = "^[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$"
# Any character but a line terminator: what ECMA-262's "." matches. Written out
# because "." differs between engines (Python's also matches \r, \u2028 and
# \u2029; Java's excludes \u0085), so the new majors use no bare ".".
NOT_LINE_TERMINATOR = "[^\\n\\r\\u2028\\u2029]"
# An identifier item (prefix:local) whose local part is non-blank (ruling R-c) and
# holds no line terminator; the earlier versions accept "doi: " because ".+" matches
# a space. "-" is escaped so the class also compiles with ECMA-262's v flag.
IDENTIFIER_PATTERN = ("^[A-Za-z0-9._\\-]+:" + NOT_LINE_TERMINATOR + "*" + NON_BLANK_CLASS
                      + NOT_LINE_TERMINATOR + "*$")
# "\S" differs between Python and ECMA-262 (U+FEFF, U+0085, U+001C to U+001F), so the
# new majors spell it as the non-blank class (review of #331, N7).
NON_BLANK_TOKEN_PATTERN = "^" + NON_BLANK_CLASS + "+$"
DOI_PATTERN = "^10\\.[0-9]+(\\.[0-9]+)*/" + NON_BLANK_CLASS + "+$"
# Root slots that are required strings, per header type (#330 item 3).
SUBJECT = {"FHR": "genome", "FHP": "proteome", "FHGFF3": "annotation"}
# Root slots whose value is a link (R14), per header type; relatedLink is a list.
ROOT_LINKS = {"FHR": ("assemblyProtocol",), "FHP": ("predictionProtocol",),
              "FHGFF3": ("annotationProtocol",)}
# Root string lists whose items are non-blank (maintainer ruling R-c), per header type.
ROOT_STRING_LISTS = {"FHR": ("genomeSynonym", "instrument"), "FHP": (), "FHGFF3": ()}
# Nested objects of the majors: (definition, slot) pairs that are links, objects whose
# required name must be non-blank, and the core objects they replace in each contract.
NESTED_LINKS = (("LinkedAccessionID", "url"), ("AssemblySoftware", "uri"),
                ("NamedSoftware", "uri"), ("NamedSource", "url"))
NAMED_OBJECTS = ("NamedAuthor", "AssemblySoftware", "NamedSoftware", "NamedSource")
REPLACED_CORE_OBJECTS = ("Taxon", "Author", "AccessionID", "DerivedFrom", "Software",
                         "Source")


def _no_trailing_line_feed(node):
    """NO_LINE_FEED beside every "$"-anchored string pattern.

    Python re, PCRE and Java let "$" match before a final line feed, so there a value
    with one appended still matches; ECMA-262 and RE2 do not. The guard is the one
    propertyNames uses, lookaround-free, and changes no verdict under ECMA-262. A
    pattern already bounded by maxLength (checksum, seqcol_id) or by an enum or const
    (schemaVersion) needs none. An existing "not" is kept and the guard joins allOf.
    """
    if isinstance(node, dict):
        pattern = node.get("pattern")
        if (isinstance(pattern, str) and pattern.endswith("$")
                and not pattern.endswith("\\$")
                and not {"maxLength", "enum", "const"} & set(node)
                and NO_LINE_FEED["not"] not in (node.get("not"), *(
                    item.get("not") for item in node.get("allOf", [])))):
            if "not" in node:
                node.setdefault("allOf", []).append(copy.deepcopy(NO_LINE_FEED))
            else:
                items = list(node.items())
                at = [key for key, _ in items].index("pattern") + 1
                node.clear()
                node.update(items[:at] + [("not", copy.deepcopy(NO_LINE_FEED["not"]))]
                            + items[at:])
        for key, value in node.items():
            if key not in ("not", "propertyNames"):
                _no_trailing_line_feed(value)
    elif isinstance(node, list):
        for value in node:
            _no_trailing_line_feed(value)


def _add_description(node, text):
    """Append ``text`` (which starts with a space) to the node's description."""
    current = node.get("description", "").rstrip(".")
    if text.strip() in current:
        return
    node["description"] = (current + "." + text) if current else text.strip()


def _non_blank_lengths(node):
    """minLength 1 beside every non-blank pattern (LinkML has no string length)."""
    if isinstance(node, dict):
        if node.get("pattern") == NON_BLANK_CLASS:
            node["minLength"] = 1
        for value in node.values():
            _non_blank_lengths(value)
    elif isinstance(node, list):
        for value in node:
            _non_blank_lengths(value)


def _references(node, found):
    if isinstance(node, dict):
        if isinstance(node.get("$ref"), str):
            found.add(node["$ref"].rsplit("/", 1)[-1])
        for value in node.values():
            _references(value, found)
    elif isinstance(node, list):
        for value in node:
            _references(value, found)
    return found


def _expect(condition, message):
    if not condition:
        raise ValueError(f"LinkML model and specs/016 major rules disagree: {message}")


def _check(node, key, value, where):
    _expect(node.get(key) == value, f"{where}: {key} is {node.get(key)!r}, expected {value!r}")


def _check_ref(definitions, node, expected, where):
    """``node`` refers to ``expected`` or to a profile subclass of it: a definition
    with every property and required slot of ``expected``, and a pattern wherever
    ``expected`` has one (a profile may replace a pattern with its own, never drop
    one). Whether a replacement pattern really narrows the base pattern is not
    decided here (regular languages are not compared); the profile's own fixtures
    and conformance cases test that."""
    name = node.get("$ref", "").rsplit("/", 1)[-1]
    if name == expected:
        return
    base, found = definitions[expected], definitions.get(name, {})
    _expect(name not in REPLACED_CORE_OBJECTS and found
            and set(base.get("required", [])) <= set(found.get("required", []))
            and all(slot in found.get("properties", {})
                    and ("pattern" not in value or "pattern" in found["properties"][slot])
                    for slot, value in base.get("properties", {}).items()),
            f"{where}: $ref is {node.get('$ref')!r}, expected #/$defs/{expected} or a "
            "profile subclass of it")


def apply_major_rules(generated, header_type, *root_names):
    """Complete and check the constraints of the specs/016 majors (#330 items 3 to 8)
    on a generated FHR 3.0, FHP 2.0 or FHGFF3 2.0 schema and on any profile subclass
    root (see the comment above)."""
    _non_blank_lengths(generated)
    definitions = generated["$defs"]
    for node in _nodes(generated, root_names):
        properties = node.get("properties", {})
        if SUBJECT[header_type] not in properties:
            continue
        for name in (SUBJECT[header_type], "version"):
            for key, value in NON_BLANK.items():
                _check(properties[name], key, value, name)
        for name in ("metadataAuthor", "assemblyAuthor"):
            if name in properties:
                _check(properties[name], "minItems", 1, name)
                _check_ref(definitions, properties[name]["items"], "NamedAuthor", name)
        for name in ROOT_STRING_LISTS[header_type]:
            for key, value in NON_BLANK.items():
                _check(properties[name]["items"], key, value, name)
        identifier = properties["identifier"]["items"].get("pattern", "")
        # A profile may narrow the pattern; any narrowing must still reject blanks.
        _expect(identifier == IDENTIFIER_PATTERN or (
            identifier and not any(re.search(identifier.replace("$", "\\Z"), probe)
                                   for probe in ("x: ", "x:\u3000", "x:"))),
                f"identifier: items pattern is {identifier!r}, expected {IDENTIFIER_PATTERN!r}")
        if "assemblySoftware" in properties:
            legacy = next(option for option in properties["assemblySoftware"]["anyOf"]
                          if option.get("type") == "string")
            for key, value in NON_BLANK.items():
                _check(legacy, key, value, "assemblySoftware (string form)")
        for name in ROOT_LINKS[header_type]:
            _check(properties[name], "pattern", LINK_PATTERN, name)
            _add_description(properties[name], LINK_DESCRIPTION)
        _check(properties["relatedLink"]["items"], "pattern", LINK_PATTERN, "relatedLink")
        _add_description(properties["relatedLink"], LINK_DESCRIPTION)
        _check(properties["checksum"], "pattern", CANONICAL_CHECKSUM_PATTERN, "checksum")
        if "scholarlyArticle" in properties:
            _check(properties["scholarlyArticle"], "pattern", DOI_PATTERN, "scholarlyArticle")
        _check_ref(definitions, properties["taxon"], "IdentifiedTaxon", "taxon")
        _check_ref(definitions, properties["accessionID"], "LinkedAccessionID", "accessionID")
        if "derivedFrom" in properties:
            _check_ref(definitions, properties["derivedFrom"]["items"],
                       "CanonicalDerivedFrom", "derivedFrom")
    taxon = definitions["IdentifiedTaxon"]
    _check(taxon, "required", ["uri"], "IdentifiedTaxon")
    _check(taxon["properties"]["uri"], "pattern", TAXON_URI_PATTERN, "taxon.uri")
    for key, value in NON_BLANK.items():
        _check(taxon["properties"]["name"], key, value, "taxon.name")
    taxon["properties"]["uri"]["description"] = TAXON_URI_DESCRIPTION
    for name in NAMED_OBJECTS:
        if name in definitions:
            _expect("name" in definitions[name].get("required", []), f"{name}.name required")
            for key, value in NON_BLANK.items():
                _check(definitions[name]["properties"]["name"], key, value, f"{name}.name")
            options = definitions[name]["properties"].get("commandLineOption")
            if options:
                for key, value in NON_BLANK.items():
                    _check(options["items"], key, value, f"{name}.commandLineOption")
    author = definitions["NamedAuthor"]
    _check(author["properties"]["uri"], "pattern", AGENT_URI_PATTERN, "author uri")
    author["properties"]["uri"]["description"] = (
        "ORCID iD of a person or ROR identifier of an organization; with nameType "
        "Personal only an ORCID iD, with Organizational only a ROR identifier")
    author["allOf"] = copy.deepcopy(AUTHOR_RULES)
    for name, slot in NESTED_LINKS:
        if name in definitions:
            _check(definitions[name]["properties"][slot], "pattern", LINK_PATTERN,
                   f"{name}.{slot}")
            _add_description(definitions[name]["properties"][slot], LINK_DESCRIPTION)
    for name, slot in (("GenomeReference", "accession"), ("FeatureCount", "featureType")):
        if name in definitions:
            _check(definitions[name]["properties"][slot], "pattern", NON_BLANK_TOKEN_PATTERN,
                   f"{name}.{slot}")
    if "CanonicalDerivedFrom" in definitions:
        _check(definitions["CanonicalDerivedFrom"]["properties"]["checksum"], "pattern",
               CANONICAL_CHECKSUM_PATTERN, "derivedFrom checksum")
    # The core objects the subclasses replace are no longer referenced; leave them out
    # so that no unconstrained copy is published beside the constrained one.
    removed = True
    while removed:
        used = _references(generated, set())
        removed = [name for name in REPLACED_CORE_OBJECTS
                   if name in definitions and name not in used]
        for name in removed:
            del definitions[name]
    _no_trailing_line_feed(generated)
    return generated


def apply_fhr_rules(generated, *root_names):
    """LinkML emits a scalar type beside a heterogeneous union. Retain the union.

    Also adds the extension-field rules (R15) and the specs/016 major rules to each
    root."""
    for node in _nodes(generated, root_names):
        properties = node.get("properties", {})
        if "assemblySoftware" in properties:
            properties["assemblySoftware"].pop("type", None)
    apply_major_rules(generated, "FHR", *root_names)
    return apply_extension_rules(generated, "FHR", *root_names)


def apply_fhgff3_rules(generated, *root_names):
    """Add the genome-link rule, the specs/016 major rules and the extension-field
    rules (R15) to the FHGFF3 root and any profile subclass root, and the #170
    lineage gate."""
    definitions = generated.setdefault("$defs", {})
    for name, definition in GENOME_LINK_DEFINITIONS.items():
        definitions[name] = copy.deepcopy(definition)
    for node in _nodes(generated, root_names):
        node.update(copy.deepcopy(GENOME_LINK_RULE))
    apply_major_rules(generated, "FHGFF3", *root_names)
    apply_extension_rules(generated, "FHGFF3", *root_names)
    return apply_lineage_rules(generated, *root_names)


def apply_fhp_rules(generated, *root_names):
    """Add the specs/016 major rules, the extension-field rules (R15) and the #170
    lineage gate to the FHP root and any profile subclass root."""
    apply_major_rules(generated, "FHP", *root_names)
    apply_extension_rules(generated, "FHP", *root_names)
    return apply_lineage_rules(generated, *root_names)


def generate_from(schema_path, legacy_open=True):
    """Generate JSON Schema for any LinkML schema that imports schemas/core.yaml.

    ``legacy_open`` is kept for compatibility with main, where FHR leaves some
    core objects open. From v0.4 every object is closed for every header type,
    so it has no effect here.
    """
    view = SchemaView(str(schema_path))
    generated = json.loads(
        JsonSchemaGenerator(
            view.schema,
            include_null=False,
            not_closed=False,
        ).serialize()
    )
    return apply_common_rules(generated)


def generate():
    generated = generate_from(ROOT / "fhr_linkml.yml")
    return apply_fhr_rules(generated, "FHR")


def _generate_type(linkml, name, published):
    """A new header type's published schema (specs/006 contracts/fhp-schema.md 1-4)."""
    generated = generate_from(ROOT / linkml, legacy_open=False)
    # A new contract has a stable versioned identity (#246, references/README.md):
    # the w3id URL of the release that publishes it, as FHT 1.0 has.
    version = generated["properties"]["schemaVersion"]
    stated = (version.get("enum") or [version.get("const")])[-1]
    generated["$id"] = (f"https://w3id.org/fair-bioheaders/{name.lower()}/"
                        f"{first_release(name, stated)}")
    generated["title"] = name
    # Generator annotations vary with the installed LinkML runtime, not with the
    # model; leave them out so the schema is reproducible.
    for key in ("metamodel_version", "version"):
        generated.pop(key, None)
    # Each header type versions its schema; enum lets later versions be listed.
    for node in (generated, generated["$defs"][name]):
        version = node["properties"]["schemaVersion"]
        if "const" in version:  # generate_from already converts it from v0.4
            version["enum"] = [version.pop("const")]
    return generated


def generate_fhp():
    """The published FHP schema (specs/006-protein-header contracts/fhp-schema.md)."""
    return apply_fhp_rules(_generate_type("fhp_linkml.yml", "FHP", "fhp.json"), "FHP")


def generate_fhgff3():
    """The published FHGFF3 schema (specs/007-gff3-header contracts/fhgff3-schema.md).

    LinkML cannot say "derivedFrom contains an item with these values", so the
    genome-link rule (research D-03) is added here: a genomeReference or an
    annotates link to an FHR genome is required, at most one derivedFrom item
    annotates, and an annotates item must name an FHR parent.
    """
    generated = _generate_type("fhgff3_linkml.yml", "FHGFF3", "fhgff3.json")
    return apply_fhgff3_rules(generated, "FHGFF3")


def generate_fht():
    """Generate the proposed shared publication contract using accepted FHT rules.

    The frozen owning generator supplies FHT postprocessing (including canonical
    parent encodings); the shared candidate model changes selector annotations
    only. The candidate check compares every other validation constraint with
    the immutable owning contract, so no import/model drift is accepted silently.
    """
    import importlib.util
    source = ROOT / 'drafts/fht/upstream/json-schema-generator.py'
    spec = importlib.util.spec_from_file_location('accepted_fht_generator', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = ROOT
    module.SCHEMA_ID = 'https://w3id.org/fair-bioheaders/fht/v0.7.0'
    return module.generate()


GENERATORS = {"fhr": generate, "fhp": generate_fhp, "fhgff3": generate_fhgff3, "fht": generate_fht}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--type", choices=sorted(GENERATORS), default="fhr",
                        help="header type to generate (default: fhr)")
    parser.add_argument("--output", type=Path,
                        help="output file (default: TYPE_linkml.json)")
    args = parser.parse_args()
    if args.output is None:
        args.output = ROOT / f"{args.type}_linkml.json"
    schema = GENERATORS[args.type]()
    args.output.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {args.output}")


if __name__ == "__main__":
    main()
