# US-VND-005-04: Add evaluator workspace and threshold-adjustment controls

## Header

- Story ID: `US-VND-005-04`
- Title: Add evaluator workspace and threshold-adjustment controls
- Epic: `EPIC-VND-005`
- State: Proposed

## Story statement

**As a** technical evaluator or applying-department user, **I want** a dedicated evaluation workspace and controlled threshold edits during evaluation **so that** technical review is usable outside the C&P console and threshold changes remain intentional.

## Traceability

- Requirements: `CP-S1-09`, `CP-S2-05`
- Priority: Must
- Dependencies: `US-VND-005-01`
- Planned branch: `story/us-vnd-005-04-evaluator-workspace-and-threshold-adjustment`
- Planned build note: `2026-08-14-us-vnd-005-04-evaluator-workspace-and-threshold-adjustment.md`

## Notes and scope

- In scope:
  - evaluator-facing navigation or workspace for assigned and historical evaluations
  - controlled threshold adjustments during technical evaluation
  - visibility of threshold changes to authorized reviewers
- Out of scope:
  - commercial evaluation workflow
  - supplier-facing RFQ behavior
  - training content production
- Assumptions:
  - evaluators are not always C&P users and should not rely on the C&P console
  - threshold changes need traceability because they affect pass or fail outcomes

## Acceptance criteria

1. Given a user has evaluator access, when they enter the system, then they can reach their own past and present evaluations from a dedicated navigation path.
2. Given an authorized user needs to change the technical threshold during evaluation, when they do so, then the system records and reflects the change in the evaluation context.
3. Given a threshold has changed, when reviewers inspect the evaluation summary, then the threshold context remains understandable.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-005`
- Automated tests:
  - evaluation threshold and access checks where available
- Manual review or demo:
  - verify evaluator-role users can see their own evaluation workspace
  - verify authorized threshold change path updates evaluation context correctly
- Documentation updates:
  - epic story list
  - story file
- Data or migration impact:
  - possible new evaluator navigation or role checks

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
