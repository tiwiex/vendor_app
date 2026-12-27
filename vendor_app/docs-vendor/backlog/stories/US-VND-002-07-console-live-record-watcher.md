# US-VND-002-07: Watch C&P Console for new records

## Header

- Story ID: `US-VND-002-07`
- Title: Watch C&P Console for new records
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** C&P officer, **I want** the C&P Console to pick up newly created records without a manual refresh **so that** requisitions, RFQs, and related work appear as soon as they are saved.

## Traceability

- Requirements: `CP-X02`
- Priority: Should
- Dependencies: `US-VND-002-06`
- Planned branch: `story/us-vnd-002-07-console-watch-and-requisition-naming`
- Planned build note: [2026-12-27-us-vnd-002-07-console-live-record-watcher.md](../../build-logs/2026-12-27-us-vnd-002-07-console-live-record-watcher.md)

## Notes and scope

- In scope:
  - subscribe the console to Frappe DocType rooms used by `list_update`
  - refresh the current console view when watched records change
  - include the Requisition view in the silent poll
- Out of scope:
  - redesigning console layout
  - changing permission rules for console views
- Assumptions:
  - users keep the console open while other people create requisitions and RFQs
  - silent refresh must not wipe Source Items selections

## Acceptance criteria

1. Given the C&P Console is open, when a watched record is created or updated, then the current view reloads without a manual refresh.
2. Given the Requisition view is open, when a new Material Request is saved, then the new row appears without clicking Refresh.
3. Given Source Items are selected, when a silent refresh runs, then the selected checkboxes stay selected unless the row is no longer eligible.

## Verification plan

- Local checks:
  - confirm the console script subscribes to watched DocTypes
  - confirm Requisition is included in silent polling
- Automated tests:
  - `vendor_app.tests.test_console_watch_and_requisition`
- Manual review or demo:
  - open the console, create a requisition in another tab, and confirm the console updates
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - none

## Completion evidence

- Pull request: Not opened
- Verification summary: Console subscription checks passed, and a new requisition previously appeared on the open console without a manual refresh. Source Items preservation was not rechecked later.
- Follow-up work: Recheck Source Items selection during a silent refresh.
