# Deposition strategy for FAIR BioHeaders outputs

This document is the authoritative federation-wide policy for where FAIR BioHeaders
(FH*) intellectual outputs are preserved. It records routing decisions only. It does
not authorize a deposit, DOI reservation, publication, repository staff contact or
external account change.

Operational artifact routing is tracked separately in
[FAIR-bioHeaders-Specification#311](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/311).
The detailed repository, DOI, release and community-membership ledger is tracked in
[FAIR-bioHeaders-Specification#299](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/299).
Use those issues for inventories and status updates; this document defines the
rules that make the inventories comparable.

## Destinations

- **K-REx (Kansas State University)** is the first-choice destination for white
  papers, technical reports, position papers and other grey literature. Confirm
  collection, submission permission, final manuscript/version, rights and the
  persistent identifier actually returned. Do not assume that K-REx issues a DOI.
- **CaltechDATA** is the proposed primary destination for microPublication-linked
  genomic datasets, subject to Caltech Library access, account/community permission
  and workflow agreement. Existing CaltechDATA records and their identifiers are
  retained; do not mint replacement DOIs or duplicate original deposits by default.
- **Zenodo** archives versioned software and specification releases and appropriate
  standalone reusable datasets. Reuse existing concept DOIs and version lineages.
- **Fulcrum** remains a separate stopped lane for books. Books, book-migration
  assessment material and related rights worksheets are not deposited to K-REx,
  CaltechDATA or Zenodo under this strategy.
- **No automatic public deposit** applies to raw review logs, agent transcripts,
  private correspondence, credentials, held files and unpublished reports.

## Routing rules

1. **One primary record per intellectual output.** Link reports, software and
   datasets to one another with accurate related identifiers. Do not duplicate the
   same output across services merely because each service is available.
2. **Preserve identifiers and lineages.** Existing Zenodo concept/version DOIs,
   specification release records, CaltechDATA records and source accessions remain
   authoritative for their versions. Historical records keep their deposited titles,
   creators, licenses and permissions.
3. **Record state precisely.** Distinguish:
   - proposed destination;
   - prepared draft or curated package;
   - uploaded files;
   - published record;
   - accepted community membership.
   A source merge, installed behavior, release, deposit, adoption or deployment
   change is a separate state and must not be conflated with another.
4. **Record exact provenance.** For each selected deposit, retain a manifest with
   exact file names, sizes and digests; source commit, tag, release or accession;
   title, abstract, version and date; creators and ORCIDs with consent; rights and
   license; related identifiers; destination and community; depositor; publication
   state; and backups.
5. **Select meaningful deposit units.** Do not assign identifiers to every fixture,
   schema, snapshot, test vector or agent log. Select reusable datasets and
   scholarly outputs with clear reuse value.
6. **Preserve third-party terms.** Third-party data, inherited feature models,
   upstream notices and publisher restrictions remain governed by their original
   terms unless a maintainer explicitly changes them.

## Toolkit releases and concept DOIs

| Release source | Zenodo concept |
| --- | --- |
| FAIR-bioHeaders-Tools, including the historical FHR File Converter and the Rust core (`core-v*` tags) | [FAIR bioHeader Tools · 10.5281/zenodo.6762547](https://doi.org/10.5281/zenodo.6762547) |
| FAIR-bioHeaders-Tools-Python | [Python toolkit · 10.5281/zenodo.24576019](https://doi.org/10.5281/zenodo.24576019) |

Keep the Tools GitHub release integration connected to the existing toolkit
concept. When citing an individual release, match the full tag and commit to
the published version DOI. The historical toolkit and the Rust core can use
the same numeric version. Before backfilling an earlier release, check both
published records and pending deposits for that exact source. Preserve
historical titles, version DOIs and licenses.
[Maintainer decision in #299](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/299#issuecomment-7486537943).

## Licensing and rights

- MPL-2.0 applies to applicable new software contributions, subject to each
  repository's LICENSE and its historical provenance split.
- ODbL is the project policy for appropriate newly generated project-owned
  datasets or databases. Individual fixtures, schemas and snapshots are not
  automatically databases.
- Neither software nor database policy automatically determines a report's prose
  license or relicenses third-party material. Select report text licenses with the
  authors and confirm rights for each deposit.
- Historical USDA public-domain material, third-party permissions and notices are
  preserved. Do not normalize historical notices to a new license.

## Claude Code skills

In this checkout, use [`/zenodo`](../.agent/.claude/skills/zenodo/SKILL.md) for archive
lookup and authorised deposit workflows, [`/caltechdata`](../.agent/.claude/skills/caltechdata/SKILL.md)
for dataset record and draft workflows, and [`/k-rex`](../.agent/.claude/skills/k-rex/SKILL.md)
for public repository queries and file discovery.

## What this document does not do

- It does not authorize deposits, DOI reservation/registration, publication,
  repository staff contact or external account changes.
- It does not replace #311's operational artifact inventory or #299's Zenodo
  ledger.
- It does not modify schemas, releases, frozen artifacts or held MP-4 material.
- It does not make planned deposits into deposited materials.
