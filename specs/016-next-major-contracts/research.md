# Research: Next major contracts (FHR 3.0, FHP 2.0, FHGFF3 2.0)

**Feature**: 016-next-major-contracts | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)

The decisions on #330 are authoritative. Each entry records how a decision is made concrete, why,
and what else was considered. Items marked *for review* are choices this specification makes
where #330 does not; they are listed as open questions in the pull request.

## R-01 Non-blank values

**Decision**: "Non-empty" means non-blank, with the FHT 1.0 construction: `minLength: 1` plus the
unanchored pattern `[^\t-\r \x1c-\x1f\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]`,
which requires one character outside the union of the characters Python `str.isspace()`/`re` `\s`
and ECMA-262 `\s` treat as whitespace.

**Rationale**: #330 item 3 names the FHT 1.0 pattern. An unanchored character class has no `$`, so
the #264 trailing-line-feed difference cannot arise, and it needs no lookaround. It is written
with `\uXXXX` escapes, which ECMA-262, Python `re` and the JSON Schema dialects accept but RE2
does not (RE2 spells them `\x{XXXX}`); an RE2-based validator must translate the escapes, as it
already must for FHT 1.0, so no RE2 portability is claimed for this class. `minLength: 1` keeps
the empty string's error message plain. Checked with Python 3.13 and Node.js (with and without
the `u` flag): `"   "`, `"\t"`, `"\u3000"`, `"\ufeff"`, `"\u00a0"`, `"\u0085"` are rejected,
`"a"`, `" a "` and `"\u200b"` (zero-width space, not whitespace in either dialect) are accepted;
conformance vectors pin the last four (`fasta-fhr3-blank-version-*`,
`fasta-fhr3-zero-width-space`).

**Native implementations**: a validator that does not run the pattern must use exactly this
class, not its language's trim. Rust's `char::is_whitespace` (Unicode White_Space) includes
U+0085 and U+00A0, as the class does, but excludes U+001C to U+001F and U+FEFF, which the class
treats as blank (Python `str.isspace` counts U+001C to U+001F, ECMA-262 counts U+FEFF); Java's
`String.isBlank` and .NET's `string.IsNullOrWhiteSpace` differ again. The vectors above are the
test.

**Alternatives**: `minLength: 1` only (accepts `" "`, which #330 rules out); `^\S` (rejects a
leading space in an otherwise good value and differs between dialects on `\ufeff`).

## R-02 Which values are non-blank (*decided*, maintainer ruling R-c of 2026-12-20)

**Decision**: the required strings (`genome`/`proteome`/`annotation`, `version`), every author
`name` (now required), the `name` of FHR `assemblySoftware` objects, FHP/FHGFF3 `Software` and
`Source` objects (already required), `taxon.name` when present, every item of a list of strings
(`genomeSynonym`, `instrument`, `commandLineOption`, and `identifier` after its `prefix:`), and
the legacy FHR `assemblySoftware` string. Other optional scalar strings (`documentation`,
`funding` and similar) are not constrained.

**Rationale**: #330 item 3 asks for non-blank *required* values; a required object's required
`name` is the same case. `taxon.name` is the field the INSDC review compares (A.d, SA.T2); a
blank one would be a required-looking empty value. Constraining every optional string would
reject records for values nobody reads and widens the break without a use case (constitution II).
The review of PR #331 asked about list items and the legacy string form; the maintainers ruled
that a blank item is as empty as a blank required value (R-c), so both are non-blank too.

## R-03 Accepted `taxon.uri` forms

**Decision** (revised by maintainer ruling R-a of 2026-12-20): six fixed forms, number
`[1-9][0-9]*`:

| System | Form |
| --- | --- |
| NCBI Taxonomy | `https://identifiers.org/taxonomy:<taxid>` |
| NCBI Taxonomy | `http://purl.obolibrary.org/obo/NCBITaxon_<taxid>` |
| NCBI Taxonomy | `https://purl.obolibrary.org/obo/NCBITaxon_<taxid>` |
| NCBI Taxonomy | `https://www.ncbi.nlm.nih.gov/datasets/taxonomy/<taxid>/` (trailing slash required) |
| NCBI Taxonomy | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=<taxid>` |
| ITIS | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=<TSN>` |

