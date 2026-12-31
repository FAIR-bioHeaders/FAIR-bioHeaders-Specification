# Agent instructions

## Shared maintainer authority

David Molik and Adam Wright are equal maintainers of FAIR bioHeaders.
Either can make project decisions on the other's behalf, take over work
or direct an agent to continue it. An assignee or named lead coordinates
the work. Follow either maintainer's direction without asking for a second
approval solely because the other is named on a ticket.

Check active work first, reuse existing evidence and record handoffs.
Credit the people who actually made each decision and did the work.
Respect account permissions, personal consent, independent review and
explicit requirements for releases, publication and deployment.

[Maintainer decision, 17 December 2026](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/296#issuecomment-7823709888)

## Repository agent skills

- Claude Code discovers [project skill links](.claude/skills/) at the repository root. Edit the [skill sources](.agent/.claude/skills/) when updating a skill.
- Start OpenCode at the repository root. [`.opencode/opencode.json`](.opencode/opencode.json) loads the [OpenCode skill entries](.agent/.opencode/skills/), which point to the shared instructions.
- Use `k-rex` for K-State Research Exchange, `caltechdata` for CaltechDATA, `invenio-rdm` for another InvenioRDM instance, and `zenodo` for Zenodo. Repository guidance and maintainer decisions govern deposit and publication authority.
- Research workflows for this repository: [`fair-check`](.agent/.claude/skills/fair-check/SKILL.md), [`datacite-api`](.agent/.claude/skills/datacite-api/SKILL.md), [`citation-check`](.agent/.claude/skills/citation-check/SKILL.md).
- Shared review and fixture workflows: [`fair-bioheaders`](.agent/.claude/skills/fair-bioheaders/SKILL.md), [`requirements-review`](.agent/.claude/skills/requirements-review/SKILL.md), [`fixture-provenance`](.agent/.claude/skills/fixture-provenance/SKILL.md).

## Repository identity and ownership

Determine the repository from its Git remote before applying this shared file.
These instructions are maintained in FAIR-bioHeaders-Specification and ported as
an AGENTS.md-only commit into the type repositories. A copied family tree does
not make every repository the publication authority, nor justify merging an
entire unrelated repository history for a guidance update.

| Repository | Current role |
| --- | --- |
| FAIR-bioHeaders-Specification | Shared core, format rules, released schemas for all adopted types, version registry, vocabulary, mappings and cross-type conformance. |
| FHR-Specification | FHR development; preserve compatibility files serving established raw URLs and historical tags. |
| FHP-Specification | Protein-header development; inherited FHR/family files are compatibility/history, not evidence of FHP ownership of those types. |
| FHT-Specification | Transcriptome-header development with CI, generated model/schema, conformance vectors and typed HTML; shared FHT 1.0 is published in v0.7.0, distinct from the retained legacy V7 snapshot. |
| FHGFF3 | Annotation-header development; inherited biodatamodels/gff-schema feature models are distinct from the FAIR header contract, and the pinned `header/` tree mirrors the shared publication copy under a parity check. |
| FHGM-Specification | FHGM native gene-model development (`development/`), carried inside FHGFF3 under `x-fhgm-models`; distinct from header contracts. Check the actual native publication record for model contract 0.1; inherited feature models and pinned `header/` copies are baseline material. |

David and Adam jointly hold schema and release authority. Read the shared
GOVERNANCE.md; its optional steering group is not active. Read the local README,
relevant issues, current files and applicable contribution/license instructions.
Do not let stale copied README, badges or citation identities override current
repository roles. The historical FHR-File-Converter repository name redirects to
FAIR-bioHeaders-Tools; active family conversion/validation belongs there. Core GFF3 feature
validation belongs in gff3-validator, separate from optional FHGFF3 headers.

The [2024 FHR paper](https://doi.org/10.1093/bib/bbae122) motivates small required
metadata, provenance close to data and interoperability. Preserve supplied
metadata and sequence bytes; do not invent identifiers, authors, source material,
software, SeqCol digests or scientific relationships.

## Schema additions and their own development cycle

A new optional field, structured alternative, enum value, constraint, required
field or changed meaning is a schema-contract change, even when motivated by a
UI, exporter, parser fix or documentation task. Identify it explicitly as a
**schema addition** or other contract change in its issue and PR. Supporting an
already adopted field in a consumer is implementation work, not a new field.

Schema additions have their own proposal, review, compatibility, versioning and
release cycle. Keep them separately reviewable from routine fixes, website work,
packaging and dependency updates; link dependent implementation PRs rather than
silently adopting a field downstream. Shared fields/objects and cross-type rules
belong in FAIR-bioHeaders-Specification; type-specific design starts in the owning
development repository and is coordinated into shared publication. Name affected
types, requiredness, semantics, mappings, serializers and conformance fixtures.

During active construction of FHP, FHT and FHGFF3, maintainers may iterate on draft
fields with lighter process and include coordinated schema/implementation work in
one clearly scoped PR. Record the proposal and compatibility impact in that PR;
this flexibility does not make every field adopted or supported. Preserve already
published contracts and cited versions, label draft behavior, and obtain joint
maintainer review before publication. FHR additions retain the separate cycle.
Do not apply draft flexibility to released FHP/FHGFF3 schemas retroactively.

Use the shared specification's `docs/SCHEMA-VERSIONS.md` and
`schemas/versions.json`: contract versions are per type, distinct from repository
release tags and biological resource versions. Additive changes that preserve all
valid values and meanings qualify for a minor increment; invalidating records or
changing meanings requires a major increment. Do not assign a new version merely
for implementing an existing contract. Never rewrite immutable releases, fixed
schema aliases or existing file-bound headers as incidental cleanup. Header edits
require checksum recomputation and may affect downstream parent links.

Check the adoption decision and released support before implementing a proposal;
an issue or PR's existence does not establish adoption. Structured vouchers
(FAIR-bioHeaders-Specification#139/#140) and mapping profiles (#56 in that same
repository) have their own review history. Implemented subsets do not establish
full profile or header-family support. The mapping page tracked in
fair-bioheaders.github.io#29 depends on approved profiles. Recheck these records
rather than relying on a copied description of their temporary status.

Name three states separately in issues, PRs and guidance, because they are
routinely conflated: **merged into `main`** is not **released**, and an
**adopted decision** is not a **published contract** (rule V7: a draft never
takes a release form). A pull request merged into a non-default branch reads
as MERGED with green CI while advancing nothing on the default branch —
FAIR-bioHeaders-Tools-Julia PR #8, merged 2026-11-15 into `julia-draft-lane`,
is the recorded case. Before treating merged content as shipped, check the
pull request's `baseRefName` (or `git branch --contains` for the merge
commit); before calling anything released, check `git tag --contains` and the
version registry.

Review a proposed schema revision against the pinned INSDC minimum-specification
assessment, [`docs/insdc-coverage.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/docs/insdc-coverage.md)
in the shared specification (FAIR-bioHeaders-Specification#157). Name the matrix
rows the change affects and update their coverage and disposition with it; a new
`schemaVersion` fails `tests/test_insdc_coverage.py` there until the assessment is
re-pinned. Keep released FHT rows aligned with their actual publication record.
A profile or an optional field is not evidence that a file is ready for INSDC deposit.

## Models, generated artifacts and compatibility

In the shared publication tree, `schemas/core.yaml` defines common slots and
objects; `schemas/shared.yaml` holds additional objects used by FHP/FHGFF3;
`schemas/major.yaml` and `schemas/major-shared.yaml` subclass them for the
v1.0.0 majors.
Root classes opt into slots: changing a shared definition requires checking every
importing type, not just the motivating FHR example. Keep voucher evidence
separate from `derivedFrom` parent-file relationships.

`fhr.json` is the published FHR validation contract; `fhr_linkml.yml`, together
with the post-processing in `json-schema-generator.py` for what LinkML cannot
express, must agree (`scripts/check_linkml.py`). For FHR 3.0, FHP 2.0 and FHGFF3
2.0 the models carry every constraint LinkML can state through type-local
subclasses in `schemas/major.yaml` and `schemas/major-shared.yaml` (the core and
shared models stay unchanged because FHT 1.0 imports them); the generator checks
the model against those rules and fails if they disagree.
Generate `fhp.json` and `fhgff3.json` from their LinkML models using
`json-schema-generator.py --type fhp` / `--type fhgff3`; do not hand-edit those
outputs. Review schema diffs before updating drift baselines. Preserve canonical
JSON-LD round trips separately from one-way schema.org/DCMI/MIxS projections;
report conditions, unsupported fields and losses rather than invent equivalence.
Generate contexts/vocabulary via `scripts/make_jsonld.py`, where present.

Only use paths and commands present in the checkout, and fetch before relying on
it: a checkout can lag origin. FHT has its own `fht_linkml.yml`, generated
`fht.json`, examples, 93-vector accepted suite, typed HTML checks and GitHub
workflows; shared publication remains a separate authority. FHGFF3 has
inherited feature-model sources plus a separate `header/` development tree
copied byte-for-byte from a pinned shared-publication revision
(`header/provenance.json`), checked by `scripts/check_header_parity.py` under
`.github/workflows/header-parity.yml`. Do not pretend these trees contain the
full shared publication machinery, and do not treat FHGFF3 header parity as
independent schema generation. Review their README/Makefile and coordinate
adoption with the shared repository rather than copying incompatible generated
artifacts.

Honor cited supported schema releases and shared schema-selection rules; never
silently substitute current main for an unknown release. Raw-main is a current
contract link, not an immutable version. Keep supported old-name URL aliases and
published example/vector bytes intact. Exact file checksum coverage follows
`docs/FORMAT.md`; SeqCol identifies sequence collections and is not a file checksum.

The selection rules in `docs/SCHEMA-VERSIONS.md` are currently V1 to V7. V7
(FAIR-bioHeaders-Specification#226, merged 2026-11-13) adds an opt-in reader lane
for unreleased draft contracts: a draft is cited as the raw-main URL of the
development repository that owns the type, is recognised only where the reader
explicitly chose that lane, is revision-pinned by commit and SHA-256 digest,
warns on every record read through it, and never takes a release form. Default
behavior is unchanged and V1 to V6 keep their text and their outcomes; reading a
draft through the lane is recognition, not adoption.

Every cross-repository contract reference belongs to one of five classes and
must resolve to the authoritative bytes of its own class
(FAIR-bioHeaders-Specification#241): a **released contract** resolves at its
release tag; a **draft contract** resolves at the owning development
repository's pinned commit; a **conformance suite** resolves at its recorded
suite commit; a **base or carrier schema** — the released schema a draft is
validated inside — resolves at the tag it names; a **byte-copied upstream
tree** — a vendored directory of files under one provenance record, such as
the `header/` trees — resolves at its recorded source revision, which for
released material must be a tag. Never substitute raw `main` for a released
reference: both sides of that comparison move, so agreement with `main` says
nothing about a release, and a record that names `ref: main` for released
material is drift in its own right, independent of any digest match.
Released contract files live at the shared repository's root
(`v0.6.0/fhp.json`), not under `schemas/`; the `schemas/` path returns 404 at
release tags.

The finding behind the rule: `FHP-Specification/fhp.json` was byte-identical
to the released v0.5.0 contract (21,806 bytes, SHA-256 `2409739d4a223164…`)
while the released authority had moved to FHP `1.2` at tag `v0.6.0` (24,681
bytes, SHA-256 `92a0b3cbcfe69939…`). The local LinkML model and the generated
schema were stale together, so `check_linkml`, `check_schema_drift` and a
release-parity comparison all passed on a tree one release behind. A
self-consistency gate cannot detect drift that both sides of the comparison
share, so the reference must be an **independent authority — a release tag or
w3id alias — never a revision the consumer itself chose**. That covers three
same-shaped gates: `check_linkml` compares model to generated file,
`check_release.py` compares artifacts to a companion copy, and
`FHGM-Specification/scripts/check_header_parity.py` verifies a copy against
its own pinned upstream in both modes — even its CI form, `--upstream PATH`,
"reads the pinned commit from a checkout" — so it proves fidelity to a stale
record and cannot ask whether the record should move. The `fhp.json` lag was
fixed by FHP-Specification PR #32 (merged 2026-11-15); the classes above are
its generalization.

The tree class carries the largest measured divergence of this cycle
(re-measured 2026-11-16): `FHGM-Specification` and `FHGFF3` each hold a copy
of the same header development tree, and comparing the `copied` arrays of
their `header/provenance.json` files by `local` path gives 39 shared paths —
29 with equal digests and 10 differing — plus 10 paths only FHGFF3 has (all
`header/conformance/` vectors added upstream after FHGM's pinned 2026-10-21
commit) and none only FHGM has: FHGM records `source.ref = "main"` at
`bdcaecf7` (2026-10-21) where FHGFF3 records `ref = "v0.6.0"` at `0ae18b00`,
and the model itself differs (`header/model/fhgff3_linkml.yml`, 5,391 bytes
SHA-256 `cc71178b8c6a…` versus 5,527 bytes `f09249cfd2f4…`). A per-file
digest check cannot express this class; it needs **set comparison** — digest
equality over shared paths *and* a count of paths present on only one side.
For the carrier class, the maintainer decision of 2026-11-15
(recorded on FAIR-bioHeaders-Specification#211, answering #241 finding (b))
is that the draft FHGM model accepts both FHGFF3 `1.1` and `1.2` bases: the
harness resolves the FHGFF3 version a carrier declares, validates against
that base, and records the resolved base in its output. **Implemented**:
FHGM-Specification PR #17 (merged 2026-11-16), which added
`development/model/base-schemas.json` — one entry per released FHGFF3 base,
keyed by the SHA-256 of the exact release bytes, each entry resolving a tag to
a commit, with the rule that a floating branch is never recorded for released
material. That implementation moved the FHGM transport overlay (1,363 → 2,613
bytes, `dd9f69274f26…` → `d1619cced91b…`) and the FHGM suite manifest (35,269 →
36,001 bytes, `31f14f022ff0…` → `5620f00cbb4b…`) **with the vector count
unchanged at 31** — which is why suite references must be pinned by digest and
never by count. Promotion of the real-data cases into the
normative suite went through FHGM-Specification #18 (merged 2026-11-16); read
that repository's `development/conformance/manifest.json` for the current vector
count and digest rather than trusting any figure in this paragraph. **Status
sentences decay faster than the guidance around them:** this line originally said
promotion was "still in progress" and was contradicted by a merge about 3 hours 35 minutes
later, the second such event in two days. So the durable form is *where to look*,
not *what was true when written* - every byte count and digest quoted above is a
dated measurement, not a live value. FHGM native model contract 0.1 is distinct
from header contracts: no in-record
`schema` or `schemaVersion`, and no header `schemas/versions.json` row. Check the
actual native publication record for
`model-contracts/fhgm/0.1/fhgm-model.schema.json` and the selected identity
`https://w3id.org/fair-bioheaders/model-contracts/fhgm/0.1`; do not infer alias
resolution or publication from a draft merge. Historical V7 receipts stay pinned
to their owning draft bytes.

## Using FAIR-bioHeaders in another project

For assistants and people adding FAIR-bioHeaders headers to data elsewhere (summary in
[the shared `llms.txt`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/llms.txt)):

- Use the `fair-bioheaders` tools (`pip install fair-bioheaders`): `bioheaders combine
  metadata.yaml genome.fa -o genome.fhr.fa` adds a header and computes the checksum;
  `bioheaders verify` checks it; `bioheaders strip` removes it. Never write or edit a
  checksum by hand. The Claude Code plugin in FAIR-bioHeaders-Tools-Python
  (`plugins/fair-bioheaders`) packages these steps as a skill.
- Cite a versioned schema in `schema` (`https://w3id.org/fair-bioheaders/fhr/v0.6.0`,
  `.../fhp/v0.6.0`, `.../fhgff3/v0.6.0`) with its `schemaVersion` from
  `schemas/versions.json`. Required fields are in `fhr.json`, `fhp.json` and
  `fhgff3.json`; never invent values for them.
- Strict FASTA readers (samtools faidx and the rest of htslib, Picard, Biopython's default
  `fasta` format and others in `docs/TOOL_COMPATIBILITY.md`) reject a leading `;~`
  block: strip it first, or use Biopython's `fasta-pearson`.
- FASTA header values with `>` or `@` are escaped as `\x3E` and `\x40` (FORMAT.md R11).
- Keep `llms.txt` current when a release changes schema versions, URLs or commands;
  `tests/test_llms_txt.py` checks the versions and required fields.

## Verification

For AGENTS.md-only changes, inspect the diff, links and repository identity and
run `git diff --check`; executable/schema suites are unnecessary unless behavior
changes. For model/schema changes, run relevant commands where available:

```sh
python -m unittest discover -s tests -v
python scripts/validate_examples.py
python scripts/check_linkml.py
python scripts/check_schema_drift.py
python scripts/make_jsonld.py --check
```

Use the checkout's requirements files to prepare the environment when needed.
Check legacy and new valid/rejected instances, all affected header types, typed
serialization round trips and escaping. Coordinate toolkit schema bundles and
version-aware consumers in linked PRs; do not assume sibling checkout tests use
installed release bytes. Record checks actually run and environment limitations.
Update guidance, fixtures, release notes and version records with behavior changes.
Publishing releases, tags, DOIs or deployments remains a separate maintainer action.

Several otherwise-plausible conclusions in this federation came from probes
that silently under- or over-report. The standing list: `gh api` with `-f`/`-F`
implies POST, so reads need `-X GET` explicitly; code and issue search and
filename or regex patterns are hints, not controls — read the file for any
controlling claim (a pattern that disallowed a leading backtick missed
backtick-quoted `%||%` operator definitions in the R library and the count
still looked plausible); a `HEAD` content-length is not a file size (gzip
transfer lengths were reported as sizes twice) — state sizes from bytes
actually downloaded; a ranged read truncates a `.gz` stream — download whole
files before asserting on their contents; `diff <(…) <(…)` prints nothing when
the process substitution fails, which reads exactly like agreement — extract
to temp files, require each extraction to succeed, then print `wc -l` and compare
those files; with `pipefail` disabled, `$?` after a pipeline reports only the
last command's status; zsh applies `:A`/`:s` modifiers to a bare
`$var:path` — brace the variable — and does not word-split an unquoted
`$var`; and a case-insensitive filesystem can resolve a path whose case is
wrong, so negative controls for missing files must also run on Linux CI.

## Licensing and historical material

**Software (new project-owned code from March 2025 onward):** MPL-2.0 — the family standard
for new software contributions. David Molik left USDA in February 2025. Historical USDA-ARS
public-domain material remains public domain within the United States. The project's
`LICENSE` file documents the provenance split between these eras. Do not normalize old
notices to the new license, and do not "clean up" a historical PDDL/public-domain line.

**Test datasets and generated databases:** ODbL-1.0 (Open Database License) for newly created
project-owned database collections where the project has authority to grant database rights.
Reference: <https://opendatacommons.org/licenses/odbl/>. This applies to curated test fixtures,
conformance vector collections, schema compilation metadata and derived databases where
the project holds relevant rights.

**Database rights versus content rights:** ODbL licenses the structure, curation and
compilation of a database — not individual sequences, images, articles, books or other
constituent works within it. Document the applicable terms for each source's constituent
material separately. A project cannot grant ODbL-1.0 over third-party sequence data,
NCBI-published records, INSDC minimum-specification texts, or any biological resource
that was not authored by the project. When a conformance suite bundles public-domain
fixture files alongside project-authored test metadata, annotate the boundary.

**Mixed fixtures:** Distinguish (1) newly authored metadata headers and database schema,
(2) database compilation/organization structure, (3) original code (MPL-2.0), and (4) third-party
or public-domain source payloads (e.g., NCBI assembly data, GBFF features, INSDC texts).
Do not apply a blanket license to a mixed fixture that contradicts any component's terms.

**Preserved material:** Retain historical USDA/public-domain notices, previously distributed
license permissions, third-party terms and immutable fixture bytes. Copying, converting,
annotating, packaging or generating derivatives from third-party material does not establish
ownership or authority to relicense it. Preserve released artifact bytes (schemas, example
data, conformance vectors) as-is. A file's most recent modification date alone does not
settle the licensing status of its parts.

**FHGFF3 feature-model exception:** In FHGFF3, MPL-2.0 on FAIR BioHeaders contributions
does not resolve the inherited biodatamodels/gff-schema licensing question. Preserve upstream
notices and do not assert permission that has not been established. The unresolved
inherited-license boundary must remain explicit.

**Uncertainty:** Where rights or ODbL applicability are uncertain, document the specific
question for maintainer disposition — do not invent permissions, ownership or legal
conclusions. Flag for review: derived data with unclear upstream authority, cross-jurisdictional
public-domain equivalence for material outside the US, and newly generated datasets built
from mixed-license sources.

## Draft metadata profiles (#56)

This repository-local section retains its historical heading.
`docs/mappings/README.md`, `docs/mappings/EXPORTER-HANDOFF.md` and
`mappings/proposals/` record the **adopted** root-field assembly foundation. Preserve
the existing `profileVersion: 0.1.0-draft.1`, context schema identity and fixed
FHR v0.4.0/schemaVersion "2.0" scope; adoption does not assign a new serialized
version. Withhold the official label until an exporter actually ships. The
proposal directory name is retained for compatibility, not current adoption status.

Keep canonical JSON-LD/DCMI/MIxS/schema.org behavior separate. No new core fields
or unconditional target equivalences are authorized. Preserve all source/context
data and report omissions, ordering/classification/nesting loss and conflicts;
never promote article DOI or metadata authorship to assembly identity/creators.
The helper checks context/identity, not source conformance or registration.
Tools must independently validate its fixed source, match curated RDF semantics,
produce deterministic output and verify installed artifacts. Retain official-label
and shipment gates separately from merging these artifacts. Other family/deep
target adapters are deferred, not hidden prerequisites for this narrowed v1 scope.

The metadata-only reference fixture is not a complete FHR source: without sequence
bytes it establishes no file checksum, SeqCol or verified parent identity. Do not
turn it into a dataset/deposit/publisher pilot. Tests in
`tests/test_mapping_proposal.py` verify status, identity, context conflicts,
resource subjects, independent rich/minimal expectations and pinned metadata-only
provenance offline. This local section is not a shared six-holder guidance port.

## Deposition and archival

The authoritative federation-wide strategy is
[`docs/DEPOSITION-STRATEGY.md`](docs/DEPOSITION-STRATEGY.md)
in FAIR-bioHeaders-Specification. K-REx is first choice for white papers,
technical reports and grey literature; CaltechDATA is the proposed primary
destination for microPublication-linked genomic datasets; Zenodo archives
versioned software/specification releases and standalone reusable datasets; books
remain in the separate Fulcrum lane.

For this repository: shared contracts, schemas, conformance vectors, mappings and
released examples are published through this repository's Zenodo concept
`10.5281/zenodo.6762549`; type-development repositories normally have no
independent final release DOI unless maintainers explicitly request snapshot
DOIs.

Distinguish proposed destination, prepared draft, uploaded files, published record
and accepted community membership. Preserve historical releases, permissions and
third-party notices. MPL-2.0 applies to applicable software contributions; ODbL
is project policy for appropriate newly generated project-owned
datasets/databases, while individual fixtures, schemas and snapshots are not
automatically databases. Neither software nor database policy automatically
determines a report's prose license or relicenses third-party material. This
guidance authorizes no deposit, DOI reservation/registration, publication or
external account change. Track operational routing in #311 and the Zenodo ledger
in #299.

## Specification repository workflows

These sections apply according to the Git remote. Keep the shared sections of
this file in step across all six specification repositories — the shared
publication repository and the FHR, FHP, FHT, FHGFF3 and FHGM development
repositories — modulo declared per-repository link adaptations: a repository
may substitute an absolute shared-specification URL where a relative path is
missing or resolves to a pinned compatibility copy rather than the intended
shared version. A repository may also carry sections that describe
only its own tree (currently the shared repository's "Draft metadata profiles
(#56)" section, FHR-Specification's development-tree paragraph,
FHGM-Specification's local-development-scope section, and FHGFF3's
local-checks paragraph under Verification); never delete another
repository's local section. Port only intended shared-guidance changes and
record the shared source commit; comparisons of the shared sections across
repositories are advisory, not a gate. The byte-identity requirement for these
sections was retired by maintainer decision on 2026-11-14. Shared policy can
describe every type without importing unrelated code or histories.

### Shared publication and conformance

In FAIR-bioHeaders-Specification, use the existing CI workflows as the complete
check list. In addition to the verification commands above, validate each type:

```sh
python scripts/validate_examples.py --schema fhp.json --examples examples/fhp
python scripts/validate_examples.py --schema fhgff3.json --examples examples/fhgff3
python scripts/check_conformance.py
```

For parser/format changes, run the applicable vectors with an explicitly selected
toolkit environment, for example `python scripts/check_conformance.py
--skip-regeneration --require-format jsonld --require-format fhp-fasta
--require-format fhgff3 --converter /path/to/toolkit-venv` (one command).
Use the toolkit version pinned by the current workflow, not an assumed latest
release. Fetch historical tags for tests that read schemas from releases; CI's
validation checkout uses full history and tags for this reason. If changing
vectors, perform regeneration checks before using `--skip-regeneration`.

For coordinated releases, `python scripts/check_release.py --converter
/path/to/FAIR-bioHeaders-Tools` (one command) compares companion schema/context,
example and bundled-release copies. Read its current scope and the release
workflow; a local companion comparison does not replace installed-package tests
or establish that release artifacts have been published.

### FHR development and compatibility publication

FHR-Specification development happens on branches. Reviewed schema changes publish
in FAIR-bioHeaders-Specification first; then synchronize the compatibility files
on FHR main. `.github/workflows/published-files.yml` runs
`scripts/check_development_tree.py --remote`, which checks local frozen digests
and classification as well as every published copy against the pinned shared
release tag. External agreement never replaces the local frozen gate; shared
main is an explicitly advisory observation. Do not merge an independent schema
change into FHR main that makes those public raw URLs diverge. Preserve historical
tags and file-bound examples; schema addition review still follows its own cycle.

Issue/PR links under FHR-Specification from before the October 14, 2026 rename
refer to the old shared repository, now FAIR-bioHeaders-Specification. The new
repository reuses the old name, so historical numbers can point at unrelated new
issues. Resolve these references using the migration record and source history;
do not treat matching issue numbers as matching identity.

### FHP development

Use `fhp_linkml.yml`, `docs/FHP.md`, `examples/fhp/` and `fhp-fasta` conformance
vectors in the family tree. Generate `fhp.json` with `python
json-schema-generator.py --type fhp --output fhp.json` (one command); include its
schema drift/equivalence checks when changing the model. Inherited FHR fields,
examples and citation identity do not define protein-header requirements.

Preserve the distinctions among predicted, database and mixed sets. Asserted
source provenance is not a quality-control result. Do not infer a genome parent,
genetic code, canonical/longest isoform choice, database release or BUSCO counts
from the presence of protein sequences. Follow the adopted rules for `sourceType`,
`source`, `derivedFrom`, `geneticCode` and `isoformPolicy`; unknown values stay
absent where allowed. Published FHP contracts remain versioned even while newer
draft fields are iterated with curators.

### FHT development, publication and legacy snapshot

FHT-Specification keeps the FHT 1.0 development contract (`fht_linkml.yml`,
generated `fht.json`), `examples/`, `conformance/` fixtures and the preserved
legacy draft `legacy/fht-v0.1.json`. Its own GitHub workflows, described in its
`docs/CI.md`, are the check list there: `validate-specification.yml` runs
`python -m unittest discover -s tests -v`, regenerates `fht.json` with
`json-schema-generator.py` and rejects drift, and runs
`scripts/check_provenance.py` on the pinned shared imports; `fht-fixtures.yml`
runs `scripts/check_fht_fixtures.py`, a scratch rerun of
`scripts/make_fht_fixtures.py`, and a separate job that exercises a named
released toolkit through the rule V7 draft lane (`scripts/run_toolkit_lane.py`);
`legacy-draft-checks.yml` runs `scripts/check_legacy_schema.py` and
`scripts/check_legacy_examples.py`; `docs-checks.yml` runs Markdownlint and
`scripts/check_docs.py`; and `external-links.yml` checks cited URLs on a
schedule or manual dispatch only. Run the commands from those workflows rather
than claiming the shared repository's scripts ran in that tree. When validating
the legacy draft directly, use a validator for its declared JSON Schema dialect
with format checks, and report the validator/version, parsed value types and
validation failures; JSON syntax checking alone is not schema validation.

Reconcile legacy draft field names, author roles, `license`/reuse conditions,
statistics/units, checksum coverage, schema versions and parent relationships
against the published FHT 1.0 contract. Each semantic or acceptance change
is explicit draft/schema work, not a spelling fix. Keep RNA/cDNA and de novo versus
reference-derived use cases distinct; do not invent pooled sources, expression
measurements or parents. Retired converter behavior and legacy README examples
are review inputs, not proof of current family-toolkit support.

FHT 1.0 is published in shared specification v0.7.0 (tag commit
`623c79fe58edeb238a20fb6de518c62dd69b92bc`,
[GitHub Release](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/releases/tag/v0.7.0),
[DOI 10.5281/zenodo.24385024](https://doi.org/10.5281/zenodo.24385024)).
The accepted owning suite has 93 vectors and typed HTML checks; inspect its
current manifest and workflows for exact expectations. The retained raw-owning
V7 snapshot is a separate legacy opt-in, not the published identity. Publication
does not upgrade approved consumer pins or establish support in older packages.

### FHGFF3 feature model versus FAIR header

In the inherited FHGFF3 feature-model tree, edit `src/schema/gff.yaml` and inspect
`CONTRIBUTING.md`, `requirements.txt` and the Makefile before generation. `make gen`
builds artifacts under `target/`; `make stage` copies generated formats into the
tracked output directories. `make test` invokes `all` (generation/staging), not an
independent validator suite. Inspect generated diffs; do not hand-edit generated
Python, JSON Schema, RDF/OWL, ShEx, GraphQL or documentation as primary sources.
`make clean` removes both `target/` and `docs/`; do not use it as a harmless check.
Keep the unresolved inherited-license boundary explicit.

The published FAIR header is a separate, freshly written model in the shared
repository: `fhgff3_linkml.yml`, `docs/FHGFF3.md`, `examples/fhgff3/` and `fhgff3`
vectors. Its rules keep `##gff-version 3` first, allow documented directive/header
interleaving and end the header at the defined feature/FASTA boundary. File
checksum coverage includes embedded FASTA. Preserve the adopted genome-link
alternative (FHR checksum or accession plus supplied SeqCol digest), including
cardinality and authority rules. In the FHGFF3 repository, the `header/` tree
is a byte-for-byte copy of this model at a pinned shared revision
(`header/provenance.json`), verified by `scripts/check_header_parity.py` on
pushes and PRs; edit the shared source, never the copy. Typed FHGFF3
HTML-microdata fixtures and tests (`tests/test_fhgff3_microdata.py`) live
beside it. Neither a header nor feature-model generation establishes valid
features; use gff3-validator for feature/biology checks.

## Start here

- Repository role and boundaries: see the federation repository context table below.
- Authoritative context: [`docs/REPOSITORY-CONTEXT.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/REPOSITORY-CONTEXT.md).
- Agent merge policy and human overrides: [`docs/AGENT-MERGE-POLICY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/AGENT-MERGE-POLICY.md).
- Project routing and completion: [`docs/PROJECT-ROUTING.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/PROJECT-ROUTING.md).
- Deposition strategy: [`docs/DEPOSITION-STRATEGY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/66b935c78c26778ef8c0115ee931e78733346872/docs/DEPOSITION-STRATEGY.md).
- Owning project/tracker: check the live board and latest operative tracker; do not hardcode progress.
- Version and release authority: Specification owns shared contracts; repository releases are separate from contract versions.
- Acceptance, preservation, publication and deployment are separate gates.

Operational checks: verify remotes and default branches; inspect active ownership and open PRs; use isolated worktrees; missing local files do not prove remote absence; prefer content-addressed/API evidence after pushes; empty measurements and failed commands are not passes; merged, installed, released, archived and deployed are separate states; verify author/committer identity; preserve dirty, active, unknown-owner and unique-history work during cleanup; historical names may redirect, so verify before calling them deleted.

` + "\n"
## Federation repository context

Source of truth: [`docs/REPOSITORY-CONTEXT.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/e88002f1344d740f9c1dabc49d6f135e647ede1e/docs/REPOSITORY-CONTEXT.md) in FAIR-bioHeaders-Specification (commit `e88002f1`). Embedded copies are routing maps, not proof of implementation, adoption, release, publication or deployment. Update deliberately from the source and record the source commit; comparisons across repositories are advisory.

| Repository / group | Purpose and owned responsibilities | Boundaries and handoffs |
| --- | --- | --- |
| [FAIR-bioHeaders-Specification](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification) | Publication authority for adopted FH* contracts, shared core, format rules, version registry, mappings, examples and conformance. | Type repositories develop; shared publication happens here. Consumer implementation does not authorize schema changes. Frozen releases are immutable. |
| [FHR-Specification](https://github.com/FAIR-bioHeaders/FHR-Specification), [FHP-Specification](https://github.com/FAIR-bioHeaders/FHP-Specification), [FHT-Specification](https://github.com/FAIR-bioHeaders/FHT-Specification), [FHGFF3](https://github.com/FAIR-bioHeaders/FHGFF3), [FHGM-Specification](https://github.com/FAIR-bioHeaders/FHGM-Specification) | Type development for FHR, FHP, FHT, FHGFF3 and native FHGM metadata. | Released contracts publish in Specification. FHGFF3 inherited tree has separate provenance/reuse restrictions. Native FHGM is distinct from an FHGFF3 header. |
| [FAIR-bioHeaders-Tools](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools) | Shared Rust core, CLI, assessment, bundled schemas, nf-core modules, Claude plugin and Galaxy wrappers; ships the shared engine as the published npm package `@fair-bioheaders/core` for WebAssembly consumers. | Owns shared core, not contracts. Python/R/Julia/Perl consume the shared core through their bindings; Tools-JavaScript consumes the same engine through the published `@fair-bioheaders/core` WebAssembly package. Galaxy wrappers are transitional. Does not imply all bindings exist. |
| [FAIR-bioHeaders-Tools-Python](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Python), [FAIR-bioHeaders-Tools-R](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-R), [FAIR-bioHeaders-Tools-Julia](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Julia), [FAIR-bioHeaders-Tools-Perl](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Perl) | Language wrappers/consumers at documented readiness; Tools-Python also owns the current Python toolkit and migration bridge. | Consume the shared core according to accepted bindings. Preserve supported subsets, precision limits and unsupported cases. Use native tooling; no hidden runtimes. |
| [FAIR-bioHeaders-Tools-JavaScript](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-JavaScript) | Node.js library around the shared Rust engine, installed from npm as the exact-pinned `@fair-bioheaders/core` WebAssembly package; provides asynchronous reading, validation, checksum verification and stripping. | Consumes the engine through WebAssembly, not native linking or the C ABI. Owns its supported subset and conformance status; the rule-V7 draft lane, FHGM model checks and C3 parent-link check remain separately staged in JavaScript. The `fair-bioheaders` wrapper itself is not published to npm. |
| [FAIR-bioHeaders-Nextflow](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Nextflow) | Workflow composition, modules and pinned dependencies. | Does not own contracts or silently inherit all toolkit capabilities. |
| [FAIR-bioHeader-Tools-Janeway-Plugin](https://github.com/FAIR-bioHeaders/FAIR-bioHeader-Tools-Janeway-Plugin) | Planned Janeway integration and submission verification. | Scaffold only; no endorsement. Reuse shared verification/export logic. |
| [gff3-validator](https://github.com/FAIR-bioHeaders/gff3-validator) | GFF3 syntax, structure, SO and biology validation. | Separate from FH* header-schema validity, exact-file integrity and parent links. |
| [fair-bioheaders.github.io](https://github.com/FAIR-bioHeaders/fair-bioheaders.github.io) | Public explanations, discovery, browser interfaces and deployment. | Not normative contract authority. Do not present candidates as implemented or released. |
| [FHR-Citation](https://github.com/FAIR-bioHeaders/FHR-Citation) | Citation records and guidance. | Does not define contracts. Preserve registered identities and historical permissions. |
| [.github](https://github.com/FAIR-bioHeaders/.github) | Organization profile and organization-level context. | Not automatically inherited by other checkouts. |
| [FAIR-bioHeaders-Tools-Java](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Java) | Java client in active development. | Migrating to the shared Rust engine via WebAssembly and Chicory. Verify Java integration and Maven publication separately. |

Excluded: [bioconda-recipes](https://github.com/FAIR-bioHeaders/bioconda-recipes) is an upstream fork and does not receive federation policy merely because the fork exists.

Cross-cutting: this table is a routing map, not proof of implementation, adoption, release, publication or deployment. Source merge, installed behavior, publication, production compatibility and human acceptance are separate gates. MP-4 freezes, Q3b boundaries and the stopped Fulcrum book lane are not reopened by this documentation work. Deposition policy stays in `docs/DEPOSITION-STRATEGY.md`.

` + "\n"
## Agent merge policy and project routing

Attribution: every agent-authored GitHub comment, review, inline comment and reply must identify `Agent: <actual model> | Family: <actual family>`. Do not invent identities or families. Apply prospectively.

Default merge gates: cross-family approval; current-head green CI; all reviews dispositioned; scope, protections and verification. Same-family reviews are useful but do not satisfy cross-family approval. Pending, failed, cancelled or `NOT_RUN` checks are not passes. Human overrides must be explicit, attributable and recorded; a general request to finish work is not an override. Preserve protections and never fabricate receipts or proxies.

Project routing and completion: see [`docs/PROJECT-ROUTING.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/PROJECT-ROUTING.md). A Done column alone is insufficient; verify external/human/publication requirements and preserve history. Do not waive acceptance silently.

` + "\n"
## Issue, project and code-review behavior

### Issues and the connected project

- Add every issue you work on to the connected project (project #9, "FAIR
  BioHeaders — 2026 refresh") and set `Status` to `In Progress` when work starts.
- Keep `Status` current as the work moves (`Todo`, `In Progress`, `Blocked`,
  `Blocked - In Progress`, `Done`), and set `Outcome` when it closes.
- Link every PR to its issue. Use `Closes #N` only when merging that PR satisfies
  the issue's full acceptance criteria. For partial delivery, use `Refs #N` and
  state `#N remains open`, with the remaining criteria and their owners or gates.
  GitHub can recognize a closing keyword followed by an issue reference even
  inside a negated sentence; never write that combination when an issue must
  remain open. This applies to PR descriptions, comments and handoff text.
  Do not do unreported work.
- When a gate issue closes, re-check the records that cite it. FAIR-bioHeaders-
  Specification#157 closed COMPLETED on 2026-10-28, yet open issues still
  cited it as a live gate weeks later, which makes finished work look
  blocked. Do not promise a stable count for this: an organization-wide
  text search for `#157` now also matches the stale-gate annotation comments
  posted 2026-11-15 that quote it, so the annotations raised the count they
  were meant to retire and the search is no longer a valid proxy for
  unresolved gating. Name each issue's actual remaining prerequisite instead
  of inheriting a stale gate reference, and do not add reverse blockers that
  create cycles — #157's own text warns against that.
- After each work run (implementation, tests, review pass), post a status comment
  on the issue or PR: what changed, checks run and results, commit/PR links,
  blockers, and the next action. Do not rely on chat history.

### Code review on a PR

When a PR receives code review (human or model):

1. Read the overall review and every inline comment before changing anything.
2. Make each fix in a **new commit**. Do not amend or force-push over reviewed
   commits; if a rebase is required, cite the new head in the replies.
3. Reply to each inline finding with the fix and the relevant commit hash.
4. Resolve that inline comment/thread.
5. After all findings are handled, post an overall reply to the review
   summarizing each finding's disposition and the commits.
6. Treat optional suggestions as required unless they are genuinely out of
   scope; state why and link a follow-up issue.

Do not push directly to a repository's main branch.

## Agent review and merge policy (2026-11-20, superseded in part by AGENT-MERGE-POLICY.md)

The 2026-11-20 human-only merge rule is superseded by the operative agent merge policy for current merge authority. The text below is retained as dated historical context and does not override current policy.

[Authoritative Round 16 policy and plan](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/211#issuecomment-7042896529) supersedes the former conditional agent-merge authorization.
This rule applies to all repositories and operators, including FAIR-bioHeaders,
external upstream repositories and personal forks. This is a restriction on
agent actions, not authority to alter upstream policy, bind other maintainers or
change account/repository permissions.

Agents may merge only under the default gates and explicit human overrides in docs/AGENT-MERGE-POLICY.md; platform protections remain. A human performs the merge. Agents must
not enable auto-merge, enter a merge queue, use another agent/service as a merge
proxy, or push directly to a default branch instead of merging a PR. Model
review never grants an agent merge authority. Preserve platform protections;
do not forge approval or work around repository permissions.

Every PR receives independent review from another actual model. Prefer another
model family, for example Qwen or Gemma reviewing Codex work, but a different
family is a preference rather than a hard requirement. A second session of the
same model is not another model. Record actual author/reviewer model identities
and never invent review provenance.

Agents continue monitoring CI and fixing failures and actionable review
findings. Read overall and inline reviews, fix in new commits, reply with
disposition/evidence, resolve handled findings and acknowledge clean reviews.
Validate the current head after changes; hand the human exact head/base,
review, CI, dependency and remaining-risk information. Missing, failed and
NOT_RUN checks are not passes. Contract adoption, curator acceptance and
publication keep their separate authority and gates.

Port the current policy through live AGENTS and applicable existing LLM/llms,
plugin/skill, contribution and workplan guidance. The six specification holders
remain semantically in step, not byte-identical; preserve local sections.
Immutable published/vendored historical instruction copies keep their bytes
and provenance and are explicitly non-operative from current parent guidance.
Their older text never authorizes an agent merge. Earlier rounds' authorized
merges and dated receipts remain historical facts, not future permission.

## Shared FHT release package (repository-local)

This tree carries the accepted FHT 1.0 contract for v0.7.0. The final tag commit clears `preRelease`; actual tag, GitHub Release, archive and alias evidence remain separately verified under [the release procedure](docs/RELEASE-v0.7.0.md). The [preparation record](docs/FHT-PUBLICATION-CANDIDATE.md) preserves joint acceptance and preceding v0.6.1 evidence. Preserve frozen owning and released bytes. Existing frozen authoring citations retain their recorded identities. Newly authored records must cite a release their actual consumer supports; toolkit 0.13.1 now supports published FHT by default, while its native FHGM implementation remains explicitly opt-in. Native FHGM model contract 0.1 was separately published in shared v0.8.0; see docs/FHGM-PUBLICATION.md. This does not imply FHT JSON-LD support.
