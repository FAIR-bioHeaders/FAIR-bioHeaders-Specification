# Federation repository context

This is the authoritative routing map for the FAIR BioHeaders (FH*) federation. It
tells an agent or contributor which repository owns an output, where related work
belongs, and which boundaries must be preserved. It is a routing map, not proof
that a capability is implemented, adopted, released, published or deployed.

Repository-local AGENTS.md files and contribution guidance remain authoritative
for local operations. Shared schemas, fixtures, conformance vectors and pinned
bytes retain their provenance; do not rewrite them as incidental cleanup.

Deposition and archival routing is maintained separately in
[`docs/DEPOSITION-STRATEGY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/66b935c78c26778ef8c0115ee931e78733346872/docs/DEPOSITION-STRATEGY.md)
(specification PR #312). Operational artifact routing is tracked in
[FAIR-bioHeaders/FAIR-bioHeaders-Specification#311](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/311);
the Zenodo DOI/community ledger is tracked in
[FAIR-bioHeaders/FAIR-bioHeaders-Specification#299](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/299).

## Repository context

| Repository / group | Purpose and owned responsibilities | Boundaries and handoffs |
| --- | --- | --- |
| [FAIR-bioHeaders-Specification](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification) | Publication authority for adopted FH* contracts, shared core definitions, format rules, version registry, mappings, JSON-LD/vocabulary, examples and conformance. Owns final reviewed schemas and released specification artifacts. | Type-development repositories develop; shared publication happens here. Consumer implementation does not authorize schema changes or mapping adoption. Published contracts do not establish support in every consumer. Frozen releases and pinned bytes are immutable. |
| [FHR-Specification](https://github.com/FAIR-bioHeaders/FHR-Specification), [FHP-Specification](https://github.com/FAIR-bioHeaders/FHP-Specification), [FHT-Specification](https://github.com/FAIR-bioHeaders/FHT-Specification), [FHGFF3](https://github.com/FAIR-bioHeaders/FHGFF3), [FHGM-Specification](https://github.com/FAIR-bioHeaders/FHGM-Specification) | Type-development repositories for reference genome (FHR), protein FASTA (FHP), transcriptome (FHT), GFF3 annotation (FHGFF3) and native gene-model (FHGM) metadata. Own proposals, examples, draft models and type-specific validation planning. | Released contracts publish in FAIR-bioHeaders-Specification. FHGFF3's inherited GFF feature-model tree has separate provenance and reuse restrictions. Native FHGM is distinct from an FHGFF3 annotation header. Type repositories do not have independent final release DOIs unless maintainers explicitly request snapshot DOIs. |
| [FAIR-bioHeaders-Tools](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools) | Shared Rust core, CLI, assessment, bundled schemas, nf-core modules, Claude plugin and Galaxy wrappers. Owns the toolkit transition toward a fully Rust implementation, and ships the shared engine as the published npm package `@fair-bioheaders/core` for WebAssembly consumers. | Owns shared core, not contracts. Python/R/Julia/Perl consume the shared core through their language bindings; Tools-JavaScript consumes the same engine through the published `@fair-bioheaders/core` WebAssembly package. Galaxy wrappers are transitional and currently remain here. Does not imply that all bindings or installed artifacts already exist. |
| [FAIR-bioHeaders-Tools-Python](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Python), [FAIR-bioHeaders-Tools-R](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-R), [FAIR-bioHeaders-Tools-Julia](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Julia), [FAIR-bioHeaders-Tools-Perl](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Perl) | Language wrappers and consumers at their documented implementation stages. Tools-Python also owns the current Python toolkit and temporary application bridge during migration. | Consume the shared Rust core according to accepted binding designs and actual readiness. Preserve each language's supported subset, precision limits and unsupported cases. Use native-language implementation, test and CI tooling; do not introduce unrelated language runtimes as hidden build or test infrastructure. |
| [FAIR-bioHeaders-Tools-JavaScript](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-JavaScript) | Node.js library around the shared Rust engine, installed from npm as the exact-pinned `@fair-bioheaders/core` WebAssembly package; provides asynchronous reading, validation, checksum verification and stripping. | Consumes the engine through WebAssembly, not native linking or the C ABI. Owns its supported subset and conformance status; the rule-V7 draft lane, FHGM model checks and C3 parent-link check remain separately staged in JavaScript. The `fair-bioheaders` wrapper itself is not published to npm. |
| [FAIR-bioHeaders-Nextflow](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Nextflow) | Workflow composition, Nextflow modules, examples and pinned upstream/package dependencies. | Does not own contracts and does not silently inherit all toolkit capabilities. Consult its tested support matrix and pinned dependencies before claiming support. |
| [FAIR-bioHeader-Tools-Janeway-Plugin](https://github.com/FAIR-bioHeaders/FAIR-bioHeader-Tools-Janeway-Plugin) | Planned Janeway integration for revision-aware FH* submission verification and reviewed publication metadata. | Currently a planning scaffold, not an installable or endorsed plugin. Implement and validate in this repository before preferred official submission to the Janeway team; do not imply endorsement. Reuse shared verification and export functionality rather than duplicating core logic. |
| [gff3-validator](https://github.com/FAIR-bioHeaders/gff3-validator) | GFF3 syntax, structure, Sequence Ontology and applicable biology validation through web, CLI and library interfaces. | Separate from FH* header-schema validity, exact-file integrity and parent-link identity. Header validation does not establish valid features or biology. |
| [fair-bioheaders.github.io](https://github.com/FAIR-bioHeaders/fair-bioheaders.github.io) | Public explanations, discovery, browser interfaces, tables, metadata viewer and deployment. | Not normative contract authority. Do not present planned deposits, drafts or candidates as implemented, adopted, released or production-compatible. |
| [FHR-Citation](https://github.com/FAIR-bioHeaders/FHR-Citation) | Citation records and guidance, including BibTeX entries and registered citation identities. | Does not define contracts. Preserve registered titles, DOIs and historical permissions. License and reuse terms require maintainer rulings; do not silently restate them. |
| [.github](https://github.com/FAIR-bioHeaders/.github) | Public organization profile and organization-level repository context. | Its instructions are not automatically inherited by other checkouts. Repository-local instructions remain authoritative. |
| [FAIR-bioHeaders-Tools-Java — archived](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Java) | Historical Java implementation retained for reference. | Archived; no longer actively developed or supported. Not an active binding target. Do not unarchive or treat as current support. |

Excluded from this table: [bioconda-recipes](https://github.com/FAIR-bioHeaders/bioconda-recipes) is an upstream fork used for packaging work. It does not receive federation policy merely because the fork exists; record an exclusion unless repository-specific evidence justifies a change.

## Cross-cutting rules

- This table is a routing map, not proof of implementation, adoption, release, publication or deployment.
- Check current source, supported-operation matrices and owning decisions before making claims.
- Source merge, installed behavior, publication, production compatibility and human acceptance are separate gates.
- Cross-repository dependencies should name direction, owner and required artifact.
- MP-4 freezes, Q3b boundaries and the stopped Fulcrum book lane are not reopened by documentation work.
- Deposition policy stays in `docs/DEPOSITION-STRATEGY.md`; link it rather than duplicating the full strategy.

## Maintenance

Source of truth: this file in FAIR-bioHeaders-Specification. Embedded copies in repository AGENTS.md files should be updated deliberately from this source and record the source commit. Comparisons across repositories are advisory; do not enforce unnecessary byte identity. Preserve repository-local sections and conventions.