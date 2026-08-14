# US-VND-003-02: Improve supplier draft and expiry behavior

## Header

- Story ID: `US-VND-003-02`
- Title: Improve supplier draft and expiry behavior
- Epic: `EPIC-VND-003`
- State: Done

## Story statement

**As a** supplier, **I want** draft saving and expiry handling to behave predictably **so that** I do not lose work or mistakenly think an expired quotation can still be submitted.

## Traceability

- Requirements: `CP-S1-07`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-003-02-supplier-draft-and-expiry-behavior`
- Planned build note: `2026-08-05-supplier-portal-and-onboarding-reconstruction.md`

## Notes and scope

- In scope:
  - draft-save reliability before expiry
  - expired-draft closure behavior
  - clearer RFQ and quotation list states
- Out of scope:
  - invitation-template management
  - commercial evaluation flow
- Assumptions:
  - supplier trust depends on draft and expiry behaving consistently

## Acceptance criteria

1. Given a supplier opens an RFQ before expiry, when they save draft, then the draft saves successfully.
2. Given a quotation draft expires, when the supplier reopens it, then the system does not present a misleading submit path.
3. Given RFQ and quotation lists are reviewed, when states are shown, then draft-in-progress and expired/closed are distinguished correctly.

## Verification plan

- Local checks:
  - review draft and expiry status handling
- Automated tests:
  - supplier quotation draft checks where available
- Manual review or demo:
  - save a supplier draft before expiry and verify closed behavior after expiry
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: Supplier draft and expiry hardening delivered in the supplier-portal flow.
- Follow-up work: richer supplier notification copy and training.
