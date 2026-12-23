# Feature Specification: Next major contracts (FHR 3.0, FHP 2.0, FHGFF3 2.0)

**Feature Branch**: `016-next-major-contracts`

**Created**: 2026-12-20

**Status**: Draft (specification side only)

**Input**: Tracking issue [#330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330),
items 1 to 10: release FHR 3.0, FHP 2.0 and FHGFF3 2.0 together as specification v1.0.0; FHT
stays 1.0. Item 11 (`bioheaders migrate`) is toolkit work and out of scope. The FHGM carrier
question on #330 is open and FHGM does not change here.

## User scenarios and testing

### User story 1: a producer writes a 3.0 record that says what it describes (P1)

A producer writes an FHR 3.0 (FHP 2.0, FHGFF3 2.0) header. The schema rejects blank required
values, a missing or unrecognised taxonomy identifier, an ORCID iD on an organisation, a link
with an unsafe scheme, a noncanonical checksum and a `schema` value that is not a
FAIR-bioHeaders URL for the type.

**Independent test**: validate a minimal 3.0 record with `jsonschema` and `FormatChecker`
against `fhr.json`; each single-field change listed in the acceptance scenarios fails.

**Acceptance scenarios**:

1. **Given** a valid FHR 3.0 record, **when** `genome`, `version` or an author `name` is empty
   or only whitespace (in either Python's or ECMA-262's sense), **then** the record is invalid.
2. **Given** a valid record, **when** `taxon.uri` is missing, uses a form not on the fixed list,
   or has a leading zero, **then** the record is invalid; each accepted form is valid.
3. **Given** an author with `nameType: Organizational`, **when** its `uri` is an ORCID iD,
   **then** the record is invalid; a ROR identifier is valid. With `Personal`, only ORCID.
4. **Given** a `format: uri` field, **when** its value is `javascript:…`, `file:…`, `http:///x`
   or contains a bidirectional formatting character, **then** the record is invalid.
5. **Given** a checksum whose character before `=` is not one of `AEIMQUYcgkosw048`, **then**
   the record is invalid.
6. **Given** an FHR 3.0 record whose `schema` is not a FAIR-bioHeaders FHR URL, **then** it is
   invalid.

### User story 2: existing 2.x and 1.x records keep their outcome (P1)

Records written for FHR 2.x, FHP 1.x and FHGFF3 1.x keep the outcome they had, including
records that cite the raw-main URL, which from v1.0.0 names the new major.

**Independent test**: every released conformance vector keeps its id and outcome; the
standard-library conformance checker passes with the new schemas on `main`.

**Acceptance scenarios**:

1. **Given** a record citing raw-main (or, for FHR, any other value under V5) that states
   FHR `"2.0"`/`"2.1"` or FHP/FHGFF3 `"1.0"`–`"1.2"`, **then** it is read against v0.8.0, the
   last release of that major, with a deprecation warning (rule V8).
2. **Given** a 2.x FASTA record with a raw `>` or `@` on a header line, **then** it stays valid
   with a warning (R11).

### User story 3: rules that are not schema keywords follow the stated version (P2)

**Acceptance scenarios**:

1. **Given** an FHR 3.0 or FHP 2.0 FASTA file with a raw `>` or `@` on a header line,
   **then** the file is invalid (R11). GFA and GFF3 headers are not affected.
2. **Given** the same file stating FHR 2.1, **then** it is valid with a warning.

### Edge cases

- `schemaVersion` absent, not a string, or not a YAML string of the form `MAJOR.MINOR` (the number `3.0`,
  `"3"`): R11 stays a warning (no readable stated new major); the schema reports the version.
- An ordinary `;` comment line with `>` or `@` before the first record: never an R11 error.
- A record citing a v1.0.0 URL but stating `"2.1"`: the v1.0.0 schema rejects it (V2/V3);
  V8 does not apply to versioned URLs.
- Raw-main with a version no release carries (`"2.5"`, `"3.1"`): V8 does not apply; V1 reads
  the current schema, which rejects it.
- An ITIS `taxon.uri` in FHGFF3: the `##species` comparison has no NCBI taxid and is skipped.
- `nameType` absent: `uri` may be an ORCID iD or a ROR identifier.
- Extension fields (R15) are allowed from the first minor of each new major.

## Requirements

- **FR-001** (item 1): R11 makes a raw `>`/`@` on a FASTA header line (`;~`) an error for
  records that state FHR 3.0 or later, or FHP 2.0 or later, keyed on the type V1-V8 select and
  the `MAJOR.MINOR` version (a YAML string) compared numerically; a warning for earlier or unreadable
  versions; ordinary comments stay a recommendation.
- **FR-002** (item 2): SCHEMA-VERSIONS states how a rule is keyed to the stated
  `schemaVersion`, and that such a change is classified with that version's major.
- **FR-003** (item 3): required strings (`genome`/`proteome`/`annotation`, `version`), author
  `name`, the `name` of software and source objects, `taxon.name` when present, every string
  list item (`identifier` after its prefix) and the legacy FHR `assemblySoftware` string
  (ruling R-c) have `minLength: 1` and the FHT 1.0 non-blank pattern; `metadataAuthor` and `assemblyAuthor` have
  `minItems: 1`; author `name` is required.
- **FR-004** (item 4): `taxon.uri` is required and matches one of six fixed URL forms (five
  NCBI Taxonomy, including the https OBO PURL and the NCBI Datasets URL with its trailing slash,
  and one ITIS; ruling R-a), numbers from 1 without a leading zero.
- **FR-005** (item 5): every `format: uri` field outside `taxon.uri` and author `uri` has the
  R14 link-scheme pattern: printable ASCII only (ruling R-b) and a first character after `//` other than `/ ? # : @ . -` (not a host parse).
- **FR-006** (item 6): author `uri` is an ORCID iD or a ROR identifier; `Personal` → ORCID
  only, `Organizational` → ROR only.
- **FR-007** (item 7): FHR's `schema` has the FAIR-bioHeaders FHR URL pattern, as FHP's and
  FHGFF3's already have.
- **FR-008** (item 8): root and `derivedFrom` checksums have the canonical base64 pattern.
- **FR-009** (item 9): rule V8, for FHR, FHP and FHGFF3 raw-main and for FHR V5 values.
- **FR-010** (item 10): schema descriptions use the R16 wording; the three contracts carry a
  versioned w3id `$id`.
- **FR-011**: `schemas/versions.json` gains the v1.0.0 row (FHT `"1.0"`) under the pre-release
  exception; `authoringRelease` stays v0.6.0.
- **FR-012**: a migration note (`docs/SCHEMA-CHANGES-v1.0.md`).
- **FR-013**: valid and invalid conformance vectors per new constraint and per type; no
  released vector or file changes bytes or outcome.

## Clarifications

Resolved from the #330 decisions (2026-12-20):

- Non-empty means non-blank (FHT 1.0 class), not only `minLength: 1`.
- `taxon.uri` forms are a short fixed list including the OBO `NCBITaxon_` PURL; see
  research R-03 for the list and the forms left out.
- Raw-main compatibility for the earlier majors is a new rule (V8), like V6.
- FHT stays 1.0; FHGM does not change (carrier question open on #330).

Decided in this specification, for review (listed as open questions in the PR):

- V8 also covers FHR V5 values (research R-06).
- An author without `nameType` may carry either identifier (research R-04).
- Taxon numbers without a leading zero; the OBO PURL in its canonical `http` form only;
  the NCBI Taxonomy browser URL is on the list (research R-03).
- Optional values other than `taxon.name` are not constrained (research R-02).

## Success criteria

- `check_linkml.py`, the drift checks, `check_pattern_census.py`, `make_jsonld.py --check`,
  `make_cedar.py --check`, `validate_examples.py` (three types) and the unit tests pass.
- `check_conformance.py` passes; every released vector id keeps its outcome.
- The toolkit conformance job passes with the pinned 0.12.0 and the recorded known gaps.
