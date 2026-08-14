# US-VND-006-01: Add commercial evaluation and Tender Board submission flow

## Header

- Story ID: `US-VND-006-01`
- Title: Add commercial evaluation and Tender Board submission flow
- Epic: `EPIC-VND-006`
- State: Proposed

## Story statement

**As a** C&P officer, **I want** commercial evaluation outcomes captured and routed to Tender Board **so that** award recommendation is traceable in the system.

## Traceability

- Requirements: `CP-S1-12`
- Priority: Must
- Dependencies: `EPIC-VND-005` outcomes
- Planned branch: `story/us-vnd-006-01-commercial-evaluation-and-tender-board-flow`
- Planned build note: `2026-08-14-us-vnd-006-01-commercial-evaluation-and-tender-board-flow.md`

## Notes and scope

- In scope:
  - record commercial evaluation outcomes
  - show Tender Board submission state
  - separate technical approval from commercial recommendation
- Out of scope:
  - contract administration
  - receipt processing
- Assumptions:
  - technical progression controls will already be stable before this starts

## Acceptance criteria

1. Given commercial comparison is complete, when C&P records the result, then the outcome is tied to the RFQ or comparison record.
2. Given a recommendation is ready for Tender Board, when the submission state is reviewed, then supporting information is visible.
3. Given users review the workflow, when they inspect the commercial stage, then technical approval and commercial recommendation are clearly distinct.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-006`
- Automated tests:
  - commercial evaluation checks where available
- Manual review or demo:
  - complete a technical-to-commercial progression and inspect Tender Board state
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - likely new state or document fields

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