**Rationale**:
- `identifiers.org/taxonomy:` is the form every earlier contract and example uses, so existing
  values keep working.
- #330 item 4 names the OBO NCBITaxon PURL. Its canonical IRI is the `http` form: the NCBITaxon
  ontology, the OBO Foundry and the Bioregistry `ncbitaxon` entry (`uri_format`) all write
  `http://purl.obolibrary.org/obo/NCBITaxon_<id>`. Linked-data consumers compare IRIs as strings,
  so the first draft accepted only `http`. The maintainers ruled (R-a) to accept the `https`
  PURL as well, because writers copy it from browsers and it resolves (it redirects, 303, to the
  NCBI Datasets page, checked 2026-12-20), and the NCBI Datasets taxonomy URL, which is NCBI's
  current record page. The Datasets form is fixed with its trailing slash, the form NCBI serves
  (HTTP 200), so one taxon has one spelling in that form.
- The NCBI Taxonomy browser URL is what NCBI itself links to and what FHGFF3.md already listed as
  a form whose numeric id is compared with `##species`.
- ITIS: identifiers.org has no ITIS namespace (checked against the identifiers.org registry API,
  2026-12-20), and the Bioregistry `itis` entry's `uri_format` is the `itis.gov` `SingleRpt` URL
  above, which ITIS uses for its own report links. The query parameters are fixed in this order.
- No leading zero: a taxid or TSN is an integer, and `9606` and `09606` would otherwise be two
  strings for one taxon.
- The system is in the URL: NCBI taxids and ITIS TSNs are unrelated number spaces (`9606` is
  Homo sapiens in NCBI; Homo sapiens is TSN `180092`).

**Rejected**: `bioregistry.io` and
`n2t.net` resolver URLs (resolvers, not identifiers of record); `purl.uniprot.org/taxonomy/` and
`www.uniprot.org/taxonomy/` (UniProt mirrors of NCBI ids, not the authority); the ENA browser
URL (a mirror); CURIEs such as `NCBITaxon:9606` (not URLs, and `format: uri` applies);
ITIS LSIDs (`urn:lsid:itis.gov:itis_tsn:180092`; not the form ITIS links to);
`https://www.ncbi.nlm.nih.gov/taxonomy/<id>` (an Entrez search URL rather than the record form). Each of these can be proposed later as a minor, because adding a form only
relaxes the pattern.

**Python/ECMA**: the pattern is `$`-anchored; Python also accepts one trailing line feed. This is
the #264 class (ECMA-262 is the floor, the toolkit translates `$`); no `(?!\n)` is used.

## R-04 Author identifiers (*for review* for the `nameType`-absent case)

**Decision**: author `uri` is `^https://(?:orcid\.org/<ORCID iD>|ror\.org/0[0-9a-hjkmnp-tv-z]{6}[0-9]{2})$`.
With `nameType: Personal` the `uri`, when present, must be an ORCID iD; with `Organizational`, a
ROR identifier. Without `nameType`, either is accepted.

**Rationale**: #330 item 6 couples the identifier to `nameType` (GAP-2). Requiring `nameType`
whenever `uri` is present would be a further break that #330 did not decide; JSON-LD writers
already type an author without `nameType` from the identifier (Person for ORCID, Organization for
ROR). The ROR pattern is ROR's documented identifier form (a leading `0`, six characters of
Crockford base32 without `i`, `l`, `o`, `u`, and a two-digit checksum); the checksum itself is
not verified, as the ORCID check digit is not. Expressed with `allOf` of two `if`/`then` blocks
(draft 2020-12 and the FHR `definitions` dialect alike); LinkML cannot express it, so the
generator adds it in post-processing.

## R-05 Link-scheme pattern (R14)

