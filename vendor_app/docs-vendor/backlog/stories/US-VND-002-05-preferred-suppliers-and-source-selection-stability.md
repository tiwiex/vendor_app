# US-VND-002-05: Capture preferred suppliers and preserve source selections

## Header

- Story ID: `US-VND-002-05`
- Title: Capture preferred suppliers and preserve source selections
- Epic: `EPIC-VND-002`
- State: Proposed

## Story statement

**As a** C&P officer, **I want** requisitions to carry preferred suppliers and source-item selections to survive refreshes **so that** RFQ preparation keeps departmental context without losing work.

## Traceability

- Requirements: `CP-S1-04`, `CP-S2-03`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-002-05-preferred-suppliers-and-source-selection-stability`
- Planned build note: `2026-08-14-us-vnd-002-05-preferred-suppliers-and-source-selection-stability.md`

## Notes and scope

- In scope:
  - preferred supplier child-table support on Material Request
  - RFQ preparation visibility for preferred supplier context
  - stabilization of source-item checkbox state during background or quiet refresh
- Out of scope:
  - supplier invitation rules
  - technical evaluation routing
  - contract-stage supplier selection
- Assumptions:
  - preferred suppliers guide C&P sourcing but do not remove procurement oversight
  - source-item refresh is happening asynchronously enough to erase visible checkbox state

## Acceptance criteria

1. Given a requesting department prepares a requisition, when they nominate preferred suppliers, then those suppliers are captured in a structured child table.
2. Given C&P opens requisition source items for RFQ preparation, when preferred suppliers exist, then that context is visible during sourcing preparation.
3. Given source items are checked during RFQ preparation, when the source-item list refreshes quietly in the background, then the selected checkboxes are not cleared unexpectedly.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-002`
- Automated tests:
  - source-selection persistence checks where available
- Manual review or demo:
  - add preferred suppliers to a Material Request
  - verify preferred-supplier context appears in RFQ preparation
  - verify quiet source refresh no longer clears selected rows
- Documentation updates:
  - epic story list
  - story file
- Data or migration impact:
  - Material Request customization likely required

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
