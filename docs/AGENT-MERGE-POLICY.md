# Agent merge policy and human overrides

This document is the authoritative operative policy for agent-authored GitHub
comments, reviews and merges in the FAIR BioHeaders federation. It supersedes
the former blanket human-only merge rule. Historical records remain historical
facts, but they do not override current operative guidance.

## Attribution on agent comments

Every agent-authored GitHub issue comment, PR comment, review submission, inline
review comment and reply must identify:

- actual model;
- model family.

Use:

`Agent: <actual model identifier> | Family: <actual family>`

Do not invent model versions, identities or families. State uncertainty. Unknown
identity cannot satisfy cross-family merge evidence. Standalone inline comments
require attribution too. When posting another model's review, distinguish the
posting agent from the reviewer.

Apply prospectively. Do not bulk-edit historical comments or impersonate their
authors.

## Default gates for agent merges

An agent may merge only when all default gates are satisfied:

A. Independent cross-family approval
- Another actual reviewing agent, independent of the submitting/authoring agent,
  approves the changes.
- The reviewer's family differs from the substantive authoring agent(s).
- Different versions, sessions, accounts or providers within the same family do
  not qualify.
- A reviewer cannot approve changes it coauthored.
- For mixed-family authorship, qualifying approval must be independent of the
  substantive authoring families.
- Record actual author/reviewer models, families, reviewed commit and approval
  receipt.

Same-family reviews remain useful and must be addressed, but they do not supply
the cross-family approval required for default agent merge authority. Prefer a
formal GitHub `APPROVED` review. `COMMENTED`, a review request or a document
reference is not approval. If platform limitations prevent formal approval,
report that limitation for human disposition rather than inventing approval.

B. Current-head green CI
- Required validation executes and passes on the head being merged.
- Missing, pending, failed, cancelled and `NOT_RUN` validation are not passes.
- Explain legitimate conditional skips; they cannot replace required checks.
- Recheck head, base, approval and mergeability immediately before merging.

C. All reviews dispositioned
- Read every overall and inline review, including same-family and automated
  findings.
- Fix actionable findings in new commits.
- Reply with disposition and evidence, and resolve handled threads.
- Explain deliberately deferred suggestions and link bounded follow-ups where
  appropriate.
- Do not ignore unresolved blockers or outstanding changes-requested reviews.
- Obtain renewed qualifying approval for material post-review changes; account
  for nonmaterial deltas explicitly.

D. Scope, protections and verification
- Preserve repository protections and required merge methods.
- No fabricated receipts, merge proxies or direct default-branch pushes.
- Do not enable unattended auto-merge or queues that could merge a later
  unverified head.
- Record approved head, reviewer/family, CI, dispositions and merge commit.
- Verify the landed result.

## Explicit human overrides

An authorized human maintainer may override these default mergeability gates.

- Human authority takes precedence over the default agent policy.
- The override must be explicit and attributable to the human, identifying the
  PR and the gate(s) waived or the instruction to merge despite named
  outstanding conditions.
- Preserve the instruction's scope, conditions and target head. If the head
  materially changes or the override becomes ambiguous, obtain clarification.
- Record the override, its source, the waived conditions and actual remaining
  risks on the PR.
- Do not represent waived checks as passed, same-family review as cross-family,
  unresolved findings as fixed, or a human override as model approval.
- A general request to finish work, silence, approval of an earlier version, or
  an agent's interpretation is not an override.
- A human may perform a merge directly. Record that honestly rather than
  retroactively claiming the agent gates were satisfied.
- An override does not grant permission to impersonate reviewers, fabricate
  evidence or circumvent platform security. If platform protections prevent the
  action, report the limitation for the human to resolve.

Merge authorization does not automatically authorize contract adoption, curator
acceptance, package publication, DOI registration, external outreach or
production deployment. Apply separate authority where relevant. If merging
triggers deployment automatically, account for that consequence before merging.

## Recording

Record actual author/reviewer models, families, reviewed commit, approval
receipt, CI, dispositions and merge commit. Never backdate approval or fabricate
provenance.