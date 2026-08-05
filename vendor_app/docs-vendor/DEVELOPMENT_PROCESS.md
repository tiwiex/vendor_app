# Vendor App Development Process

## Purpose

This guide defines how `vendor_app` work should move from business requirement to reviewed implementation without losing context. It complements the requirement register and gives us a branch-friendly workflow for CI and code review.

Use this guide together with the [PRD](PRD.md) and the [backlog](backlog/README.md).

## Delivery chain

```text
Vendor Requirement -> PRD theme -> Epic -> User story -> Story branch -> Pull request -> Checks/tests -> Build note -> Merge
```

Each layer answers a different question:

| Artifact | Main question answered |
|---|---|
| Vendor Requirement | What business requirement exists and what is its current implementation state? |
| PRD | What product are we building and why? |
| Epic | What larger outcome groups the work? |
| User story | What small, deliverable slice should we ship next? |
| Story branch | Where is implementation isolated? |
| Pull request | What changed and what evidence supports it? |
| Checks/tests | Does the change meet the technical bar? |
| Build note | What happened during delivery and what did we learn? |

## Standard workflow

1. Confirm or refine the relevant `Vendor Requirement` records.
2. Link the work to a PRD theme and epic.
3. Create or update a user story before implementation begins.
4. Create a branch named `story/<story-id-lowercase>-<short-description>`.
5. Implement the smallest useful slice that satisfies the story.
6. Update tests, fixtures, and docs where behavior changes.
7. Record what changed and how it was verified.
8. Open a pull request whose title starts with the story ID.
9. Merge only when acceptance criteria and verification evidence are clear.

## Stable identifiers

Use stable IDs so we can follow work across branches and review:

| Artifact | Example |
|---|---|
| Epic | `EPIC-VND-003` |
| Story | `US-VND-003-02` |
| Requirement | `CP-S1-11`, `CP-X05` |
| Branch | `story/us-vnd-003-02-final-approval-gate` |
| Pull request title | `US-VND-003-02: Add final technical approval gate` |
| Build note | `2026-08-05-us-vnd-003-02-final-approval-gate.md` |

## Artifact rules

### Requirement register

The `Vendor Requirement` register remains the business truth for requirement coverage and implementation status. If scope changes, update the requirement register and then adjust the backlog docs.

### PRD

The PRD is the stable product narrative. It should change less often than stories and should capture meaningful direction shifts rather than implementation churn.

### Epics and stories

Epics group related outcomes. Stories define the next shippable vertical slices. Stories should reference requirement IDs directly so implementation can still trace back to business need.

### Branches

Use one story per branch whenever practical:

```text
story/us-vnd-003-02-final-approval-gate
```

If a branch must cover a support task without a product story, document the reason explicitly in the PR.

### Pull requests

A good PR should show:

- the story being delivered;
- linked requirement IDs;
- acceptance criteria or expected behavior;
- verification evidence;
- risks, assumptions, and follow-up items.

### Build notes

We do not need a heavyweight release bureaucracy, but we do need a short written record for meaningful workflow or data changes. A build note can be lightweight markdown stored later under a `build-logs/` folder if we decide to adopt that pattern fully.

## Definition of Ready

A story is Ready when:

- it references at least one requirement ID;
- the user outcome is clear;
- acceptance criteria are observable;
- dependencies and assumptions are named; and
- the work is small enough for one branch and one review cycle.

## Definition of Done

A story is Done when:

- implementation satisfies the acceptance criteria;
- impacted tests or checks pass;
- documentation is updated where behavior changed;
- requirement references remain accurate;
- the branch and PR use the correct story ID; and
- follow-up work is documented instead of hidden.

## Practical recommendations

- Keep the requirement register broad and operational.
- Keep epics durable for a few weeks or months, not a day.
- Keep stories small enough that reviewers can understand them without archaeology.
- Avoid mixing unrelated work in one story branch even if it feels convenient.
- Prefer writing down one crisp assumption over relying on shared memory.

