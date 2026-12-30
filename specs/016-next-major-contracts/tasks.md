# Tasks: Next major contracts (FHR 3.0, FHP 2.0, FHGFF3 2.0)

## Phase 1: Schemas

- [X] T001 `json-schema-generator.py`: `$id` from `schemas/versions.json` `current`;
  `apply_major_rules` (non-blank, `minItems`, required author name, taxon forms, ORCID/ROR by
  `nameType`, link pattern, canonical checksum); drop the minor gate for the new majors
- [X] T002 LinkML: `schemaVersion` `["3.0"]` / `["2.0"]`; FHR `schema` pattern; descriptions
- [X] T003 Regenerate `fhp.json`, `fhgff3.json`; edit `fhr.json` to match (`check_linkml.py`), R16
  `vitalStats` descriptions
- [X] T004 `schemas/versions.json` v1.0.0 row under `preRelease`; drift and pattern baselines;
  `jsonld/terms.*`

## Phase 2: Rules and documentation

- [X] T005 docs/FORMAT.md: intro, R11 keyed to the stated version, R14 enforced, R15 new majors
- [X] T006 docs/SCHEMA-VERSIONS.md: keyed rules, enforced requirements, link schemes, checksum
  pattern, `schema`/author identifiers, versions table, V8, migration, v1.0.0 metadata
- [X] T007 docs/SCHEMA-CHANGES-v1.0.md (migration note with the accepted taxon forms)
- [X] T008 docs/FHP.md, docs/FHGFF3.md (`##species` with ITIS, FHGM carrier note),
  docs/SCHEMA-GAP-AUDIT.md (GAP-1, GAP-2), docs/insdc-coverage.md (assessment v7), CHANGELOG.md

## Phase 3: Reference scripts and conformance

- [X] T009 `scripts/check_conformance.py`: V8 selection; R14 vectors checked against the selected
  schema
- [X] T010 `scripts/make_cedar.py`, `validate_examples.py`, `project_mixs.py`,
  `npp_projection.py`: use the cited contract's bytes
- [X] T011 `scripts/make_conformance.py`: FHR 3.0 (FASTA, GFA), FHP 2.0 and FHGFF3 2.0 vectors per
  constraint; R11 and R14 invalid vectors; V8 vectors; rule summaries; regenerate
- [X] T012 `conformance/toolkit-pin.json` `knownGaps` for the pinned 0.12.0; conformance/README.md
- [X] T013 Profiles rebased on FHR 3.0

## Phase 4: Tests and gates

- [X] T014 Tests: earlier-major behaviour checked against the v0.8.0 tag; new-major accept/reject
  cases; vector counts; V8 selection; labels
- [X] T015 Run the gates in [plan.md](plan.md#gates)

## Phase 5: Review of PR #331 (maintainer rulings R-a to R-e, 2026-12-20)

- [X] T016 Link pattern: printable ASCII and a host after `//` (M1, M2, R-b); docs and vectors
- [X] T017 Non-blank list items, `identifier` local part and legacy software string (M3, R-c)
- [X] T018 LinkML models express the contract (`schemas/major*.yaml`); the generator checks it
  (M4); `check_linkml.py` and AGENTS.md wording
- [X] T019 `unsupportedReleases` in the toolkit pin and a standard-library R11 check (M5, M6)
- [X] T020 R11 scope: `;~` lines only, numeric version, unreadable version stays a warning (M6)
- [X] T021 Migration note: parent links, rows 12 to 14, material without a species taxid, FHGM
  limitation, FHT divergence (M7, L10); stale README/JSON-LD/export text (M8)
- [X] T022 `$id` from the first release of each version (L1); V8 wording (L2); taxon forms (R-a)
- [X] T023 Vectors: trailing line feeds, non-blank class, checksum-valid ROR, JSON-LD and
  microdata, more FHP/FHGFF3/GFA cases (L3, L5, L6, L7); ECMA shim in scripts and tests (L3)
- [X] T024 `validate_examples.py` type check and `prepared/` examples (L8); tag-dependent tests
  fail in CI (L9)

## Not in this feature

- `bioheaders migrate` and V8/R11 in the toolkit (#330 item 11, FAIR-bioHeaders-Tools)
- FHGM carrier decision (C1 on #330)
- Tagging v1.0.0, toolkit pin bump, `authoringRelease`, `CONTEXT_RELEASES` (release steps)
