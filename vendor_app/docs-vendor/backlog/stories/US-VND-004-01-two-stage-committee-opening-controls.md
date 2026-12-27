# US-VND-004-01: Harden two-stage committee opening controls

## Header

- Story ID: `US-VND-004-01`
- Title: Harden two-stage committee opening controls
- Epic: `EPIC-VND-004`
- State: Done

## Story statement

**As a** bid opening committee member, **I want** technical and commercial opening actions to respect required sequencing **so that** bid confidentiality is preserved.

## Traceability

- Requirements: `CP-X05`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-004-01-two-stage-committee-opening-controls`
- Planned build note: `2026-08-05-cp-console-foundation-reconstruction.md`

## Notes and scope

- In scope:
  - stage-aware technical and commercial opening actions
  - committee-driven task sequencing
  - RFQ status labels tied to actual opening state
- Out of scope:
  - technical evaluation scoring itself
  - tender-board recommendation flow
- Assumptions:
  - stage confidentiality is a hard control, not a soft convention

## Acceptance criteria

1. Given technical bids are still sealed, when a user without the intended committee path attempts to open them, then the system blocks the action.
2. Given commercial bids are not yet allowed, when a user attempts to open them, then the product keeps them unavailable.
3. Given committee work progresses, when users review RFQ state, then opening tasks and status labels reflect the real stage.

## Verification plan

- Local checks:
  - review stage gating logic
- Automated tests:
  - committee/opening checks where available
- Manual review or demo:
  - verify technical and commercial opening sequence against RFQ state
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: Two-stage opening controls delivered and backfilled under bid-opening reconstruction.
- Follow-up work: keep console action UX aligned with the committee workflow.
