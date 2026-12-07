---
name: fair-check
description: "Audit FAIR bioHeaders release identifiers, access, provenance, licences and cross-references. Use for a released or candidate specification inventory."
---

# Audit a FAIR bioHeaders release

Choose an exact release or candidate commit. Start with the [published reference inventory](../../../../docs/DEPOSITION-STRATEGY.md), the release manifest, and the matching tag. Inventory each schema, example, conformance suite, documentation page, archive and citation that the audit covers.

| Question | Evidence to capture |
| --- | --- |
| Can someone identify it? | Contract family and version, release tag and commit, published version DOI and concept DOI where applicable, plus the canonical URL. |
| Can someone obtain it? | Observed landing page and file access, access conditions, and retrieval date. Identify an intended restriction separately from a broken link. |
| Can someone use it correctly? | Machine-readable schema and format identifiers, links between examples, contracts, and documentation, and a compatible validator or pinned toolkit. |
| Can someone reuse it? | File or collection rights, attribution, derivation and source provenance, and a matching digest when a receipt exists. Preserve third-party terms and historical notices. |

Follow the links in both directions where the release claims cross-reference. Compare the archived version to the intended artifact using its manifest and measured bytes. Use [datacite-api](../datacite-api/SKILL.md) for DOI lineage and [citation-check](../citation-check/SKILL.md) for claims and references. A findable DOI alone proves neither public file access nor an identity match.

Run the repository's published example and conformance checks for the target family using the matching release tree. In this checkout, start with `python scripts/validate_examples.py` and the family-specific invocations in [the validation workflow](../../../../.github/workflows/validate-specification.yml). Use the existing `fair-bioheaders` skill for toolkit operations and keep schema validation, byte integrity and parent matching distinct. Use the existing `requirements-review` skill if the task asks whether an acceptance requirement is covered.

Return a row per object with the expected identity, observed identity, access, rights, provenance, check evidence and a verified, mismatch, or unverified result. Prioritise blocking discrepancies and identify the owning repository and next check. Preserve published bytes and route proposed archive changes through the existing Zenodo workflow.

## Attribution

Based on the workflow in [Steven Denney](https://github.com/scdenney/open-science-skills), identified in the [source snapshot](https://github.com/molikd/Auto-Empirical-Research-Skills/blob/13131594972d767e25a9d5bc716be76742206beb/skills/54-scdenney-open-science-skills/skills/fair-check/SKILL.md) (SHA-256 `93d8dfa59d21513067b68daa75524cb9201363b7a841f038e7f2c96def9ff5c3`). This FAIR bioHeaders workflow was written for the repository using the audit tasks as a reference. The upstream text is © 2026 Steven Denney under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
