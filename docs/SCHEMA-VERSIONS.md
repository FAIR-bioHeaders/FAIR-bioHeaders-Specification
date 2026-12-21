# Schema versions and schema selection

Every FAIR-bioHeaders header names the schema it follows in `schema` and the version of that
schema's contract in `schemaVersion`. This page says what the version means, which releases carry
which versions, and how a reader chooses the schema to validate a file against. The toolkit, the
gff3-validator header checks and the website follow it. The design is in
[specs/012-schema-versioning](../specs/012-schema-versioning/spec.md) (maintainer decision on
[#44](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/44), 2026-10-14).

Released contracts retain their exact legacy `$id` bytes. An identifier is a
namespace identity, not an instruction to retrieve today's raw-main file.
Authoritative retrieval uses the named release tag, its dereferenced commit and
the artifact digest. The [reference policy and audit](../references/README.md)
records the five reference classes, immutable legacy-identity ledger and future
publication preflight. This does not exempt `$id` from ordinary drift checks or
change the selection rules below.

Known gaps between this normative text and what the current schemas can express, with
their status, target release and decisions, are tracked in
[SCHEMA-GAP-AUDIT.md](SCHEMA-GAP-AUDIT.md).

## Three different versions

| Value | Example | What it versions |
| --- | --- | --- |
| `schemaVersion` | `"2.0"` | The metadata contract of one header type (this page) |
| Release tag | `v0.4.0` | A release of this repository; it can carry several header types |
| `version` | `1.2.0` | The assembly, protein set or annotation the header describes |

A release tag alone never changes `schemaVersion`, and neither ever changes the described data's
`version`.

## schemaVersion

`schemaVersion` is a string `"MAJOR.MINOR"`: two non-negative integers without leading zeros
(`^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$`). Each header type has its own version.

- **Major** (`2.0` → `3.0`): some file that was valid becomes invalid, or a valid value changes
  meaning. Examples: a new required field, a removed field, a tighter pattern, range or enum, a
  closed object, a changed type.
- **Minor** (`2.0` → `2.1`): every valid file stays valid with the same meaning, and something
  new is allowed. Examples: a new optional field, a relaxed constraint.
- **No change**: descriptions, examples, documentation and generated files that change no
  validation outcome.

The schema of version M.N accepts `schemaVersion` values `"M.0"` to `"M.N"`. A record that states
an earlier minor is held to that minor: what a later minor allows is invalid in it. For example,
the FHR 2.1 schema accepts `schemaVersion: '2.0'`, but extension fields
([FORMAT.md](FORMAT.md) R15), added in 2.1, are invalid in a record that states `'2.0'`, exactly
as under the 2.0 schema; likewise the FHP and FHGFF3 1.2 schemas accept `schemaVersion: '1.1'`,
but a dotted BUSCO dataset version (#170), added in 1.2, is invalid in a record that states
`'1.0'` or `'1.1'`. A record that uses a feature states the minor that added it, or a later
one.

### Format and reading rules

`schemaVersion` versions the JSON Schema contract only. The rules for reading and writing
headers and other forms ([FORMAT.md](FORMAT.md) R1 to R16 and the container rule,
[MICRODATA.md](MICRODATA.md) M1 to M5, [JSONLD.md](JSONLD.md) J1 to J9,
[FHP.md](FHP.md) P1 and P2, [FHGFF3.md](FHGFF3.md) G1 to G3, and V1 to V8 below) are versioned
by the release that publishes them, and a change to them never changes a `schemaVersion`.
Releases so far have classified such changes like this:

- **Patch release** (`v0.4.0` → `v0.4.1`): the schemas are byte-for-byte unchanged, and the rules
  are made exact, or are closed where a reading was ambiguous or unsafe, even when that makes a
  file invalid that some reader accepted. The precedents are v0.4.1, which defined the checksum
  line exactly (R4, R5), added R12 and stated the container rule, and v0.4.2, which limited JSON-LD
  to the FHR context (J3), so that a document compacted with a schema.org `@vocab` that its
  vectors had treated as valid became invalid. Such a release names every file that changes
  outcome, and its conformance vectors retire the affected ids rather than reuse them
  ([conformance/README.md](../conformance/README.md)).
- **Clarification**: text that states what the rules already require, or settles a case the text
  left open in the direction the rest of the rules imply, for example that `@direction` is
  invalid like `@language` (J5) or that microdata `itemref` is not followed (M1). It changes no
  outcome the rules defined, ships in the next release of either kind, and comes with vectors.
- **Minor or major release**: a rule change that comes with a schema change follows the schema
  change's class above.

**Rules keyed to the stated version.** A format rule may depend on the `schemaVersion` a record
states rather than on the release a reader implements. Such a rule names the first version of
each type it applies to, and it applies to a record that states that version or a later one of
the same type; a record that states an earlier version, or no version a reader can read, keeps
the earlier rule. The change is classified with that version: it can make only records that state
the new version invalid, so it ships with the major (or minor) that introduces that version and
never as a patch. The first such rule is R11 from v1.0.0 ([FORMAT.md](FORMAT.md)): a raw `>` or
`@` on a FASTA header line is an error in a record that states FHR `3.0` or later or FHP `2.0` or
later, and remains a warning in a record that states an earlier version. It is keyed on the
header type rules V1 to V8 select and on the root `schemaVersion` read as a YAML string of the
form `MAJOR.MINOR`, compared numerically (major, then minor); a version that cannot be read that way (the
number `3.0`, the string `"3"`) leaves R11 a warning. It applies to `;~` header lines only, never
to ordinary `;` comments, and counts every `>` or `@` on such a line, YAML syntax (a folded
`>-` block) and YAML comments included. Extension fields (R15)
are keyed the same way within each major, as the minor rule above describes.

In YAML headers write the version quoted: `schemaVersion: '2.0'`. Unquoted, `2.0` is the number
2.0 and fails. The toolkit quotes it when it writes YAML.

## Values the schema does not check

The schemas are the validation contract, but their keywords do not implement the
complete reader contract. The requirements below remain normative; link-scheme
advice is reported as a warning as described separately.

### Select the cited contract before validating

A generic JSON Schema validator given a particular schema does not itself
implement V1–V4 selection. A conforming reader first selects the contract from
the record's `schema` citation, then validates against those selected bytes;
it does not validate every citation against today's schema. For example, an FHP
or FHGFF3 record citing v0.4.0 and stating `schemaVersion: '1.2'` fails the
selected older contract, even though a generic validator supplied v0.6.0 bytes
may accept it. An unknown release, or a release without that header type,
produces `unsupported-version`; it is never silently substituted with main.
The complete V1–V8 rules below, including the explicit V7 draft boundary and the
V8 earlier-major rule, apply.

### Check canonical checksum encodings outside schema validation

R4's canonical standard padded base64 rule applies to every standard checksum
field: the root `checksum` in metadata-only JSON/YAML as well as carrier files,
and each typed `derivedFrom[].checksum`. The final payload character before `=`
must be one of `AEIMQUYcgkosw048`; decoding to 32 bytes and re-encoding must
reproduce the exact original text. A value ending in `B=` can decode to the same
bytes as one ending in `A=` but is noncanonical and invalid.

Schema patterns released before v1.0.0 do not enforce those unused bits. From FHR `3.0`, FHP
`2.0` and FHGFF3 `2.0` (v1.0.0) the schemas do, for the root `checksum` and every
`derivedFrom[].checksum`, with the pattern `^[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$`; for records
that state an earlier version the runtime check below remains the only check. Conforming readers
therefore apply R4 in runtime validation even when no file bytes or parent file
are available. This checks encoding, not the identity of an unavailable parent;
file verification and parent-link comparison remain separate operations.
Arbitrary extension data does not become a standard checksum field merely by
using the word `checksum`. Frozen schema patterns and URL/version constraints
are not tightened by this clarification; amendments to those schema bytes
require their own classified contract cycle.

### Classification of the November 2026 reader-policy decisions

The [D8–D10 decision](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/211#issuecomment-7017854934)
retains R16 as a non-retroactive producer-methodology clarification for the
guidance-only v0.6.1 vehicle. V1–V4 selection and R4 canonical encoding are
clarifications of existing reader obligations. Refusing YAML directives and
document-start markers, rejecting trailing non-gzip garbage, permitting trailing
NUL padding and requiring FHCRC verification are **newly selected format
policy**, closing previously undecided cases under R12/R1. They belong to the
format patch-publication process above, with immutable new case IDs; they are
not retroactively claimed as outcomes defined by earlier releases. Source
guidance and case delivery do not establish runtime implementation or authorize
release publication. The [reader-policy corpus](../conformance/reader-policy/README.md)
records the exact expectations and consumer handoff.

### Required values are non-empty

`required` makes a key present; it does not give the key a value. A record with `genome: ""`,
`version: ""`, `taxon: {}`, `metadataAuthor: []` or `assemblyAuthor: [{}]` still passes
`fhr.json` 2.0, and the same emptiness passes the equivalent fields of `fhp.json` and
`fhgff3.json`. Such a record does not describe the data. Required values must be non-empty:

- `genome`, `version`, `proteome` and `annotation` are non-empty strings;
- `taxon` has a non-empty `name` or `uri`;
- `metadataAuthor` and, where the type has it, `assemblyAuthor` are non-empty lists, and every
  author has a non-empty `name`.

Starting from `examples/minimal.fhr.json` and emptying the applicable fields for each type at
once still validates with jsonschema 4.x and `bioheaders validate` 0.8.0 and later. Such a record
is schema-valid under FHR 2.x and FHP and FHGFF3 1.x but not conforming: validators should warn
and must not report it as invalid under those versions.

FHR `3.0`, FHP `2.0` and FHGFF3 `2.0` (v1.0.0,
[#330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330)) enforce
these requirements in the schema. The required strings, an author's `name`, the `name` of an
assembly software, software or source object, and `taxon.name` when present are non-blank:
`minLength: 1` and the FHT 1.0 pattern, which requires one character outside the whitespace that
Python and ECMA-262 regular expressions both treat as space. The same holds for every item of a
list of strings (`genomeSynonym`, `instrument`, `commandLineOption`) and for the legacy string
form of FHR `assemblySoftware`. `metadataAuthor` and
`assemblyAuthor` have `minItems: 1`, every author has a required `name`, and `taxon.uri` is
required in one of the NCBI Taxonomy or ITIS forms listed in
[SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md) (decided in
[#189](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/189); see
[SCHEMA-GAP-AUDIT.md](SCHEMA-GAP-AUDIT.md#gap-1-taxon-identifier-decided-189)). They are a major
change because they invalidate records that are valid under the earlier versions.

### `format` is asserted

The schemas use JSON Schema draft 2020-12, where `format` is an annotation: a validator that
does not opt in ignores it. A conforming validator must assert every `format` the schemas
declare (currently `date` and `uri`): `date` on `dateCreated`, and `uri` on every URI or URL
field, including `relatedLink` items, `taxon.uri`, author, accession and software `uri`/`url`
values, `assemblyProtocol`, `predictionProtocol`, `annotationProtocol`, and FHP/FHGFF3
`source[].url`.
`dateCreated: "2022-13-45"` and `relatedLink: ["not a URI"]` are invalid even though a bare
`Draft202012Validator` accepts them; `bioheaders validate` and this repository's scripts pass a
`FormatChecker` and reject them. A validator that cannot assert `format` must report that
limitation instead of calling the record valid.

Numbers are covered by rule R13 in [FORMAT.md](FORMAT.md): NaN, infinities and floating-point
values that overflow are invalid; integers of any length are valid (R13).

### Link schemes

`format: uri` accepts any URI scheme, including `javascript:`, `data:` and `file:`. Rule R14 in
[FORMAT.md](FORMAT.md) says these values should use `http` or `https` (with `ftp`, `urn:`,
`doi:` and `info:` also accepted). Validators warn about any other scheme, and the JSON-LD
writers refuse to write it as a link, but such a record stays valid under FHR 2.0 and 2.1 and
FHP and FHGFF3 1.0, 1.1 and 1.2.

From FHR `3.0`, FHP `2.0` and FHGFF3 `2.0` a `pattern` on every link field enforces R14: the
value is printable ASCII only (`!` to `~`; any other character is written percent-encoded, as
RFC 3986 requires, or a host in its punycode form), so it contains no whitespace, control,
bidirectional formatting or other invisible character; it starts with `http://`, `https://` or
`ftp://` (scheme letters in any case) followed by a character that is not `/`, `?`, `#`, `:`,
`@`, `.` or `-`, or with `urn:`, `doi:` or `info:` followed by at least one character.
`http://éx.org/` is therefore invalid in the new majors and `http://xn--x-9ia.org/` valid; the
first-character rule rejects `http://?q` and `http://:80/`. It is not a host parse:
`http://user@/p`, `http://x@`, `http://%` and `doi://x` still match. Records that state FHR 2.x
or FHP and FHGFF3 1.x keep the earlier warning definition (FORMAT.md R14). `taxon.uri` and author `uri` have
their own, narrower patterns. The pattern rejects records valid under the earlier versions,
so it belongs to the new majors only; records that state an earlier version keep the warning.

### `schema`, author identifiers and descriptions in the new majors

FHR `3.0` constrains `schema` to a FAIR-bioHeaders FHR URL, as FHP and FHGFF3 already constrain
theirs: a value outside it, which V5 reads as FHR, is invalid under FHR `3.0` (V8 still reads a
V5 value that states FHR `2.x` against v0.8.0). An author `uri` is an ORCID iD
(`https://orcid.org/` and four groups of four characters) or a ROR identifier
(`https://ror.org/` and nine characters); an author with `nameType: Personal` may carry only an
ORCID iD and one with `nameType: Organizational` only a ROR identifier. These checks are
syntactic: the schemas check neither ORCID or ROR check digits nor that the identifier exists. Schema descriptions follow
the R16 wording ([FORMAT.md](FORMAT.md)), and each contract's `$id` is its versioned w3id URL,
for example `https://w3id.org/fair-bioheaders/fhr/v1.0.0`; the bytes of earlier releases keep
their legacy `$id`. The URL names the first release that carries the contract's
`schemaVersion`: a later release that repeats the contract, or a patch that edits it without a
new `schemaVersion`, keeps that first-release `$id`. A `pattern` is the normative check of a
value; `format` (`uri`, `date`) is asserted as well (see [`format` is asserted](#format-is-asserted)),
but JSON Schema leaves `format` assertion optional, so no new-major rule depends on it. The full list, with migration steps, is in
[SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md).

## Versions by release

The machine-readable form is [`schemas/versions.json`](../schemas/versions.json).

| Release | FHR | FHP | FHGFF3 | FHT |
| --- | --- | --- | --- | --- |
| v0.3.0, v0.3.1 | `1` (a number) | – | – | – |
| v0.4.0, v0.4.1, v0.4.2 | `"2.0"` | `"1.0"` | `"1.0"` | – |
| v0.5.0 | `"2.1"` | `"1.1"` | `"1.1"` | – |
| v0.6.0, v0.6.1 | `"2.1"` | `"1.2"` | `"1.2"` | – |
| v0.7.0, v0.8.0 | `"2.1"` | `"1.2"` | `"1.2"` | `"1.0"` |
| v1.0.0 (prepared, not tagged) | `"3.0"` | `"2.0"` | `"2.0"` | `"1.0"` |

v0.4.1 and v0.4.2 changed only format rules (docs/FORMAT.md, docs/JSONLD.md and schema
selection), not the schemas, so their schemas are the v0.4.0 ones; `current` in
`versions.json` stayed `v0.4.0` and the examples cited v0.4.0 until v0.5.0.

v0.5.0 adds extension fields ([FORMAT.md](FORMAT.md) R15): top-level keys that start with `x-`.
That is a minor change for each type (FHR 2.1, FHP 1.1, FHGFF3 1.1): every record valid under
2.0 or 1.0 stays valid with the same meaning, and the new schemas reject extension fields in a
record that states `'2.0'` or `'1.0'`. A record that cites a v0.4.x schema URL is checked against
the v0.4.x schema (V2, V3), where an `x-` key is an unknown key, so files with extension fields
cite v0.5.0 or later and state the new version. Readers that predate v0.5.0 report such files as
an unsupported schema version (V4), or as invalid if they cite raw-main.

v0.6.0 adds dotted BUSCO dataset versions (#170): the shared `Completeness.lineageDataset`
pattern widens from `^[a-z0-9_]+_odb[0-9]+$` to `^[a-z0-9_]+_odb[0-9]+(\.[0-9]+)*$`, so dataset
ids documented by the BUSCO user guide, such as `enterobacterales_odb12.2`, are valid. That is a
minor change for FHP (`"1.2"`) and FHGFF3 (`"1.2"`) only; FHR (`"2.1"`) has no completeness slot
and is unchanged. Every record valid under 1.0 or 1.1 stays valid with the same meaning, and the
new schemas reject a dotted version in a record that states `'1.0'` or `'1.1'`. A record that
cites a v0.4.x or v0.5.0 schema URL is checked against that release's schema (V2, V3), where a
dotted version fails the old pattern, so files with dotted dataset versions cite v0.6.0 or later
and state the new version. Readers that predate v0.6.0 report such files as an unsupported schema
version (V4), or as invalid if they cite raw-main. v0.6.0 is tagged and released; the
pre-release exception below (`preRelease` in `schemas/versions.json`) is what let its schema
bytes sit on `main` while its tag did not yet exist.

v1.0.0 is a major change for FHR (`"3.0"`), FHP (`"2.0"`) and FHGFF3 (`"2.0"`); FHT stays
`"1.0"`. It enforces the requirements that earlier releases stated but could not check (non-blank
required values, non-empty named authors, a required `taxon.uri`, link schemes, canonical
checksums) and adds new ones (author identifiers by `nameType`, FHR's `schema` URL), as listed in
[SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md). A record that cites an earlier release's URL is
checked against that release's schema (V2, V3) and keeps its outcome. A record that cites
raw-main and states an earlier major is checked against the last release of that major (V8).
Readers that predate v1.0.0 report files that cite v1.0.0 as an unsupported schema version (V4),
and files that cite raw-main and state `"3.0"` or `"2.0"` as invalid. Extension fields (R15) are
allowed from the first minor of each new major, `"3.0"` and `"2.0"`, so the minor-gate on
`schemaVersion` that 2.1, 1.1 and 1.2 carried is not needed in the new schemas.

FHR 2.0 is a major version because the v0.4 tightening
([SCHEMA-CHANGES-v0.4.md](SCHEMA-CHANGES-v0.4.md)) rejects some values v0.3 accepted. The additive
v0.4 changes (author `nameType`, scaffold statistics) are part of 2.0. FHP and FHGFF3 are first
released in v0.4.0.

### Coordinating a documentation patch with readers

The v0.6.1 documentation patch repeats the v0.6.0 contract versions;
that does not make its citation interchangeable for a version-aware reader.
A reader that has not registered v0.6.1 reports its citation as unsupported (V4),
even when the contract bytes would be identical. Before examples or usage
instructions recommend v0.6.1 URLs, publish and verify a toolkit release that
registers v0.6.1 and bundles the corresponding immutable contract bytes. Check
its installed artifact against that release and run conformance, then update
consumer pins and example/documentation citations. Until then, keep using the
supported v0.6.0 citation. The v0.6.1 registry row repeats the v0.6.0 row exactly; preRelease is
cleared only in the commit that is tagged. `authoringRelease: v0.6.0` deliberately keeps CEDAR, examples and
usage guidance on the installed-reader authority; it is separate from the
specification release identity. Advance that authoring pin only after an
actual installed-package receipt. A registry entry alone is not publication
(FAIR-bioHeaders-Specification#244).

## Schema files on main

A schema change has its own release. The three schema files in the working tree are therefore
byte-identical to the copies at the release named by `current` in `schemas/versions.json`:
`fhr.json`, `fhp.json` and `fhgff3.json` equal `git show <current>:<file>`.
`tests/test_schema_versions.py` checks this. A missing tag is skipped only when
`schemas/versions.json` sets `preRelease` to the same tag as `current` (the documented
pre-release exception below). A missing tag without that marker fails, so a typo in `current`
cannot look like a shallow checkout; fetch tags with `git fetch --tags` in a shallow clone.
Setting `preRelease` while its tag already exists also fails, so the marker must be cleared
when the release is tagged. CI checks out full history and tags, so the byte comparison runs
there. If the tag exists but a schema file is missing from it, the check fails: an incomplete
release is not an exception.

The exception is a deliberate, reviewed schema change that must be prepared before its release
tag exists. Record it in the pull request and the release tracker, set `current` and its
`releases` entry to the release being prepared, set `preRelease` to the same tag, and update
every example and `llms.txt` to the prepared release's URL and version (a
guidance-only patch may instead keep an explicit `authoringRelease` pin while
installed readers catch up): the example and
`llms.txt` tests follow the explicit authoring pin when present, otherwise
`current`, so they do not skip. The schema-byte check skips only for
that explicit marker until the tag exists. For publication, clear `preRelease` in the final
release-branch commit, tag that commit, and then run the release-identity check. The check
will fail between clearing the marker and creating the tag. Carry the cleared registry to
main. Do not edit a released file, delete the check or weaken it. Tags and released files are
immutable, and publishing a tag is a maintainer action; once the release reaches main, the
working tree and the tag agree again.

The prepared major v1.0.0 uses the exception with an explicit `authoringRelease` pin, because
no installed reader supports FHR `3.0`, FHP `2.0` or FHGFF3 `2.0` yet: the examples, CEDAR
templates and usage guidance keep citing the authoring release, and the schema files in the
working tree are the v1.0.0 contracts, not copies of a published release. The three
`prepared/` example directories (`examples/prepared/`, `examples/fhp/prepared/`,
`examples/fhgff3/prepared/`) cite v1.0.0 so that the working-tree contracts are exercised by
examples as well as by conformance vectors. The pin moves to v1.0.0, and the `prepared/`
examples join the others, once an installed toolkit release supports it.

## Choosing the schema

A reader looks only at the record's `schema` value. `<file>` is `fhr.json`, `fhp.json` or
`fhgff3.json` and gives the header type; `<type>` is `fhr`, `fhp` or `fhgff3`. Matching is exact.

Raw URLs may name the repository by its current name, `FAIR-bioHeaders-Specification`, or by
`FHR-Specification`, its name until #108. Both forms are recognised everywhere and mean the
same; existing files cite the old form, and it keeps serving the same files.

- [V1] `https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/main/<file>` selects
  the reader's **current** schema of that type: the copy of `main` the reader has. There is no
  fallback to an older release, except for FHR 1 records (V6) and records that state an earlier
  major (V8).
- [V2] `https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/vX.Y.Z/<file>` selects
  **release vX.Y.Z's** schema of that type.
- [V3] `https://w3id.org/fair-bioheaders/<type>/vX.Y.Z`, with or without a trailing slash, selects
  release vX.Y.Z's schema of that type, the same as V2.
- [V4] If the reader does not have that release, the release has no schema of that type, or a raw
  URL names any ref other than `main` or a release tag, the result is **unsupported-version**. The
  ref is everything between the repository name and `/<file>`, so a ref of several path segments,
  such as `refs/heads/main` or `refs/tags/v0.6.0`, is not `main` or a release tag either. The
  file is not checked against another schema. The message names the value and the releases the
  reader has, for example
  `FHR: unsupported schema version: https://w3id.org/fair-bioheaders/fhr/v0.0.0 (this tool has FHR
  schemas for main (v0.6.0), v0.3.0, v0.3.1, v0.4.0, v0.4.1, v0.4.2, v0.5.0, v0.6.0)`.
- [V5] Any other value, including the w3id path form `…/fhr/v0.4.0/fhr.json`, is **FHR**, checked
  against the current FHR schema. FHR's `schema` field has never been constrained; this keeps that
  behaviour.
- [V6] **FHR 1 compatibility.** A record whose `schema` is the raw-main `fhr.json` URL (V1, under
  either repository name) and whose `schemaVersion` is the number 1 is an **FHR 1** record. It is
  checked against release v0.3.1's FHR schema, the last FHR 1 contract, and the result is that
  schema's result. `1` and `1.0` are the same number (JSON, and YAML's `1` and `1.0`, give the
  number 1); the string `"1"`, a boolean and any other number are not 1, so V1 applies to them
  unchanged. The record is **deprecated, not invalid**: readers should warn and name the two
  fixes in [Migrating](#migrating-files-that-cite-raw-main-with-schemaversion-1), for example
  `FHR: warning: schemaVersion 1 via the raw-main schema URL is read as FHR 1 (v0.3.1); cite
  https://w3id.org/fair-bioheaders/fhr/v0.3.1 or move to schemaVersion "3.0"`, where the version
  named is the current schemaVersion of the reader's FHR schema (`"3.0"` in v1.0.0). V6 applies only
  to FHR: FHP and FHGFF3 were first released in v0.4.0 with `schemaVersion` `"1.0"`, so they have
  no earlier raw-main contract. For microdata without `data-fhr-type`, `schemaVersion` text that
  reads as the JSON number 1 counts as the number 1 (rule M3 then converts it with the v0.3.1
  schema, whose `schemaVersion` is a number).
- [V7] **Unreleased draft contracts (opt-in).** A reader may recognise a **draft** contract: a
  `<file>` outside V1's list, cited as the raw-main URL of the development repository that owns
  that type, `https://raw.githubusercontent.com/FAIR-bioHeaders/<repo>/main/<file>`. A type may
  already have a released schema file in V1; its published file remains governed by V1, while a
  later draft of that type is eligible only under a distinct `<file>` not in V1's list. The lane is
  never the default: it applies only where the user has explicitly chosen to read that
  repository's draft. Without that choice, V5 governs such a value and the outcome is exactly what
  it was before V7 existed. With it, the record is read against the draft at the revision the
  reader is built with, and the reader warns on every record it reads this way: the warning names
  the draft, the commit and the digest it is pinned to, and says the result is not a
  released-contract result, for example `<type>: warning: schema …/<repo>/main/<file> is an
  unreleased draft (commit <full sha>, sha256 <digest> of those bytes); read against that pinned
  draft, not a released schema`.

- [V8] **Earlier-major compatibility.** A record whose `schema` is the raw-main `<file>` URL (V1,
  under either repository name), or for FHR any string `schema` value V5 reads as FHR (a missing
  or non-string `schema` is invalid under every major, so V8 has nothing to add), and whose
  `schemaVersion`
  is a string `"M.N"` with M lower than the major of the reader's current schema of that type, is
  checked against that type's schema in the **highest-numbered release whose version of the type
  is M.K with K ≥ N** (releases marked `preRelease` are skipped), and the result is that schema's
  result. `"M.N"` is exactly two numbers joined by a dot, each `0` or without a leading zero:
  `"2.01"` and `"02.1"` are not covered. Today that is v0.8.0 for FHR `"2.0"` and `"2.1"` and for
  FHP and FHGFF3 `"1.0"`, `"1.1"` and `"1.2"`. A version that no release carries, such as `"2.5"`,
  is not covered: V1 or V5 applies unchanged, and the current schema rejects it. Nor are the FHR
  strings `"1.0"` and `"1"`: FHR 1 states the number 1 (V6), no release carries the string, and
  the current schema rejects them. V8 never applies to a versioned URL (V2, V3), to the number 1
  (V6) or to a draft (V7). The record is held to its stated minor: the schema of release M.K
  accepts every `"M.0"` to `"M.K"`, and the record is read as the version it states, not as M.K.
  The record is **deprecated, not invalid**: readers should warn, name the record's stated
  version together with the release whose contract it is read against, and name the two fixes in
  [Migrating](#migrating-to-fhr-30-fhp-20-and-fhgff3-20), for example `FHGFF3: warning:
  schemaVersion "1.0" via the raw-main schema URL is read as FHGFF3 1.0 (v0.8.0); cite
  https://w3id.org/fair-bioheaders/fhgff3/v0.8.0 or move to schemaVersion "2.0"`, and for a V5
  value `FHR: warning: schemaVersion "2.1" with schema 'https://example.org/my-profile.json' is
  read as FHR 2.1 (v0.8.0); cite https://w3id.org/fair-bioheaders/fhr/v0.8.0 or move to
  schemaVersion "3.0"`.

V6 exists because FHR 1 (releases up to v0.3.1) told writers to cite the raw-main URL with
`schemaVersion: 1`, and FHR 1 writers commonly wrote `1.0`. When raw-main moved to FHR 2.0 in
v0.4.0, V1 alone made every such file fail on its `schemaVersion`, even when it was valid FHR 1.
The record's own `schemaVersion` says which contract it was written for, and FHR 2.0 requires the
string `"2.0"`, so no record that FHR 2.0 accepts is read differently: V6 only turns a certain
failure into the FHR 1 result. v0.3.0 and v0.3.1 publish the same FHR schema; v0.3.1 is named
as the later release. A reader that predates V6 reports these files as invalid.

V8 exists for the same reason, one major later. Until v1.0.0, writers that cited the raw-main URL
were read against the current FHR 2.x, FHP 1.x or FHGFF3 1.x schema; when raw-main moves to FHR
3.0, FHP 2.0 and FHGFF3 2.0, V1 alone would make each such record fail on its `schemaVersion`.
FHR values that V5 reads as FHR were read against the current schema too, so V8 covers them the
same way. The new schemas accept only `"3.0"` and `"2.0"`, so no record that the current schema
accepts is read differently: V8 only turns a certain failure into the earlier major's result.
Selecting the last release that carries the stated minor, rather than a fixed one, keeps V8 exact
when a later 2.x or 1.x minor would exist; none is planned. A reader that predates V8 reports
these files as invalid once its current schema is the new major.

Readers use copies of the released schemas (tags are the source) and say which release their
current copy is; they do not fetch schemas at run time. Microdata keeps the raw-main `fhr.json`
URL as its `itemtype` (rule M1 identifies FHR items by it); the `schema` itemprop carries the
versioned URL.

V7 opens a lane beside V1 (#221, decision of 2026-11-13); it adds nothing to V1's list, and a draft
never takes a release form.
A w3id URL `https://w3id.org/fair-bioheaders/<type>/vX.Y.Z` or a raw tag URL naming a release for a
type that no release registers stays "any other value" under V5, as it is today, and a reader must
not read it as the draft: no release number is invented for a draft, and an unpublished type has
no row in `schemas/versions.json` to select. A reader that reports a near-miss schema URL, as
fair-bioheaders 0.10.0 does (Tools#125), keeps doing so for such a value: V7 changes neither that
warning nor the FHR result. Only the raw-main URL of the owning development repository is in the
lane.

A reader that implements the lane ships the draft bytes it recognises and pins them the way this
family pins a copied tree: the commit of the development repository and the SHA-256 of the exact
schema bytes, the pair `header/provenance.json` records for the FHGFF3 development copy and the
digest `scripts/make_cedar.py` writes into every template's provenance line. Selection runs against
the pinned bytes, never against `main` at run time, so a rewrite of a draft cannot move a reading
that claims to be current out of sight; when the bytes a reader holds no longer match the digest it
states, it says so instead of quietly choosing a newer draft.

Publication moves that file out of the lane. The release adds the type's `<file>` to V1 and its row
to `schemas/versions.json`; from then on its released bytes are governed by V1 to V4 and its
`schemaVersion` by the rules above. A later unreleased revision of that type can use V7 only under
a distinct `<file>` not in V1; V7 never reaches released bytes, and nothing published is rewritten:
V1 to V6 keep their text and their outcomes, and V7 is additive. Reading an unreleased draft through
the lane recognises a proposal, it does not adopt one: a record that cites a draft URL is
experimental, is not a conforming record of a released type, and stays in its own development
repository rather than in this one's examples or vectors.

Two drafts are in the lane today: the transcriptome contract drafted in
[FHT-Specification](https://github.com/FAIR-bioHeaders/FHT-Specification), whose conformance suite
cites `https://raw.githubusercontent.com/FAIR-bioHeaders/FHT-Specification/main/fht.json`, and the
gene-model records drafted in
[FHGM-Specification](https://github.com/FAIR-bioHeaders/FHGM-Specification) and described in
[FHGM.md](FHGM.md). The rule names neither: it describes the shape of the lane, and any type
repository holding a draft contract is covered the same way. FHGM is the general case worth
stating, because its records carry no `schema` field at all: they ride inside an FHGFF3 header as
extension fields ([FORMAT.md](FORMAT.md) R15), so the file is routed by its own FHGFF3 citation
under V1 to V3 and the lane selects only the contract and the validator that a tool applies to the
records. For a type whose records name no schema, V7 chooses what validates them; it never chooses
what they are.

So a tool cannot opt FHGM records in by matching a cited URL, as V7's first sentence describes for
a draft with its own `schema` value. The opt-in is the user's explicit choice to check the
`x-fhgm-models` value of an FHGFF3 header against the FHGM draft, for example a command-line
option or setting of a tool that ships the pinned FHGM draft. Without that choice, `x-fhgm-models`
is an ordinary extension field: the FHGFF3 header is validated against the FHGFF3 schema its
`schema` selects, extension values pass under R15, and the records are neither checked nor
reported as FHGM. With it, the header must first pass its own FHGFF3 schema (FHGFF3 1.1 or 1.2,
the bases the FHGM draft accepts); the tool then validates each item of `x-fhgm-models` against
the pinned FHGM draft and warns as V7 requires, naming the draft, its commit and digest. A failing
FHGM record is reported as an FHGM draft result: it does not make the FHGFF3 file invalid under
the released rules.

## Writing files

New files and examples cite the versioned URL of the release they target, preferably the w3id form:

```yaml
schema: https://w3id.org/fair-bioheaders/fhr/v0.6.0
schemaVersion: '2.1'
```

The raw-main URL stays the canonical "current schema" link in documentation. Tools keep a file's
`schema` value as written when they combine, strip or convert it.

Examples and usage guidance keep citing the `authoringRelease` in `schemas/versions.json` (v0.6.0)
until a toolkit release that registers v1.0.0 is published and verified (#244); a file written for
FHR `3.0`, FHP `2.0` or FHGFF3 `2.0` cites `https://w3id.org/fair-bioheaders/<type>/v1.0.0` once
v1.0.0 is tagged.

## Migrating files that cite raw-main with schemaVersion 1

Such a file is an FHR 1 file, read against v0.3.1 by rule V6 with a deprecation warning. It stays
valid while it is valid FHR 1, but raw-main is the current-schema link, so new and updated files
should cite a versioned URL. No tool rewrites it, because any change to the header changes the
checksum. To clear the warning, choose one:

- **Move to the current release**: set `schema` to
  `https://w3id.org/fair-bioheaders/fhr/v0.6.0` and `schemaVersion` to `'2.1'`, fix
  anything the v0.4 tightening rejects ([SCHEMA-CHANGES-v0.4.md](SCHEMA-CHANGES-v0.4.md)),
  and recompute the checksum. Citing `https://w3id.org/fair-bioheaders/fhr/v0.4.0` with
  `schemaVersion` `'2.0'` also clears the warning.
- **Pin v0.3.1**: set `schema` to `https://w3id.org/fair-bioheaders/fhr/v0.3.1`, keep
  `schemaVersion: 1`, and recompute the checksum.

With the toolkit and standard shell tools (checked with `bioheaders` 0.8.0 and later; a
header that cites v0.6.0 needs 0.11.0 or later, the first release that bundles it):

```bash
grep '^;~' legacy.fa | cut -c3- > metadata.yaml   # recover the YAML header (use '^#~' for GFA)
# edit schema and schemaVersion in metadata.yaml as above
bioheaders strip legacy.fa plain.fa               # output is positional, not -o
bioheaders combine metadata.yaml plain.fa -o genome.fhr.fa   # new checksum
```

With a toolkit that implements V6, `bioheaders convert legacy.fa metadata.yaml` can replace
the first step, since an FHR 1 header now validates. Older toolkits (before V6) reject such a
file with `1.0 is not of type 'string'`; with them, recover the header text with `grep`, edit
it, and recombine.

## Migrating to FHR 3.0, FHP 2.0 and FHGFF3 2.0

A file that states FHR `2.x`, FHP `1.x` or FHGFF3 `1.x` keeps its outcome: a versioned citation
selects its release (V2, V3), and a raw-main citation selects the last release of its major with a
deprecation warning (V8). To clear the warning, either cite the earlier release explicitly
(`https://w3id.org/fair-bioheaders/fhr/v0.8.0` with `'2.1'`, or the FHP/FHGFF3 URL with `'1.2'`),
or move to the new major: set `schema` to the v1.0.0 URL and `schemaVersion` to `'3.0'` (FHR) or
`'2.0'` (FHP, FHGFF3), make the changes listed in
[SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md), and recompute the checksum.

## Published FHT and native FHGM release metadata

Specification v0.7.0 published FHT `schemaVersion: '1.0'`, retaining FHR `'2.1'`,
FHP `'1.2'` and FHGFF3 `'1.2'`. Its immutable tag is
`623c79fe58edeb238a20fb6de518c62dd69b92bc` and actual version DOI is
`10.5281/zenodo.24385024`. Historical owning draft fixtures remain unchanged and
rule V7 remains a separate opt-in. Fixed alias enablement is pending external
w3id PR 7241; contract publication does not establish installed reader support.

The final **v0.8.0** metadata sets `current = v0.8.0` and `preRelease = null`.
Its header-version row repeats v0.7.0 exactly. Native FHGM model contract 0.1
is a separate resource under `model-contracts/fhgm/0.1/`; it adds no FHGM header
row and no in-record `schema` or `schemaVersion`. See
[FHGM publication procedure](FHGM-PUBLICATION.md). All four header schema
bytes and historical payloads remain unchanged. `authoringRelease` remains
v0.6.0 until an actual supporting toolkit release is available. No preparation
merge itself creates a tag, release, archive DOI, alias or default runtime support.

The prepared **v1.0.0** metadata sets `current = v1.0.0` and `preRelease = v1.0.0`; its row
carries FHR `"3.0"`, FHP `"2.0"`, FHGFF3 `"2.0"` and FHT `"1.0"` (the FHT bytes are unchanged).
`authoringRelease` stays v0.6.0. Native FHGM model contract 0.1 is unchanged: it names FHGFF3
`1.1` and `1.2` as the carriers it accepts, and whether FHGFF3 `2.0` becomes an accepted carrier
is an open question on
[#330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330).
