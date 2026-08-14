# US-VND-006-03: Represent award instrument and receipt continuity

## Header

- Story ID: `US-VND-006-03`
- Title: Represent award instrument and receipt continuity
- Epic: `EPIC-VND-006`
- State: Proposed

## Story statement

**As a** procurement or receiving user, **I want** PO-versus-contract guidance and GRM continuity represented in the system **so that** the final procurement path remains consistent after award.

## Traceability

- Requirements: `CP-S1-14`, `CP-S1-15`
- Priority: Should
- Dependencies: None
- Planned branch: `story/us-vnd-006-03-award-instrument-and-receipt-continuity`
- Planned build note: `2026-08-14-us-vnd-006-03-award-instrument-and-receipt-continuity.md`

## Notes and scope

- In scope:
  - represent PO versus contract guidance at award time
  - connect goods receipt / GRM continuity to the procurement trail
  - support downstream users following award into receipt
- Out of scope:
  - full contract-lifecycle management
  - warehouse-process redesign
- Assumptions:
  - procurement traceability should not stop once commercial award is made

## Acceptance criteria

1. Given an award is ready to proceed, when users inspect the award context, then the product can express whether the path should continue as PO or contract.
2. Given goods are received, when receipt is recorded through Purchase Receipt / GRM, then users can follow the procurement trail from award into receipt.
3. Given downstream operational users review the record, when they inspect fulfillment context, then the handoff from award to receipt is understandable.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-006`
- Automated tests:
  - none yet
- Manual review or demo:
  - review the end-to-end award-to-receipt traceability path
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - possible award/receipt linkage additions

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
