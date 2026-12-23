# FHR conformance vectors

These FASTA and GFA files show how FHR header lines are parsed and which bytes the
SHA-512/256 checksum covers, as defined in
[docs/FORMAT.md](../docs/FORMAT.md#checksum-decision-for-v03). The HTML files show
how FHR metadata is extracted from microdata, as defined in
[docs/MICRODATA.md](../docs/MICRODATA.md#reading-rules). The `.jsonld` files show
how FHR metadata is read from its JSON-LD form, as defined in
[docs/JSONLD.md](../docs/JSONLD.md#reading-rules). The `.fhp.fasta` files apply the
same header and checksum rules to protein FASTA with the draft FHP header
([docs/FHP.md](../docs/FHP.md#rules)). The `.fhgff3.gff3` files apply them to GFF3
annotations with the draft FHGFF3 header, placed after `##gff-version 3`
([docs/FHGFF3.md](../docs/FHGFF3.md#rules)). Use them to check an FHR
reader or writer in any language against the specification.

## Layout

- `valid/`: files that a conforming implementation must accept.
- `invalid/`: files that it must reject.
- `manifest.json`: the expected outcome for every file.
- `*.gz`: gzip or BGZF copies. Validate their decompressed bytes.

Every file is byte-exact. `.gitattributes` turns off line-ending conversion for
this directory, so CR and CRLF vectors stay unchanged in every checkout. Don't
open and re-save them in an editor. Run the generator instead.

## Manifest

`rules` maps each stable rule id to a short summary: R1 to R16 from
docs/FORMAT.md, M1 to M5 from docs/MICRODATA.md, J1 to J9 from
docs/JSONLD.md, P1 to P2 from docs/FHP.md, G1 to G3 from docs/FHGFF3.md, and V1 to V8
(schema selection) from docs/SCHEMA-VERSIONS.md. V6 reads an FHR 1 record that cites the raw-main `fhr.json` URL with `schemaVersion` the number 1 against the v0.3.1 schema; `fasta-schema-raw-main-version-1`, which states `1.0` as FHR 1 writers did, was invalid before V6, so it is retired and the same bytes are the valid vector `fasta-schema-raw-main-version-1-0`. V7 is the opt-in draft lane (an unreleased contract read from its owning development repository's raw-main URL, revision-pinned and warned on); it changes no default outcome and publishes no draft contract here, so it has no vector and is `notApplicable`. R16 defines how producers compute `vitalStats`; the schema does not check stated statistics against the sequence, so no file is invalid under it, and it has no vector and is `notApplicable`. The J3 to J5 vectors are JSON-LD in other forms than the canonical
one, so a reader needs a JSON-LD processor for them. The invalid J3 vectors use a context other
than the FHR context alone (remapped, extended, `@import`ed, nested, schema.org `@vocab` or
remote) or `@nest`; a reader rejects them before expansion. J7 constrains writers, so it is
`notApplicable` for invalid input; the valid vectors citing it are writer output. J8 constrains
writers that embed JSON-LD in HTML: `jsonld-script-escaped` is writer output with `<`, `>`, `&`,
U+2028 and U+2029 written as `\u` escapes, and it reads back with the real characters. The same ids appear in
brackets in those documents, where the rule text is authoritative. R9 (repeated
attributes and token lists) and M1 to M4 are tested by the microdata vectors. R11 is a recommendation for FASTA header writers in records that state FHR 2.x or FHP 1.x: its valid vectors show escaped `>` and `@` (read back as the real characters) and a raw value that stays valid. From FHR 3.0 and FHP 2.0 it is an error on `;~` header lines: `fasta-fhr3-raw-record-markers` and `fhp-fasta-fhp2-raw-record-markers` are its invalid vectors (the next-major paragraph below lists the others), and `gfa-fhr3-raw-record-markers` and `fhgff3-fhgff3v2-raw-record-markers` show that GFA and GFF3 headers are not affected. R12 requires YAML 1.1 and YAML 1.2 readers to agree on metadata types. R13 rules out NaN and infinities in numeric metadata; `fasta-nan-vital-stats` and `fasta-infinity-vital-stats` are its invalid vectors, and the valid vectors with numeric `vitalStats` (for example `microdata-canonical`) cite it. Decision 10 on #296 settles huge integers: `fasta-extension-huge-integer` carries a 400-digit integer literal in an extension field and `fasta-vital-stats-huge-integer` carries one in `vitalStats.totalBasePairs`; both are exact and valid. The canonical JSON-LD writer emits such an integer as an `xsd:integer` typed literal so a JSON-LD processor preserves it exactly (JSON-LD writers still leave extension fields out), while `fasta-extension-float-overflow` and `fasta-float-overflow-vital-stats` carry the float `1.0e+400`, which overflows binary64 and is invalid (`1e400` would be an R12 violation instead, so it is not used). A reader may apply a documented limit to integer length; that is a limit outcome (FORMAT.md R13), which no vector covers. Manifest `metadata` integers are arbitrary precision: a reader of manifest.json must not parse them as doubles. Non-normative note: the reference toolkit (fair-bioheaders 0.12.0 and 0.14.0) uses Python's default `int` limit of 4300 digits and reports a longer literal as an ordinary error (exit 1, Python's own message), so it does not yet meet the limit-outcome requirement; this is a follow-up for Tools and Tools-Python. R14 makes validators warn about a `format: uri` value without an accepted link scheme, such as `javascript:`; such a record stays valid in FHR 2.x and FHP and FHGFF3 1.x, and its valid vectors (`fasta-link-scheme-warning`, `jsonld-link-scheme-warning`) list it under `warnings`. From the new majors a schema pattern enforces it: `fasta-fhr3-link-javascript`, `fasta-fhr3-link-empty-authority`, `fhp-fasta-fhp2-link-javascript` and `fhgff3-fhgff3v2-link-javascript` are its invalid vectors, and `fasta-fhr3-link-schemes` carries every accepted scheme. R15 allows top-level extension fields (`x-` keys) from FHR 2.1 and FHP and FHGFF3 1.1. No vector outside R15, J9 and M5 cites v0.5.0: every earlier vector keeps its v0.4.0 citation, bytes and outcome, while most R15 vectors cite v0.5.0 and some cite raw-main or v0.4.0 on purpose. the valid ones carry extension values of every JSON type in FASTA, GFA, FHP and FHGFF3 headers, and the invalid ones carry a non-`x-` unknown key, malformed keys (`X-`, `x-`, `x-_note`, a space, a non-ASCII letter, a trailing line feed), an `x-` key in a nested object, or `x-` keys in a record that states `schemaVersion` `'2.0'`/`'1.0'` or cites v0.4.0; `fasta-extension-yaml-boolean-word`, `fasta-extension-nan` and `fasta-extension-duplicate-key` show that R12, R13 and R8 apply to extension values and keys. J9 and M5 say that JSON-LD and microdata carry no extension fields: their valid vectors are writer output for a record with extension fields, which leaves them out, and their invalid vectors hold an `x-` key. For the widened BUSCO `lineageDataset` pattern (#170, FHP/FHGFF3 1.2): `fhp-fasta-busco-lineage-dotted` and `fhgff3-busco-lineage-dotted` carry documented dotted dataset versions (`diptera_odb12.2`, `enterobacterales_odb12.2`), state `schemaVersion` `'1.2'` and cite the v0.6.0 release, tagged 2026-11-13; readers that predate v0.6.0 report them as an unsupported version (V4), as the v0.5.0-citing R15 vectors did before that release, and a converter that bundles the 1.2 schemas (fair-bioheaders 0.11.0, the workflow pin) must accept them. `fhp-fasta-busco-lineage-trailing-dot`, `fhp-fasta-busco-lineage-leading-dot`, `fhp-fasta-busco-lineage-letter-component`, `fhp-fasta-busco-lineage-uppercase` and `fhgff3-busco-lineage-trailing-dot` are malformed dotted versions that both the old and the new pattern reject, so they keep a v0.4.0 citation like the other P1/G2 vectors.

The four `fhp-fasta-busco-lineage-dotted-version-1-0` / `-1-1` and
`fhgff3-busco-lineage-dotted-version-1-0` / `-1-1` rejection vectors cite
v0.6.0 but state an older minor. They test that the selected 1.2 contract still
enforces that record's 1.0/1.1 undotted pattern; citing a newer release alone
does not opt a record into newer fields. These vectors supplement the immutable
291-vector v0.6.0 suite; existing vectors retain their bytes and outcomes.

The next majors prepared for v1.0.0 (FHR 3.0, FHP 2.0, FHGFF3 2.0; #330, spec 016) add 138
vectors (32 valid, 106 invalid) whose ids contain `fhr3`, `fhp2` or `fhgff3v2`, plus the V8 and
R11 selection vectors. They cite `https://w3id.org/fair-bioheaders/<type>/v1.0.0` (a few cite
raw-main with `'3.0'`). Each new constraint has an invalid vector per type that carries it:
blank required strings, names and list items (`genomeSynonym`, `instrument`, `identifier`,
`commandLineOption`, the legacy software string), empty author lists, an author without a
name, a missing or unaccepted `taxon.uri` (another NCBI URL, a leading zero, taxid 0, an
upper-case scheme, the Datasets URL without its slash, a UniProt or Bioregistry URL), ORCID and
ROR identifiers on the wrong `nameType`, other author identifiers, links (R14: other schemes,
no host as in `http://?q` and `http://:80/`, non-ASCII, a space, a bidirectional override, a
zero-width space, a trailing carriage return or U+2028, which Java's `$` accepts, on every
link field), an identifier with a carriage return and a DOI or FHGFF3 `featureType` ending in
U+FEFF or U+0085 (which `.` and `\S` would let through in some engines), noncanonical checksums, FHR's `schema` and a v1.0.0
citation with an earlier `schemaVersion`. The `-trailing-newline` vectors end `taxon.uri`, a
link, an author `uri` (ORCID and ROR), `schema`, `masking`, an `identifier` item, an FHP
`lineageDataset` and an FHGFF3 `featureType` with a line feed. ECMA-262's `$` rejects them
(#264); Python's `re`, PCRE and Java match `$` before a final line feed (and Python's `format:
uri` check accepts the line feed too), so the new majors put `not: {pattern: "\n"}` beside every
`$`-anchored pattern, and these vectors are invalid in every engine (#331). The
`fasta-fhr3-blank-version-*` and `fasta-fhr3-zero-width-space` vectors pin the non-blank class
(U+FEFF, U+00A0 and U+0085 are blank; U+200B is not). The valid vectors carry each accepted taxon
form, a Personal author with ORCID's example iD and an Organizational author with
`https://ror.org/000000098` (a placeholder whose ROR check digits are right; the schemas check
identifiers syntactically only), every accepted link scheme, a punycode host with a
percent-encoded path, and an extension field; `jsonld-fhr3-canonical` and `microdata-fhr3` show
the ROR author typed `Organization` and the OBO taxon IRI. R11: `fasta-fhr3-raw-greater-than`
and `fasta-fhr3-raw-at-sign` carry one character each; R11 counts the raw line, so
`fasta-fhr3-folded-scalar-indicator` (a `>-` block scalar), `fasta-fhr3-comment-at-sign` and
`fhp-fasta-fhp2-comment-at-sign` (a YAML comment with `@`) are invalid too; `fasta-fhr3-comment-record-markers` shows
that an ordinary `;` comment is never an R11 error, `fasta-schema-raw-main-version-3-0-raw-record-markers`
is invalid, and `fasta-schema-raw-main-version-2-1-raw-record-markers` and
`fasta-schema-other-value-version-2-1-raw-record-markers` are FHR 2.1 by V8 and valid. V8:
`fasta-schema-raw-main-version-2-1`, `fasta-schema-other-value-version-2-1` and the FHP and
FHGFF3 raw-main `-1-0`, `-1-1` and `-1-2` vectors are read against v0.8.0 and valid (readers
warn, as for V6; the vectors list no `warnings`, as the V6 vectors do not), while
`fasta-schema-raw-main-version-2-1-invalid` fails v0.8.0 and
`fasta-schema-raw-main-version-2-5`, `-string-1-0`, `-2-01` and
`fhp-fasta-schema-raw-main-version-1-5` state a version V8 does not cover.

The pinned toolkit (0.12.0) registers no v1.0.0 contract. `toolkit-pin.json` lists v1.0.0 under
`unsupportedReleases`: `check_conformance.py --converter` requires the converter to report every
vector that cites it as an unsupported schema version, does not compare those outcomes, and
prints how many vectors that covers. An unsupported-version answer for any other vector that does
not expect it is a mismatch unless the vector is in `knownGaps`. Both lists shrink when the pin
moves to a toolkit that bundles v1.0.0. The standard-library run checks R11 on every FASTA
vector without a toolkit.

Every entry in `vectors` has these fields:

| Field | Meaning |
| --- | --- |
| `id` | Stable vector name |
| `file` | Path relative to this directory |
| `format` | `fasta`, `gfa`, `microdata` (HTML), `jsonld`, `fhp-fasta` (protein FASTA with an FHP header) or `fhgff3` (GFF3 with an FHGFF3 header) |
| `compressed` | `true` for gzip/BGZF files; `compression` then gives `gzip` or `bgzf` |
| `expected` | `valid` or `invalid` |
| `rules` | Valid vectors only: the rules the file exercises |
| `description` | Valid vectors only: what the file exercises |
| `warnings` | Valid vectors only, optional: rules under which a validator should print a warning for the file (R14). `check_conformance.py --converter` requires, for each listed rule, a line on its standard error that contains `warning` and names that rule (for example `R14`); an unrelated warning does not count |
| `checksum` | Valid FASTA/GFA vectors only: the expected FHR checksum, base64 SHA-512/256 |
| `metadata` | Valid FASTA/GFA vectors: some expected parsed values (`genome`, `version`, `masking`; the V vectors also `schema` and `schemaVersion`; the R11 and R14 vectors also `documentation` or `relatedLink`). Valid `fhp-fasta` vectors: `proteome`, `version` and `sourceType`. Valid `fhgff3` vectors: `annotation` and `version`. Valid microdata and JSON-LD vectors: the complete expected metadata object. `microdata-schema-invalid`, `jsonld-missing-checksum` the P1/P2 `fhp-fasta` vectors, the G2/G3 `fhgff3` vectors and the two R4 vectors with a noncanonical `derivedFrom` checksum (`fhp-fasta-fhp2-noncanonical-parent`, `fhgff3-fhgff3v2-noncanonical-genome-checksum`): the metadata they yield, which fails `fhp.json` (P1 and the R4 `fhp-fasta` vector), `fhgff3.json` (G2 and the R4 `fhgff3` vector) or `fhr.json` (the other vectors, P2 and G3) |
| `rule` | Invalid vectors only: the rule the file breaks |
| `reason` | Invalid vectors only: how the file breaks that rule |
| `result` | Invalid V4 vectors only: `unsupported-version`. A reader must report that the cited schema version is unsupported (the toolkit prints `unsupported schema version`), not check the file against another schema |

Vector ids are stable and never reused. When a rule change alters a vector's expected
outcome, the vector is retired and a vector with a new id takes its place. `retired`
lists each retired id with the outcome it had (`expected`, and `rule` if it was
invalid), the id that replaces it (`replacedBy`) and the `reason`. No entry in
`vectors` uses a retired id. `check_conformance.py` reads the manifest at every
release tag and fails if a released id is neither a vector nor retired.

An invalid vector breaks one rule and is otherwise correct. Where possible its
stated checksum matches the bytes, so an implementation can't pass by failing the
checksum comparison by accident. The R1, R3 and R4 vectors are the exception:
they deliberately carry a checksum computed the wrong way, or one made stale by
editing the file. Reasons describe the defect, not any implementation's error
message.

Compressed valid vectors decompress to the bytes of `fasta-lf` or `gfa-lf` and
have the same checksum.

Microdata has no checksum coverage rule: its `checksum` property is an ordinary
metadata value (here the `fasta-lf` checksum). A valid microdata vector instead
pins the whole extracted object, so every tricky value (first-wins attributes,
token lists, implied end tags, value attributes, escaping, typed and untyped
values) is checked exactly. JSON-LD vectors work the same way: their `checksum`
is an ordinary value, and each valid vector pins the metadata it reads back to. JSON numbers compare by value, so `1` and `1.0` are
equal, but strings, numbers and booleans are never equal to each other. Valid metadata conforms to `fhr.json`. The checksums are
real; valid vectors carry no placeholder checksum or SeqCol value.

Some vectors pin cases on which independent FAIR-bioHeaders libraries disagreed. R17 (containers)
has one invalid vector per wrong pairing: `fasta-fhgff3-header`, `gfa-fhgff3-header`,
`gfa-fhp-header`, `fhgff3-fhp-header` and `fhgff3-fhr-header` carry a record that is valid under
its own schema with a matching checksum, so only the container rule fails. The valid vectors
citing R17 are the plain FHR, FHP and FHGFF3 files. `fasta-checksum-in-double-quoted-scalar`,
`fasta-checksum-in-single-quoted-scalar` and `fasta-checksum-in-flow-mapping` (R2) hide a line
shaped like `;~checksum:` inside an `x-note` value, with the value a line scanner would compute
without that line, while the root `checksum` key is quoted: the file has no checksum line. The
hidden and closing lines are indented one space, as YAML 1.2 requires for a continuation line, so
apart from the quoted root key each header is strict YAML 1.2 and only R2 fails.
`fasta-extension-flow-mapping` (a flow mapping with plain keys in an `x-` value),
`fasta-wrapped-single-quoted-value` and `fasta-wrapped-double-quoted-value` (a long quoted value
wrapped over three lines, as the toolkit's YAML writer wraps it) and
`fasta-vital-stats-above-int32` (integers above 2^31) are valid. `fasta-schema-raw-refs-heads-main`
cites a raw URL whose ref is `refs/heads/main`, which is unsupported under V4.

## Using the vectors in another implementation

For each manifest entry, read `file` and decompress it if `compressed` is true.
For a `valid` FASTA/GFA vector, your implementation must accept the file, compute
`checksum`, and parse the listed `metadata` values. For a `valid` microdata or
JSON-LD vector, it must extract exactly `metadata`. For an `invalid` vector, it
must reject the file. Reporting the rule id is optional. Treat any difference as
a bug in the implementation or the vectors, and report it as an issue.

The two dotted BUSCO vectors cite the v0.6.0 schemas released on 2026-11-13
and remain valid under the current specification. A converter that bundles
those schemas — fair-bioheaders 0.11.0 or later; the conformance workflow
installs the release pinned in `toolkit-pin.json` — must accept them; a converter that predates v0.6.0 correctly
reports the unsupported schema version (V4). While v0.6.0 was being prepared,
the two vectors' manifest entries carried a `converterResults` field naming
both outcomes as acceptable for the pinned older converter; that field and its
checker support were removed once the release existed and was bundled. The
local schema check verifies them against the schemas in this checkout.

To run the FAIR-bioHeaders toolkit (or another CLI with the same commands and exit
codes) over the vectors. FASTA and GFA vectors go to `fhr-fasta-validate` and
`fhr-gfa-validate`. Microdata and JSON-LD vectors go to `fhr-convert in.html out.json`
or `fhr-convert in.jsonld out.json`, and the JSON it writes must equal `metadata`.
`--skip-format jsonld` leaves out the JSON-LD vectors for converters that predate them:

Schema patterns are ECMA-262 regular expressions (JSON Schema), in which `$` without the
multiline flag matches only at the end of the string. Python's `re`, which Python JSON Schema
validators use for `pattern`, also lets `$` match just before a final line feed, so such a
validator wrongly accepts `lineageDataset: "primates_odb10\n"`. The invalid vector
`fhp-fasta-pattern-trailing-newline` documents this known limitation; `check_conformance.py
--schema` reads patterns with ECMA-262 `$`. Two other invalid vectors pin rule clarifications:
`jsonld-direction-value` (J5: a value with `@direction` is invalid, like a language-tagged one)
and `microdata-itemref` (M1: `itemref` is not supported and makes the document invalid).

`--known-gaps FILE` names vectors a converter is known to get wrong: the `knownGaps` object of
the JSON file maps each id to the reason. For those vectors the wrong outcome is expected, and
the right one fails the check, so an entry is removed together with the converter release that
fixes it. The conformance workflow passes [`toolkit-pin.json`](toolkit-pin.json), which lists
the gaps of the pinned toolkit release. A gap is never a second valid outcome: the manifest
keeps one expected result for every vector.

```bash
python scripts/check_conformance.py --converter           # commands on PATH
python scripts/check_conformance.py --converter .venv     # a virtual environment
python scripts/check_conformance.py --converter ../FAIR-bioHeaders-Tools  # a checkout
```

## Regenerating and checking

`scripts/make_conformance.py` builds every vector from small templates. It
computes the checksums with Python's `hashlib` (`sha512_256`) and `base64`,
independently of the converter. It writes gzip and BGZF data as stored deflate
blocks with mtime 0 and no file name, so the output doesn't depend on the local
zlib build. Rerunning it reproduces identical bytes.

```bash
python scripts/make_conformance.py            # rewrite valid/, invalid/, manifest.json
python scripts/check_conformance.py           # standard library only
python scripts/check_conformance.py --schema  # also validate metadata (PyYAML, jsonschema)
```

`check_conformance.py` regenerates the vectors in a temporary directory and
compares the bytes. It then checks that the manifest covers every rule in
docs/FORMAT.md, and recomputes each checksum with a separate reading of the
rules. CI runs these checks and then runs the released toolkit over every
vector: the `fair-bioheaders` package from PyPI at the version pinned in
`toolkit-pin.json`, which provides the `bioheaders` CLI and the `fhr-*`
commands. To add a vector, edit the generator, rerun it, and commit the script
together with its output.

## November 2026 reader-policy handoff

The current carrier suite has **319** active cases. Eight new R1 cases cover FHP
and FHGFF3 lone-CR and mixed LF/CRLF/CR bytes, plus corresponding rejections whose
stored checksum was calculated after incorrect LF normalization.

R4 review found the historical synthetic parent placeholder (`B` repeated 43
times followed by `=`) had nonzero unused base64 bits. The current manifest
retires **78** affected expectations: **30 valid** cases and **48 invalid** cases.
All 311 pre-packet payloads remain byte-identical at their historical paths;
retired entries retain their historical outcomes. New IDs ending
`-canonical-parent` use the same builders with a canonical synthetic parent and
appropriately recomputed outer checksums. Regenerating the invalid cases too
keeps their intended rejection predicate isolated from the unrelated parent
encoding error. The old names are not live aliases: consumers use the actual
new IDs and the [machine-readable crosswalk](reader-policy/retirement-crosswalk.json).
The main suite's pinned published-toolkit gap list renames only the inherited
FHP trailing-newline case through that crosswalk; it still names exactly three
inherited gaps and changes neither the toolkit pin nor any bundled schema.

The separate [reader-policy corpus](reader-policy/README.md) has **64** explicit
JSON/YAML metadata, nested checksum, YAML directive and gzip cases. Its count is
not added to the 319 carrier cases. It records both existing-rule clarifications
and newly selected format policy. The recorded published 0.12.0 runtime run
matches 35 and mismatches 29; those failures remain concrete consumer work,
not accepted implementation outcomes or new broad tolerances.
