---
name: requirements-review
description: Review requirements, acceptance criteria, specifications, and plans for clarity, testability, omissions, and contradictions. Use for a requirements checklist, a spec-to-test coverage audit, or to check what a feature actually delivers against its approved scope.
---

# Requirements Review

Use the project's existing requirements and workflow. Start with the user's
request, the current owning issue or accepted specification, and applicable
repository instructions. Read the plan, implementation, tests and execution
evidence only as needed. This workflow also works when the issue or request is
the sole requirements document.

## Review the requirements

1. Identify the normative statements and their source or decision date. Keep
   explicit requirements, proposed work and inferred expectations distinct.
   If sources conflict, identify the conflict and follow controlling guidance.
   Ask for a decision only when it affects the outcome and the evidence is
   insufficient to resolve it.
2. Check that each requirement states the intended behaviour or result, where
   it applies, and how someone could verify it. Look for ambiguous terms,
   undefined thresholds, conflicting defaults, duplicated obligations and
   missing negative or boundary cases. Apply compatibility, accessibility,
   security or operational checks when those concerns are relevant to the work.
3. When asked for a checklist, phrase each item as a check on requirements
   quality. For a required export, ask whether the specification defines the
   output columns and missing-value behaviour. Checking the bytes of the
   exported file belongs in implementation verification.

## Trace coverage or verify delivery

- Map each material requirement to the plan or task, normal entry point and
  verification evidence. Use the project's own identifiers or short names
  anchored to the source. Flag a test that exists but never checks the
  relevant outcome, and a task or interface that expands the approved scope.
- For a delivery review, inspect what the current code and configuration
  actually do. Check version, commit and environment when they affect the
  conclusion. Report a failed check or explain why a check was not run.
  A test file, completed task and green run each provide different evidence.
- Use a compact table when tracing several requirements. Use these columns
  when applicable: requirement/source, implementation, verification and
  status. Mark results as verified, partially verified, missing, contradicted
  or unverified, and cite the evidence that supports each finding.
- Prioritise findings that change acceptance or user-visible behaviour.
  Include the specific gap, its effect and the smallest useful correction or
  next check. If changes were requested, update the relevant requirements or
  task list in the project's existing format and avoid duplicating open work.

Adapted from the [Spec Kit review workflow](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/tree/f17af9a24433093ee7e37ee2f2807d0536557740/.claude/skills).
