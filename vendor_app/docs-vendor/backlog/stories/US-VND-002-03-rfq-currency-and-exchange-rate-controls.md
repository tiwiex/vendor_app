# US-VND-002-03: Finalize RFQ currency and exchange-rate controls

## Header

- Story ID: `US-VND-002-03`
- Title: Finalize RFQ currency and exchange-rate controls
- Epic: `EPIC-VND-002`
- State: Done

## Story statement

**As a** C&P officer, **I want** RFQ currency and readable exchange-rate handling to be explicit and reliable **so that** suppliers quote against the intended commercial basis.

## Traceability

- Requirements: `CP-S1-06`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-002-03-rfq-currency-and-exchange-rate-controls`
- Planned build note: `2026-08-05-rfq-draft-and-sourcing-hardening-reconstruction.md`

## Notes and scope

- In scope:
  - explicit RFQ currency choice
  - readable exchange-rate input synced to ERPNext conversion values
  - quotation-draft inheritance of RFQ currency context
- Out of scope:
  - commercial comparison reporting
  - payment-side FX handling
- Assumptions:
  - suppliers should not infer RFQ currency from defaults

## Acceptance criteria

1. Given an RFQ is being created, when the user has not selected a currency, then the RFQ cannot proceed.
2. Given the user enters a readable exchange rate, when the RFQ is saved, then the human-readable rate and ERPNext conversion values stay synchronized.
3. Given a supplier saves a quotation draft, when the draft is reopened, then it inherits the intended RFQ currency context consistently.

## Verification plan

- Local checks:
  - review RFQ currency validations
- Automated tests:
  - RFQ currency checks where available
- Manual review or demo:
  - create RFQ with explicit currency and verify supplier draft inheritance
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: RFQ currency hardening delivered and backfilled in sourcing reconstruction notes.
- Follow-up work: Extend the same clarity to request-mode-specific RFQ behavior.
