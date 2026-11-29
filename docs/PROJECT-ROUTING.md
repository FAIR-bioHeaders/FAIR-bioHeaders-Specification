# Project routing and completion

This document is the authoritative routing map for FAIR BioHeaders GitHub Projects.
Do not hardcode progress, open/closed/archive state or completion status in
agent guidance. Check live boards and latest operative tracker decisions.

## Project purposes

| Project | Tracker(s) | Purpose |
| --- | --- | --- |
| [Project 14 — Shared Rust core and language ecosystem](https://github.com/orgs/FAIR-bioHeaders/projects/14) | [Tools #205](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools/issues/205); [Specification #296](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/296) | Coordinate core architecture/implementation, language bindings, repository transitions, artifact delivery, compatibility, downstream continuity and cutover acceptance. |
| [Project 13 — NPP / Janeway integration](https://github.com/orgs/FAIR-bioHeaders/projects/13) | [Specification #292](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/292); architecture #248; mapping #249 | Integrate FH* verification and reviewed metadata into journal/repository submission, editorial and publication workflows, including publisher-facing acceptance. |
| [Project 15 — Galaxy rollout and workflow integration](https://github.com/orgs/FAIR-bioHeaders/projects/15) | [Specification #305](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/305) and owning Galaxy/workflow issues | Coordinate Galaxy tools/datatypes, distribution and deployment, learner QA, tutorial technical evidence and workflow integrations. |
| [Project 12 — microPublication rollout](https://github.com/orgs/FAIR-bioHeaders/projects/12) | [Specification #293](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/293); delivery #206/#228 and toolkit owning issues | Coordinate pilot datasets, CaltechDATA/journal interfaces, handoff evidence, collaborator evaluation and rollout decisions. |
| [Project 9 — Shared foundations](https://github.com/orgs/FAIR-bioHeaders/projects/9) | [Specification #211](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/211) and owning foundation issues | Coordinate cross-family foundations, shared semantics, contracts, conformance and foundational documentation. Downstream integrations retain their own projects even when they depend on these foundations. |

## Project workflow

- Read the latest applicable round/plan and owning issue.
- Update the correct board status and next action as work progresses.
- Use actual fields/options and verify writes.
- Comment on trackers with substantive evidence and model/family attribution.
- Name blocker, owner, artifact and next action.
- Cross-project dependencies state direction and required deliverable.
- Avoid duplicate rounds, issue inventories and repeated completed experiments.
- Follow current human-content, collaborator, preservation and publication boundaries from owning records.

## Project completion

When a PR fulfills the final outstanding project criteria:

1. Verify the entire project's acceptance, including external/human/publication requirements.
2. Reconcile cards, follow-ups and tracker completion evidence.
3. After merge and landed verification, archive/close the GitHub Project.
4. Verify and record the resulting state.
5. Preserve project history; never delete it.

A Done column alone is insufficient. Do not waive acceptance silently or
manufacture completion by closing unrelated issues. Explicit human disposition
can change project scope; record it. If archival is permission-blocked, report
the exact remaining human action.