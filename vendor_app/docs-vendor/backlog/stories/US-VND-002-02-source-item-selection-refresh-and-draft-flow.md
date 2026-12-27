# US-VND-002-02: Preserve RFQ source item selection through refresh and draft flow

## Header

- Story ID: `US-VND-002-02`
- Title: Preserve RFQ source item selection through refresh and draft flow
- Epic: `EPIC-VND-002`
- State: Done

## Story statement

**As a** C&P officer, **I want** selected requisition source items to survive UI refresh and intermediate workflow steps **so that** I do not lose RFQ setup work.

## Traceability

- Requirements: `CP-S1-04`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-002-02-source-item-selection-refresh-and-draft-flow`
- Planned build note: `2026-08-05-rfq-draft-and-sourcing-hardening-reconstruction.md`

## Notes and scope

- In scope:
  - persist source selections during RFQ preparation
  - preserve work through console refresh and modal reopen
  - avoid stale-selection loss during draft-oriented workflow steps
- Out of scope:
  - preferred supplier capture
  - technical evaluation routing
- Assumptions:
  - the current console refresh pattern can disrupt RFQ preparation

## Acceptance criteria

1. Given selected source requisition items, when the console refreshes or the modal is reopened, then the intended selection is still available.
2. Given an RFQ is generated, when sourcing continues, then the persisted selection is used instead of requiring reselection.
3. Given the user cancels the flow, when stale state should be cleared, then the system removes selection state deliberately rather than accidentally.

## Verification plan

- Local checks:
  - review source-item selection persistence behavior
- Automated tests:
  - selection-state checks where available
- Manual review or demo:
  - select source rows, refresh quietly, and confirm selection remains
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: Historical sourcing hardening reconstructed from prior delivery work.
- Follow-up work: Extend the same stability to the broader source-item workspace UX.