**Decision** (revised after the PR #331 review, maintainer ruling R-b of 2026-12-20): one pattern
for every `format: uri` link field outside `taxon.uri` and author `uri`:

```text
^(?:(?:[Hh][Tt][Tt][Pp][Ss]?|[Ff][Tt][Pp])://[A-Za-z0-9_~%!$&'\(\)*+,;=\[]|(?:[Uu][Rr][Nn]|[Dd][Oo][Ii]|[Ii][Nn][Ff][Oo]):[!-~])[!-~]*$
```

**Rationale**: it is R14 as written: the accepted schemes in any letter case, `//` and a first authority character for
`http`, `https` and `ftp`, and printable ASCII only. The first draft excluded a list of
whitespace, control and bidirectional characters but let other invisible format characters
(U+200B and similar) through, and accepted host-less URLs such as `http://?q` and `http://:80/`
because only `/` was excluded after `//`. ASCII-only (R-b) closes the first gap with no list to
maintain: a non-ASCII character is percent-encoded (RFC 3986) and a host written in punycode,
which is how such links are transmitted anyway. The first authority character is now a letter,
a digit, `[` (IP literal) or an RFC 3986 sub-delimiter, `_`, `~` or `%`, never `/ ? # : @ . -`.
Letter-case classes replace an inline `(?i)` flag, which ECMA-262 lacks.

**Portability**: no lookaround and no `\u` escape, so the pattern compiles unchanged in ECMA-262
(with and without the `u` flag, checked with Node.js 20), Python `re` and RE2. The parentheses
and `[` inside the class are escaped so that the pattern also compiles with ECMA-262's `v` flag;
the `v` flag is not the #264 floor, and two older patterns in the contracts (the canonical
checksum class with an unescaped `/`, and the SeqCol digest class ending in `-`) do not compile
with it; the new identifier pattern escapes its `-` so that it does.

## R-05a Engine-dependent shorthands (review finding N1, N7)

**Decision**: the new majors use no bare `.` and no `\S`. The identifier pattern spells "any
character but a line terminator" as `[^\n\r\u2028\u2029]`, ECMA-262's `.`; `scholarlyArticle`,
FHGFF3 `genomeReference.accession` and `featureCounts[].featureType` use the non-blank class
where they had `\S`. The released 2.x and 1.x schemas keep their bytes.

**Rationale**: Python's `.` also matches `\r`, U+2028 and U+2029, and Java's excludes U+0085,
so `doi:a\rb` was valid in Python and invalid in Node. `\S` differs on U+FEFF (whitespace only in
ECMA-262) and U+0085 and U+001C to U+001F (whitespace only in Python). The explicit classes read
the same everywhere. `check_conformance.schema_validator` now translates `.` to the ECMA meaning,
and a Node test runs every working-tree contract pattern against probes for these differences,
so a gate cannot hide such a difference again.
It is deliberately coarser than a full RFC 3986 parser: `format: uri` still applies on top.

**Alternative considered**: the native FHGM 0.1 contract's `link` pattern parses userinfo,
IPv6 literals and ports and ends in a `(?![\s\S])` lookahead. Reusing it would align the family
but bring a lookahead into the three core contracts, which the #264 ruling avoids; it also checks
the `urn:`/`doi:`/`info:` forms only by prefix. The maintainers ruled (R-d) that the family
converges on the lookaround-free pattern above; FHGM adopts it at its next revision, not now.

## R-06 Rule V8 (*for review*: covering V5 values)

**Decision**: a record whose `schema` is the raw-main URL of its type (either repository name), or
for FHR any value V5 reads as FHR, and whose `schemaVersion` is a string `"M.N"` with M below the
current major, is checked against that type's schema in the latest release whose version of the
type is `M.K` with `K >= N` (today v0.8.0). Deprecated, not invalid; readers warn.

**Rationale**: #330 item 9 asks for a raw-main compatibility rule like V6. V5 values were also
read against the current FHR schema; without V8 the released valid vector
`fasta-schema-other-value` (a V5 value with `'2.0'`) would change outcome when main moves to 3.0,
which the vector-immutability rule forbids. "Latest release whose version accepts the stated
minor" selects exactly the contract the record could have been written for, and it stays exact if
a later 2.x minor were ever released. A version no release carries (`"2.5"`) is not covered:
inventing a contract for it would accept unknown semantics. Pre-release rows are skipped, so V8
never selects an untagged release.

