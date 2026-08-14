# US-VND-005-02: Enforce average-score and final-approval gating

## Header

- Story ID: `US-VND-005-02`
- Title: Enforce average-score and final-approval gating
- Epic: `EPIC-VND-005`
- State: In progress

## Story statement

**As a** C&P officer or final approver, **I want** technical scores averaged and approved before commercial progression **so that** vendors only move forward after the required control points are met.

## Traceability

- Requirements: `CP-S1-09`, `CP-S1-10`, `CP-S1-11`
- Priority: Must
- Dependencies: `US-VND-005-01`
- Planned branch: `story/us-vnd-005-02-average-score-and-final-approval-gating`
- Planned build note: `2026-08-05-technical-evaluation-and-approval-reconstruction.md`

## Notes and scope

- In scope:
  - supplier technical outcomes from average evaluator scores
  - blocking commercial opening until technical final approval is complete
  - RFQ action timing for send-for-approval and final approval
- Out of scope:
  - commercial evaluation result capture
  - award-document workflow
- Assumptions:
  - average score is the agreed basis for pass/fail progression

## Acceptance criteria

1. Given multiple evaluator scores exist, when technical outcomes are computed, then supplier results are based on the average score.
2. Given technical final approval is still incomplete, when a user attempts commercial progression, then the system blocks the commercial opening step.
3. Given an RFQ reaches the correct evaluation stage, when actions are shown, then `Send for Approval` and `Technical Final Approval` appear only at the appropriate points.

## Verification plan

- Local checks:
  - review RFQ commercial-gating logic
- Automated tests:
  - technical evaluation gating checks where available
- Manual review or demo:
  - complete evaluator scoring and verify approval still gates commercial exposure
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work: sequential approver stages and clearer approval summaries.
