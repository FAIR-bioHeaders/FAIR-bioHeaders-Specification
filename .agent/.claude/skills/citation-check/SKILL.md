---
name: citation-check
description: "Verify FAIR bioHeaders reference identity and whether primary sources support cited claims, preserving citation keys and historical identifiers."
---

# Audit citation identity and evidence

Record the exact files and revision under review. Map each cited sentence, label or artefact to the reference entry it uses. Identify missing targets, undefined or duplicate keys, duplicate identifiers, and registered titles or versions that disagree with the displayed citation.

Resolve public identifiers against the publisher or registration agency. For a DataCite release DOI use the federation's `datacite-api` skill where installed. Verify the referenced version and the resource type as well as the URL. Distinguish a project DOI from a version DOI, a paper from its dataset, and a landing page from the actual supporting section, table, method or artifact.

Read the relevant primary source and assess each claim for direct support, partial support, contradiction or insufficient access. Record where the source supports the claim and qualify inference or indirect support. A DOI that resolves only verifies discoverability. Preserve registered titles, existing citation keys, historical DOI identities and original grants. Propose a scoped correction to the owning citation data instead of silently changing an identifier.

Run the repository-specific checks below. Record unresolved, unverified and inaccessible entries distinctly. Return a table with claim or reference location, key, exact identifier, source location, identity verdict, support verdict and proposed disposition.

## Repository entry points

Check README and release documentation against the shared schema, example and reference inventories. Use `python scripts/check_references.py --help` to select the declared-reference audit; use `--checkout` with pinned local authority checkouts for offline verification. See [the declared-reference workflow](../../../../.github/workflows/reference-audit.yml) for the online advisory invocation and [the current-reference workflow](../../../../.github/workflows/current-references.yml) for staged-tree auditing.

## Attribution

Based on the workflow in [Steven Denney](https://github.com/scdenney/open-science-skills), identified in the [source snapshot](https://github.com/molikd/Auto-Empirical-Research-Skills/blob/13131594972d767e25a9d5bc716be76742206beb/skills/54-scdenney-open-science-skills/skills/citation-check/SKILL.md) (SHA-256 `224a6b8a4f97be4563cc2785bae33453dbaa455e2004476d5aff76c1041a0292`). This FAIR bioHeaders workflow was written for the repository using the audit tasks as a reference. The upstream text is © 2026 Steven Denney under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
