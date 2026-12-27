# US-VND-002-01: Enforce budget approval prerequisites on requisitions

## Header

- Story ID: `US-VND-002-01`
- Title: Enforce budget approval prerequisites on requisitions
- Epic: `EPIC-VND-002`
- State: Proposed

## Story statement

**As a** C&P officer, **I want** budget approval evidence required before sourcing starts **so that** procurement cannot proceed without financial authorization.

## Traceability

- Requirements: `CP-S1-02`, `CP-S1-03`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-002-01-budget-approval-prerequisites`
- Planned build note: `2026-08-14-us-vnd-002-01-budget-approval-prerequisites.md`

## Notes and scope

- In scope:
  - block sourcing when budget approval evidence is missing
  - keep approval evidence reachable from downstream RFQ context
  - document the validation behavior for requisition approvers and C&P
- Out of scope:
  - budget-engine design
  - unrelated requisition workflow redesign
- Assumptions:
  - budget approval may exist as attachment, link, or structured evidence

## Acceptance criteria

1. Given a requisition has no budget approval evidence, when a user attempts to move it into sourcing, then the flow is blocked with a clear reason.
2. Given a requisition has budget approval evidence, when an RFQ is created from it, then the audit link or attachment remains accessible from the RFQ.
3. Given approvers and C&P users review the process, when they need to understand the control, then the validation behavior is documented.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-002`
- Automated tests:
  - requisition validation checks where available
- Manual review or demo:
  - attempt sourcing with and without budget evidence
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - possible requisition customization

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
