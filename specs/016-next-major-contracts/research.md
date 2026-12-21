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
the #264 trailing-line-feed difference cannot arise, and it needs no lookaround (RE2-portable).
`minLength: 1` keeps the empty string's error message plain. Checked with Python 3.13 and Node.js
(with and without the `u` flag): `"   "`, `"\t"`, `"\u3000"`, `"\ufeff"` are rejected, `"a"`,
`" a "` and `"\u200b"` (zero-width space, not whitespace in either dialect) are accepted.

**Alternatives**: `minLength: 1` only (accepts `" "`, which #330 rules out); `^\S` (rejects a
leading space in an otherwise good value and differs between dialects on `\ufeff`).

## R-02 Which values are non-blank (*for review*)

**Decision**: the required strings (`genome`/`proteome`/`annotation`, `version`), every author
`name` (now required), the `name` of FHR `assemblySoftware` objects, FHP/FHGFF3 `Software` and
`Source` objects (already required), and `taxon.name` when present. Other optional strings
(`documentation`, `masking` aside, which has its own enum pattern, and similar) are not
constrained.

**Rationale**: #330 item 3 asks for non-blank *required* values; a required object's required
`name` is the same case. `taxon.name` is the field the INSDC review compares (A.d, SA.T2); a
blank one would be a required-looking empty value. Constraining every optional string would
reject records for values nobody reads and widens the break without a use case (constitution II).
The legacy FHR `assemblySoftware` string form is left unchanged: it is deprecated in favour of the
object form and #330 does not mention it.

## R-03 Accepted `taxon.uri` forms

**Decision**: four fixed forms, number `[1-9][0-9]*`:

| System | Form |
| --- | --- |
| NCBI Taxonomy | `https://identifiers.org/taxonomy:<taxid>` |
| NCBI Taxonomy | `http://purl.obolibrary.org/obo/NCBITaxon_<taxid>` |
| NCBI Taxonomy | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=<taxid>` |
| ITIS | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=<TSN>` |

**Rationale**:
- `identifiers.org/taxonomy:` is the form every earlier contract and example uses, so existing
  values keep working.
- #330 item 4 names the OBO NCBITaxon PURL. Its canonical IRI is the `http` form: the NCBITaxon
  ontology, the OBO Foundry and the Bioregistry `ncbitaxon` entry (`uri_format`) all write
  `http://purl.obolibrary.org/obo/NCBITaxon_<id>`. Linked-data consumers compare IRIs as strings,
  so accepting `https` as well would admit two IRIs for one term.
- The NCBI Taxonomy browser URL is what NCBI itself links to and what FHGFF3.md already listed as
  a form whose numeric id is compared with `##species`.
- ITIS: identifiers.org has no ITIS namespace (checked against the identifiers.org registry API,
  2026-12-20), and the Bioregistry `itis` entry's `uri_format` is the `itis.gov` `SingleRpt` URL
  above, which ITIS uses for its own report links. The query parameters are fixed in this order.
- No leading zero: a taxid or TSN is an integer, and `9606` and `09606` would otherwise be two
  strings for one taxon.
- The system is in the URL: NCBI taxids and ITIS TSNs are unrelated number spaces (`9606` is
  Homo sapiens in NCBI; Homo sapiens is TSN `180092`).

**Rejected**: `https://purl.obolibrary.org/obo/NCBITaxon_` (see above); `bioregistry.io` and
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

**Decision**: one pattern for every `format: uri` link field outside `taxon.uri` and author `uri`:

```text
^(?:(?:[Hh][Tt][Tt][Pp][Ss]?|[Ff][Tt][Pp])://[^/X]|(?:[Uu][Rr][Nn]|[Dd][Oo][Ii]|[Ii][Nn][Ff][Oo]):[^X])[^X]*$
X = \x00-\x20\x7f-\xa0\u1680\u2000-\u200a\u200e\u200f\u2028-\u202f\u205f\u2066-\u2069\u3000\ufeff
```

**Rationale**: it is R14 as written: the accepted schemes in any letter case, `//` and a
non-empty authority for `http`, `https` and `ftp`, and no whitespace, control or bidirectional
formatting character (RFC 3987 section 4.1) anywhere. Letter-case classes replace an inline `(?i)`
flag, which ECMA-262 lacks. No lookaround, so RE2-based validators can compile it (#264 ruling).
It is deliberately coarser than a full RFC 3986 parser: `format: uri` still applies on top.

**Alternative noted for review**: the native FHGM 0.1 contract's `link` pattern parses userinfo,
IPv6 literals and ports and ends in a `(?![\s\S])` lookahead. Reusing it would align the family
but bring a lookahead into the three core contracts, which the #264 ruling avoids; it also checks
the `urn:`/`doi:`/`info:` forms only by prefix.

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

**Decision**: keep the pin at the released `fair-bioheaders` 0.12.0 and record each valid vector
that cites v1.0.0 (and the raw-main `'3.0'` vector) in `conformance/toolkit-pin.json` `knownGaps`.

**Rationale**: no released toolkit registers v1.0.0, and the spec-015 precedent (pinning a toolkit
commit, R-05 there) needs a toolkit branch that does not exist yet. 0.12.0 reports the v1.0.0
citations as unsupported-version (V4), so the invalid new-major vectors "agree" only for that
reason; the V8 vectors agree because 0.12.0's current schema is still FHR 2.1. The known-gap
mechanism fails as soon as a toolkit gets a listed vector right, which forces the entries out
with the pin bump. Verified locally: `check_conformance.py --converter <0.12.0 venv>
--known-gaps conformance/toolkit-pin.json` passes with the CI flags.

## R-08 Authoring release, examples, CEDAR and profiles

**Decision**: `authoringRelease` stays v0.6.0; examples, `llms.txt` and CEDAR templates keep the
v0.6.0 contracts. CEDAR generation reads the authoring release's bytes from its tag; example,
MIxS and NPP projection checks validate against the contract each record cites. Draft profiles
are rebased on FHR 3.0.

**Rationale**: #244: examples must not cite a release before a toolkit registers it. Until now
the scripts assumed the working-tree schema equals the authoring release; with v1.0.0 on main it
does not, so they select the cited contract (the same rule readers follow). Profiles extend the
working-tree `fhr.json`; their fixtures move to v1.0.0/`'3.0'` and stay drafts.

## R-09 `$id`

**Decision**: each new contract's `$id` is `https://w3id.org/fair-bioheaders/<type>/v1.0.0`
(#246), taken from `schemas/versions.json` `current` by the generator. Released bytes keep their
legacy `$id` (`scripts/check_contract_identity.py`). The JSON-LD context is unchanged; v1.0.0 is
added to `CONTEXT_RELEASES` in the release-finalization commit, as for v0.8.0.