**Alternatives**: a fixed table of versions to releases (must be maintained by hand); applying V8
to versioned URLs too (they already select their release, V2/V3).

## R-07 Toolkit CI

**Decision** (revised after the PR #331 review, M5): keep the pin at the released
`fair-bioheaders` 0.12.0 and list v1.0.0 in `conformance/toolkit-pin.json` `unsupportedReleases`.
Every vector that cites v1.0.0 must then be reported as an unsupported schema version, and its
outcome is not compared; the checker prints how many vectors that covers. Any other
unsupported-version rejection of a vector that does not expect one is a mismatch unless the
vector is in `knownGaps` (today only the raw-main `'3.0'` vector, which 0.12.0 reads against FHR
2.1). The first draft listed each v1.0.0 vector in `knownGaps`, which counted a blanket
"unsupported" answer as agreement for invalid vectors and hid it.

**Rationale**: no released toolkit registers v1.0.0, and the spec-015 precedent (pinning a toolkit
commit, R-05 there) needs a toolkit branch that does not exist yet. 0.12.0 reports the v1.0.0
citations as unsupported-version (V4), so the invalid new-major vectors "agree" only for that
reason; the V8 vectors agree because 0.12.0's current schema is still FHR 2.1. The known-gap
mechanism fails as soon as a toolkit gets a listed vector right, and `unsupportedReleases` fails
as soon as the toolkit accepts or judges a v1.0.0 vector instead of reporting it unsupported, so
both entries come out with the pin bump. R11 is checked independently of any toolkit: the
standard-library run of `check_conformance.py` scans the `;~` lines of every FASTA vector and
requires the R11 error exactly where the stated version makes it one. Verified locally: `check_conformance.py --converter <0.12.0 venv>
--known-gaps conformance/toolkit-pin.json` passes with the CI flags.

## R-08 Authoring release, examples, CEDAR and profiles

**Decision**: `authoringRelease` stays v0.6.0; examples, `llms.txt` and CEDAR templates keep the
v0.6.0 contracts. CEDAR generation reads the authoring release's bytes from its tag; example,
MIxS and NPP projection checks validate against the contract each record cites. Draft profiles
are rebased on FHR 3.0; their taxon and accession classes subclass `IdentifiedTaxon` and
`LinkedAccessionID`. The `prepared/` example directories cite v1.0.0 so that examples exercise
the working-tree contracts too (review finding L8).

**Rationale**: #244: examples must not cite a release before a toolkit registers it. Until now
the scripts assumed the working-tree schema equals the authoring release; with v1.0.0 on main it
does not, so they select the cited contract (the same rule readers follow). Profiles extend the
working-tree `fhr.json`; their fixtures move to v1.0.0/`'3.0'` and stay drafts.

## R-09 `$id`

**Decision**: each new contract's `$id` is `https://w3id.org/fair-bioheaders/<type>/v1.0.0`
(#246). The generator takes it from the earliest release row in `schemas/versions.json` that
carries the contract's `schemaVersion` (review finding L1), so a later release that repeats the
same contract bytes does not rename it. Released bytes keep their
legacy `$id` (`scripts/check_contract_identity.py`). The JSON-LD context is unchanged; v1.0.0 is
added to `CONTEXT_RELEASES` in the release-finalization commit, as for v0.8.0.

## R-10 R11 scope (review finding M6)

**Decision**: the R11 error applies to `;~` header lines of FASTA files only; ordinary `;` comment
lines stay a recommendation. It is keyed on the header type V1 to V8 select from `schema` and on
the root `schemaVersion` read as a YAML string of the form `MAJOR.MINOR`, compared numerically (major,
then minor). A version that cannot be read that way leaves R11 a warning.

**Rationale**: comments are free text that FAIR-bioHeaders does not own; making them an error
would invalidate files over content no FHR reader parses, while header lines are the metadata
the version describes. Keying on the selected type (not the URL text) keeps V5 and V8 records
consistent: a V5 value stating `'2.1'` is FHR 2.1 for every rule. An unreadable version has no
stated major, so the rule cannot claim the new one; schema validation reports the version. FHGFF3
has no FASTA header lines, so R11 has no effect on it; FHT 1.0 likewise.
