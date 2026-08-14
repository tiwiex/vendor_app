# US-VND-005-01: Stabilize evaluator assignment and draft reuse

## Header

- Story ID: `US-VND-005-01`
- Title: Stabilize evaluator assignment and draft reuse
- Epic: `EPIC-VND-005`
- State: Done

## Story statement

**As a** technical evaluator, **I want** my RFQ evaluation to open my assigned document and reuse my existing draft **so that** I do not create duplicate or shared evaluation records.

## Traceability

- Requirements: `CP-S1-09`, `CP-S1-10`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-005-01-evaluator-assignment-and-draft-reuse`
- Planned build note: `2026-08-05-technical-evaluation-and-approval-reconstruction.md`

## Notes and scope

- In scope:
  - separate evaluation document per evaluator
  - reopen existing draft instead of creating duplicates
  - hide evaluator actions from non-selected users
- Out of scope:
  - final technical approval UX
  - commercial recommendation workflow
- Assumptions:
  - assigned evaluator identity is the primary ownership key for draft reuse

## Acceptance criteria

1. Given selected evaluators are assigned to an RFQ, when they open evaluation, then each evaluator gets their own evaluation document.
2. Given an assigned evaluator already has a draft, when they reopen evaluation, then the existing draft is used instead of creating a duplicate.
3. Given a user was not selected as an evaluator, when they view the RFQ, then evaluator actions are not shown for them.

## Verification plan

- Local checks:
  - review evaluator-document reuse behavior
- Automated tests:
  - technical evaluation assignment checks where available
- Manual review or demo:
  - send RFQ to multiple evaluators and reopen drafts
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: Evaluator assignment and draft reuse behavior delivered in the technical-evaluation slice.
- Follow-up work: stronger RFQ-level approval UX and workspace visibility.
