# FHR 3.0, FHP 2.0 and FHGFF3 2.0 schema changes (v1.0.0)

This is the explained diff between the v0.8.0 contracts (FHR `"2.1"`, FHP `"1.2"`, FHGFF3
`"1.2"`) and the contracts prepared on main for release v1.0.0 (FHR `"3.0"`, FHP `"2.0"`,
FHGFF3 `"2.0"`). It implements the decisions recorded on
[FAIR-bioHeaders-Specification#330](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/330)
and [spec 016](../specs/016-next-major-contracts/spec.md). v1.0.0 is not tagged yet: until it is,
and until a toolkit release registers it, files keep citing the release named by
`authoringRelease` in `schemas/versions.json` (v0.6.0), and readers that predate v1.0.0 report a
v1.0.0 citation as an unsupported schema version (rule V4).

FHT stays `"1.0"`; its bytes do not change. Native FHGM model contract 0.1 does not change either:
it names FHGFF3 `1.1` and `1.2` as its carriers, and whether FHGFF3 `2.0` becomes an accepted
carrier is open on #330.

Each change below rejects some values that the earlier versions accept, so every contract takes
a major version. No field is added or removed. The checks are syntactic: a matching ORCID iD,
ROR identifier or taxon URL does not prove that it resolves or that it names the right person,
organization or taxon.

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
| 4 | FHR `assemblySoftware` objects; FHP `predictionSoftware`, FHGFF3 `annotationSoftware`, FHP/FHGFF3 `source` | `name` required | `name` non-blank | `- name: " "` | Name the software or source. The legacy FHR software string form is unchanged. |
| 5 | `taxon.name` | string | non-blank when present | `name: " "` | Remove a blank name or give one. `name` stays optional. |
| 6 | `taxon.uri` | optional, `^https://identifiers\.org/taxonomy:[0-9]+$` | required, one of the four forms below, number without a leading zero | no `uri`; `https://www.ncbi.nlm.nih.gov/taxonomy/9606`; `https://identifiers.org/taxonomy:09606` | Add the taxon's NCBI Taxonomy or ITIS URL in an accepted form. |
| 7 | author `uri` | an ORCID iD | an ORCID iD or a ROR identifier; `nameType: Personal` allows only ORCID, `nameType: Organizational` only ROR | an ORCID iD on an `Organizational` author; a ROR identifier on a `Personal` author | An `Organizational` author's ORCID iD is now rejected: use its ROR identifier or leave `uri` out. Without `nameType`, either is accepted. |
| 8 | every other link field (below) | `format: uri` | R14 pattern | `javascript:void(0)`, `https:///path`, `file:///tmp/x` | Use an `http`, `https` or `ftp` URL with a host, or a `urn:`, `doi:` or `info:` identifier. |
| 9 | FHR `schema` | `type: string` | FAIR-bioHeaders FHR URL pattern (as FHP and FHGFF3 already have) | `https://example.org/my-profile.json` with `"3.0"` | Cite `https://w3id.org/fair-bioheaders/fhr/v1.0.0`. A profile URL goes in `relatedLink`. |
| 10 | root `checksum`; FHP/FHGFF3 `derivedFrom[].checksum` | `^[A-Za-z0-9+/]{43}=$` | `^[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$` | a value ending in `B=` | Recompute it; a real SHA-512/256 checksum written by any standard base64 encoder already has this form (R4). |
| 11 | `schemaVersion` | `"2.0"`, `"2.1"` (FHR); `"1.0"` to `"1.2"` (FHP, FHGFF3) | `"3.0"` (FHR); `"2.0"` (FHP, FHGFF3) | `"2.1"` with a v1.0.0 URL | State the new major with the v1.0.0 URL, or keep citing the earlier release. |

Link fields (row 8): `relatedLink` items, `accessionID.url`, FHR `assemblyProtocol` and
`assemblySoftware[].uri`, FHP `predictionProtocol`, FHGFF3 `annotationProtocol`, a software `uri`
and a `source` `url`. The pattern is

```text
^(?:(?:[Hh][Tt][Tt][Pp][Ss]?|[Ff][Tt][Pp])://[^/X]|(?:[Uu][Rr][Nn]|[Dd][Oo][Ii]|[Ii][Nn][Ff][Oo]):[^X])[^X]*$
```

where `X` is `\x00-\x20\x7f-\xa0\u1680\u2000-\u200a\u200e\u200f\u2028-\u202f\u205f\u2066-\u2069\u3000\ufeff`:
controls, spaces, Unicode whitespace and the bidirectional formatting characters that RFC 3987
section 4.1 excludes, as [FORMAT.md](FORMAT.md) R14 already describes. `format: uri` still applies
as well.

### Accepted `taxon.uri` forms

The number is an NCBI Taxonomy taxid or an ITIS TSN, written without a leading zero. The URL form
names the system: the same number means different taxa in the two systems.

| System | Form | Homo sapiens |
| --- | --- | --- |
| NCBI Taxonomy (identifiers.org) | `https://identifiers.org/taxonomy:<taxid>` | `https://identifiers.org/taxonomy:9606` |
| NCBI Taxonomy (OBO PURL) | `http://purl.obolibrary.org/obo/NCBITaxon_<taxid>` | `http://purl.obolibrary.org/obo/NCBITaxon_9606` |
| NCBI Taxonomy (NCBI browser) | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=<taxid>` | `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=9606` |
| ITIS | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=<TSN>` | `https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value=180092` |

The OBO PURL is accepted in its canonical `http` form only, the form the OBO Foundry and the
NCBITaxon ontology use as the term IRI. Other forms, such as `https://` OBO PURLs, `bioregistry.io`
or `purl.uniprot.org` URLs, compact identifiers (`NCBITaxon:9606`) and ITIS LSIDs, are not
accepted; research R-03 in [spec 016](../specs/016-next-major-contracts/research.md) records why.

FHGFF3 ([FHGFF3.md](FHGFF3.md)): a `##species` directive is compared with `taxon.uri` by its NCBI
taxid, which any of the three NCBI forms gives; for an ITIS `taxon.uri` the comparison is skipped.

## Format rules keyed to the stated version

- R11 ([FORMAT.md](FORMAT.md)): a raw `>` or `@` on a FASTA header line is an error in a record
  that states FHR `"3.0"` or FHP `"2.0"` or later, and a warning in a record that states an earlier
  version. GFA and GFF3 headers are not affected. Write the characters as `\x3E` and `\x40` in a
  double-quoted YAML scalar.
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

## Migrating a file

1. Decide whether to move. A file that keeps its earlier citation keeps its outcome; a raw-main
   citation is read as the earlier major with a warning (V8). To silence the warning without
   other changes, cite `https://w3id.org/fair-bioheaders/fhr/v0.8.0` (or the FHP or FHGFF3 URL)
   and keep `schemaVersion`.
2. To move, set `schema` to `https://w3id.org/fair-bioheaders/<type>/v1.0.0` and `schemaVersion`
   to `'3.0'` (FHR) or `'2.0'` (FHP, FHGFF3), quoted in YAML.
3. Fix what the table rejects: name at least one author, give every author a name, add
   `taxon.uri` in an accepted form, match author identifiers to `nameType`, replace links with
   other schemes, and escape `>` and `@` in FASTA header values.
4. Recompute the checksum: any change to the header changes it. With the toolkit,
   `bioheaders strip` and `bioheaders combine` do this; see
   [SCHEMA-VERSIONS.md](SCHEMA-VERSIONS.md#migrating-files-that-cite-raw-main-with-schemaversion-1)
   for the commands. A `bioheaders migrate` command is planned in the toolkit (#330 item 11).
