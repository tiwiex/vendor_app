# US-VND-005-05: Enforce sequential Head of Technical and MD approval

## Header

- Story ID: `US-VND-005-05`
- Title: Enforce sequential Head of Technical and MD approval
- Epic: `EPIC-VND-005`
- State: Proposed

## Story statement

**As a** C&P officer or technical approver, **I want** final technical approval to follow Head of Technical then MD sequencing **so that** commercial opening reflects the agreed governance path.

## Traceability

- Requirements: `CP-S1-11`
- Priority: Must
- Dependencies: `US-VND-005-02`, `US-VND-005-03`
- Planned branch: `story/us-vnd-005-05-sequential-technical-final-approval`
- Planned build note: `2026-08-14-us-vnd-005-05-sequential-technical-final-approval.md`

## Notes and scope

- In scope:
  - sequential final approval path after technical evaluations are ready
  - Head of Technical then MD stage visibility
  - commercial-opening lock until both approvals finish
- Out of scope:
  - evaluator scoring mechanics
  - commercial evaluation details
  - new committee design beyond what the sequence requires
- Assumptions:
  - the governance path is sequential rather than optional
  - both approval stages need to be visible in RFQ or evaluation summaries

## Acceptance criteria

1. Given technical evaluations are ready for final approval, when the approval sequence starts, then the Head of Technical approval occurs before the MD step becomes available.
2. Given Head of Technical approval is not complete, when a user attempts to trigger MD approval or commercial progression, then the system blocks the action.
3. Given both approval stages are complete, when C&P returns to the RFQ, then commercial progression becomes available and the approval path is visible in the summary.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-005`
- Automated tests:
  - workflow-state checks where available
- Manual review or demo:
  - verify Head of Technical then MD sequence on a technical approval case
  - verify commercial opening stays hidden until the second approval completes
- Documentation updates:
  - epic story list
  - story file
- Data or migration impact:
  - workflow or approval-metadata changes likely required

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
