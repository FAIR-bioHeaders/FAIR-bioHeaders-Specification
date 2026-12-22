# FHR 3.0, FHP 2.0 and FHGFF3 2.0 schema changes (v1.0.0)

This is the explained diff between the v0.8.0 contracts (FHR `"2.1"`, FHP `"1.2"`, FHGFF3
`"1.2"`) and the contracts prepared on main for release v1.0.0 (FHR `"3.0"`, FHP `"2.0"`,
FHGFF3 `"2.0"`). It implements the decisions recorded on
[FAIR-bioHeaders-Specification#330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330)
and [spec 016](../specs/016-next-major-contracts/spec.md). v1.0.0 is not tagged yet: until it is,
and until a toolkit release registers it, files keep citing the release named by
`authoringRelease` in `schemas/versions.json` (v0.6.0), and readers that predate v1.0.0 report a
v1.0.0 citation as an unsupported schema version (rule V4).

> **Limitation: FHGM carriers.** Native FHGM model contract 0.1 does not change. It names FHGFF3
> `1.1` and `1.2` as its carriers, so an FHGM model carried in an FHGFF3 `2.0` header is not
> covered by any published FHGM contract until FHGM's next revision; whether FHGFF3 `2.0` becomes
> an accepted carrier is an open maintainer question on #330. FHGM's link pattern, which uses a
> lookahead, converges on the lookaround-free pattern below at that revision too. Until then,
> keep FHGM carriers on FHGFF3 `1.2`.

FHT stays `"1.0"`; its bytes do not change, so FHT and the new majors now differ in two places:
an FHT author `uri` is an ORCID iD only (no ROR identifier, no `nameType` coupling), and the FHT
taxon `uri` accepts only the identifiers.org form. Both are candidates for FHT's next version.
R11 does not apply to FHT 1.0, whose headers are not FASTA header lines. FHT 1.0 also keeps its
four `(?![\s\S])` end-of-string lookaheads (`derivedFrom` `checksum`, `schema`,
`sequencingRuns` items, `Sample.tissueIdentifier`). They work in ECMA-262 but RE2, Go and Rust
`regex` cannot compile them, so v1.0.0 is not lookaround-free as a whole until a later FHT
contract replaces them with `$` and the guard of row 16.

Each change below rejects some values that the earlier versions accept, so every contract takes
a major version. No field is added or removed. The checks are syntactic: the schemas check
neither ORCID or ROR check digits nor whether an identifier or taxon URL resolves, and a match
does not prove that it names the right person, organization or taxon.

## What stays valid

- A file that cites an earlier release (`https://w3id.org/fair-bioheaders/fhr/v0.8.0`, a raw tag
  URL, or any older release) is checked against that release's schema (rules V2 and V3) and keeps
  its outcome.
- A file that cites a raw-main URL, or for FHR any other value (V5), and states an earlier major
  (`"2.0"` or `"2.1"` for FHR, `"1.0"` to `"1.2"` for FHP and FHGFF3) is checked against the last
  release of that major, v0.8.0 (new rule V8 in
  [SCHEMA-VERSIONS.md](SCHEMA-VERSIONS.md#choosing-the-schema)). It stays valid, with a
  deprecation warning.
- Extension fields (R15) are allowed in every version of the new majors.

## Changed constraints

The rows apply to all three types unless the type is named. "Non-blank" means `minLength: 1` and
the FHT 1.0 pattern `[^\t-\r \x1c-\x1f\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]`,
which requires at least one character outside the whitespace that both Python and ECMA-262
regular expressions treat as space.

| # | Location | v0.8.0 | v1.0.0 | Now rejected (example) | Migration |
| --- | --- | --- | --- | --- | --- |
| 1 | FHR `genome`, FHP `proteome`, FHGFF3 `annotation`, `version` | `type: string` | non-blank | `""`, `"   "`, `"\u3000"` | Give the name and version of the data. |
| 2 | `metadataAuthor`, FHR `assemblyAuthor` | array | `minItems: 1` | `metadataAuthor: []` | Name at least one author; an organization can be an `Organizational` author. |
| 3 | every author | `name` optional | `name` required and non-blank | `- nameType: Personal`, `- name: " "` | Give each author a name. |
| 4 | FHR `assemblySoftware` objects; FHP `predictionSoftware`, FHGFF3 `annotationSoftware`, FHP/FHGFF3 `source` | `name` required | `name` non-blank | `- name: " "` | Name the software or source. |
| 5 | `taxon.name` | string | non-blank when present | `name: " "` | Remove a blank name or give one. `name` stays optional. |
| 6 | `taxon.uri` | optional, `^https://identifiers\.org/taxonomy:[0-9]+$` | required, one of the forms below | no `uri`; `https://www.ncbi.nlm.nih.gov/taxonomy/9606` | Add the taxon's NCBI Taxonomy or ITIS URL in an accepted form; for material without a species-level taxid see [below](#material-without-a-species-taxid). |
| 7 | author `uri` | an ORCID iD | an ORCID iD or a ROR identifier; `nameType: Personal` allows only ORCID, `nameType: Organizational` only ROR | an ORCID iD on an `Organizational` author; a ROR identifier on a `Personal` author | An `Organizational` author's ORCID iD is now rejected: use its ROR identifier or leave `uri` out. Without `nameType`, either is accepted. |
| 8 | every other link field (below) | `format: uri` | R14 pattern | `javascript:void(0)`, `https:///path`, `http://?q`, `file:///tmp/x`, `http://éx.org/` | Use an `http`, `https` or `ftp` URL with a host, or a `urn:`, `doi:` or `info:` identifier, in ASCII: percent-encode other characters (RFC 3986) and write a host in punycode (`http://xn--x-9ia.org/`). |
| 9 | FHR `schema` | `type: string` | FAIR-bioHeaders FHR URL pattern (as FHP and FHGFF3 already have) | `https://example.org/my-profile.json` with `"3.0"` | Cite `https://w3id.org/fair-bioheaders/fhr/v1.0.0`. A profile URL goes in `relatedLink`. |
| 10 | root `checksum`; FHP/FHGFF3 `derivedFrom[].checksum` | `^[A-Za-z0-9+/]{43}=$` | `^[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$` | a value ending in `B=` | Recompute it; a real SHA-512/256 checksum written by any standard base64 encoder already has this form (R4). |
| 11 | `schemaVersion` | `"2.0"`, `"2.1"` (FHR); `"1.0"` to `"1.2"` (FHP, FHGFF3) | `"3.0"` (FHR); `"2.0"` (FHP, FHGFF3) | `"2.1"` with a v1.0.0 URL | State the new major with the v1.0.0 URL, or keep citing the earlier release. |
| 12 | string list items: FHR `genomeSynonym`, `instrument`; every `commandLineOption`; `identifier` (after its `prefix:`); the legacy FHR `assemblySoftware` string | `type: string` (`identifier`: `^[A-Za-z0-9._-]+:.+$`) | non-blank; an `identifier` item also holds no line terminator (`\n`, `\r`, U+2028, U+2029) | `genomeSynonym: [" "]`, `identifier: ["doi: "]`, `assemblySoftware: " "`, `identifier: ["doi:a\rb"]` | Remove the blank item or give it a value. |
| 13 | `taxon.uri` number | `[0-9]+` | `[1-9][0-9]*`: no leading zero, never `0` | `https://identifiers.org/taxonomy:09606`, `...taxonomy:0` | Write the taxid or TSN without leading zeros. |
| 14 | FHP/FHGFF3 `derivedFrom[].checksum` (also row 10) | 43 base64 characters and `=` | canonical encoding (R4) | a parent checksum ending in `B=` | Copy the parent file's checksum as it is now; a parent whose own header changed has a new checksum (see [Parent links](#parent-links-and-migration-order)). |
| 15 | FHR/FHP/FHGFF3 `scholarlyArticle`; FHGFF3 `genomeReference.accession`, `featureCounts[].featureType` | `\S` in the pattern (`^10\.…/\S+$`, `^\S+$`) | the non-blank class instead of `\S` | `10.1000/x` followed by U+FEFF; a featureType ending in U+0085 | Remove the invisible character. `\S` means different things in Python and ECMA-262 (U+FEFF, U+0085, U+001C to U+001F); the class reads the same in both. |
| 16 | every `$`-anchored string pattern without a `maxLength`, `enum` or `const` beside it: `taxon.uri`, author `uri` (and the ORCID and ROR patterns of `nameType`), every link field, `schema`, `identifier` items, `scholarlyArticle`, FHR `masking`, FHP/FHGFF3 `lineageDataset`, FHGFF3 `featureType` and `genomeReference.accession` | pattern only | the pattern and `not: {pattern: "\n"}`, the guard `propertyNames` already uses | `"not-masked\n"`, `"test:1\n"` | Remove the trailing line feed. Under ECMA-262 nothing changes (`$` already rejects it); Python `re`, PCRE and Java match `$` before a final line feed, and without the guard those hosts accept such a value, `format: uri` checks included (#331). |

Link fields (row 8): `relatedLink` items, `accessionID.url`, FHR `assemblyProtocol` and
`assemblySoftware[].uri`, FHP `predictionProtocol`, FHGFF3 `annotationProtocol`, a software `uri`
and a `source` `url`. The pattern is

```text
^(?:(?:[Hh][Tt][Tt][Pp][Ss]?|[Ff][Tt][Pp])://[A-Za-z0-9_~%!$&'\(\)*+,;=\[]|(?:[Uu][Rr][Nn]|[Dd][Oo][Ii]|[Ii][Nn][Ff][Oo]):[!-~])[!-~]*$
```

Every character is printable ASCII (`!` to `~`), so spaces, controls, Unicode whitespace,
bidirectional formatting characters (RFC 3987 section 4.1) and invisible characters such as
U+200B are all excluded; a non-ASCII character is written percent-encoded (RFC 3986) and a
non-ASCII host in punycode. After `http://`, `https://` or `ftp://` the first character is a
letter, a digit, `[` (an IP literal) or one of `_~%!$&'()*+,;=`, so it is never `/`, `?`, `#`,
`:`, `@`, `.` or `-`. This is a check on the first character of the authority, not a host
parse: `http://?q`, `http://:80/` and `https:///x` are rejected, while `http://user@/p`,
`http://x@`, `http://%` and `doi://x` still match. [FORMAT.md](FORMAT.md) R14 states the same
rule.
`format: uri` still applies as well. A toolkit that warns under R14 for FHR 2.x and FHP and
FHGFF3 1.x should warn on exactly the values this pattern rejects.

### Accepted `taxon.uri` forms

The number is an NCBI Taxonomy taxid or an ITIS TSN, at least 1 and written without a leading
zero. The URL form names the system: the same number means different taxa in the two systems.
Each form is matched exactly, scheme and host letters included.

| System | Form | Homo sapiens |
| --- | --- | --- |
| NCBI Taxonomy (identifiers.org) | `https://identifiers.org/taxonomy:<taxid>` | `https://identifiers.org/taxonomy:9606` |
| NCBI Taxonomy (OBO PURL) | `http://purl.obolibrary.org/obo/NCBITaxon_<taxid>`, or the same with `https://` | `http://purl.obolibrary.org/obo/NCBITaxon_9606` |
| NCBI Taxonomy (NCBI Datasets) | `https://www.ncbi.nlm.nih.gov/datasets/taxonomy/<taxid>/`, with the trailing slash | `https://www.ncbi.nlm.nih.gov/datasets/taxonomy/9606/` |
| NCBI Taxonomy (NCBI browser) | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=<taxid>` | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=9606` |
| ITIS | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=<TSN>` | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=180092` |

The OBO PURL's canonical `http` form is the term IRI that the OBO Foundry and the NCBITaxon
ontology use, and the JSON-LD writers keep it as written; the `https` form, which redirects to the
NCBI Datasets page, is accepted too (maintainer ruling of 2026-12-20). The NCBI Datasets form is
accepted with its trailing slash only, the form NCBI serves, so that one taxon has one spelling
in that form. Other forms, such as `bioregistry.io` or `purl.uniprot.org` URLs, compact
identifiers (`NCBITaxon:9606`) and ITIS LSIDs, are not accepted; research R-03 in
[spec 016](../specs/016-next-major-contracts/research.md) records why.

FHGFF3 ([FHGFF3.md](FHGFF3.md)): a `##species` directive is compared with `taxon.uri` by its NCBI
taxid, which any of the NCBI forms gives; for an ITIS `taxon.uri` the comparison is skipped.

### Material without a species taxid

`taxon.uri` is required, but the taxon need not be a species: name the most specific NCBI
Taxonomy node that is true of the data
([#189](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/189)). For a
metagenome, use the specific metagenome taxon when one exists, for example 408170 "human gut
metagenome" or the general 256318 "metagenome" (both species rank, in the metagenomes division,
under 408169 "metagenomes"). For an environmental sample of unknown origin, NCBI provides 155900
"uncultured organism" and 32644 "unidentified" (both species rank); 12908 "unclassified
sequences" (no rank) covers sequences that cannot be placed. Use these only when no more
specific node applies: a header that names the wrong organism is worse than one that names a
broad node. The taxids were checked against NCBI Taxonomy on 2026-12-20.

## Format rules keyed to the stated version

- R11 ([FORMAT.md](FORMAT.md)): a raw `>` or `@` on a FASTA header line (`;~`) is an error in a
  record that states FHR `"3.0"` or FHP `"2.0"` or later, and a warning in a record that states an
  earlier version or one a reader cannot read as a YAML string of the form `MAJOR.MINOR`. Ordinary `;`
  comment lines are never an error. GFA, GFF3 (FHGFF3) and FHT headers are not affected. Write
  the characters as `\x3E` and `\x40` in a double-quoted YAML scalar.
- R14: enforced by the link pattern above from the new majors; a warning in earlier versions.

## Descriptions and identifiers (no validation change)

- Each contract's `$id` is its versioned w3id URL, `https://w3id.org/fair-bioheaders/<type>/v1.0.0`
  ([#246](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/246)). Released
  bytes keep their legacy `$id`.
- The FHR `vitalStats` descriptions follow the R16 computation wording
  ([#257](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/257)), as the
  LinkML model already did.
- The FHR 2.1 and FHP and FHGFF3 1.1 and 1.2 schemas rejected extension fields in a record that states the
  earlier minor. The new schemas accept only the first minor of each major, so that condition is
  gone; extension fields are allowed in every record they accept.

## What the LinkML models express

The LinkML models state every constraint LinkML can: patterns and `required` through
`slot_usage`, `minimum_cardinality: 1` on the author lists, and type-local subclasses in
`schemas/major.yaml` and `schemas/major-shared.yaml` (`IdentifiedTaxon`, `NamedAuthor`,
`LinkedAccessionID`, `CanonicalDerivedFrom`, `NamedSoftware`, `NamedSource`), because
`schemas/core.yaml` and `schemas/shared.yaml` are also imported by FHT 1.0 and cannot change. Four
things LinkML cannot express are added by `json-schema-generator.py` after generation: `minLength:
1` beside each non-blank pattern, the coupling of an author's `nameType` to its `uri` (an
`if`/`then`), the `schemaVersion` enum, and the line-feed guard of row 16. The generator then checks that the generated schema
carries every rule in the table and fails if the model and the rules disagree. A consumer that
reads only the LinkML models (not the JSON Schemas) therefore misses those four checks.

## Parent links and migration order

An FHP or FHGFF3 file names its parent by the parent's checksum (`derivedFrom[].checksum`, and
FHGFF3's genome link). Migrating an FHR file to `3.0` changes its header and so its checksum, and
the derived files that name it still carry the old value. Migrate parents first: migrate and
re-checksum the FHR file, then update `derivedFrom[].checksum` in each FHP and FHGFF3 file
derived from it (and for an FHP derived from an FHP, its parent first), then migrate and
re-checksum the derived file. A derived file that keeps the old parent checksum no longer matches
its parent: a validator that compares the two reports the link as `not matched`, as for
`examples/fhgff3/stale-parent.fhgff3.gff3` ([FHGFF3.md](FHGFF3.md)).

## Migrating a file

1. Decide whether to move. A file that keeps its earlier citation keeps its outcome; a raw-main
   citation is read as the earlier major with a warning (V8). To silence the warning without
   other changes, cite `https://w3id.org/fair-bioheaders/fhr/v0.8.0` (or the FHP or FHGFF3 URL)
   and keep `schemaVersion`.
2. To move, set `schema` to `https://w3id.org/fair-bioheaders/<type>/v1.0.0` and `schemaVersion`
   to `'3.0'` (FHR) or `'2.0'` (FHP, FHGFF3), quoted in YAML.
3. Fix what the table rejects: name at least one author, give every author a name, add
   `taxon.uri` in an accepted form, match author identifiers to `nameType`, remove blank list
   items, and replace links with other schemes or non-ASCII characters. In FASTA headers (FHR,
   FHP), R11 counts every `>` or `@` on a `;~` line: escape them in values as `\x3E` and
   `\x40` in a double-quoted scalar, write a folded block (`>` or `>-`) as a literal block
   (`|`) or a quoted scalar, and remove or escape the characters in YAML comments.
4. For an FHP or FHGFF3 file, update each `derivedFrom[].checksum` to the parent's current
   checksum, after migrating the parent ([Parent links](#parent-links-and-migration-order)).
5. Recompute the checksum: any change to the header changes it. With the toolkit,
   `bioheaders strip` and `bioheaders combine` do this; see
   [SCHEMA-VERSIONS.md](SCHEMA-VERSIONS.md#migrating-files-that-cite-raw-main-with-schemaversion-1)
   for the commands. A `bioheaders migrate` command is planned in the toolkit (#330 item 11).
