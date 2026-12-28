# US-VND-002-11: Show C&P action steps in the admin console

## Header

- Story ID: `US-VND-002-11`
- Title: Show C&P action steps in the admin console
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** C&P administrator, **I want** an Action Log view in C&P Console **so that** I can see each requisition and console action step without opening every document timeline.

## Traceability

- Requirements: `CP-S1-01`, `CP-X02`
- Priority: Must
- Dependencies: `US-VND-002-09`, `US-VND-002-10`
- Planned branch: `story/us-vnd-002-11-console-action-log`
- Planned build note: [2026-12-28-us-vnd-002-11-console-action-log.md](../../build-logs/2026-12-28-us-vnd-002-11-console-action-log.md)

## Notes and scope

- In scope:
  - record requisition create, submit, stop, approve, return, cancel, amend, and resubmit
  - record C&P Console user switches
  - show those steps in an admin-only Action Log view
  - backfill existing requisition history on the development site
- Out of scope:
  - RFQ, quotation, and purchase-order action logging
  - requester access to the Action Log
- Assumptions:
  - C&P Admin, Purchase Manager, and System Manager are the admin console users for this view

## Acceptance criteria

1. Given a requisition is created, submitted, returned, amended, or resubmitted, when the action completes, then a matching Action Log row is stored.
2. Given a C&P Admin opens C&P Console, when they open Action Log, then they see the action steps with user, time, document, and details.
3. Given a C&P Requisition user opens C&P Console, when the console loads, then Action Log is not available.

## Verification plan

- Local checks:
  - Action Log view, permission row, and logging helpers
- Automated tests:
  - `vendor_app.tests.test_console_action_log`
- Manual review or demo:
  - C&P Admin Action Log and Adaora console on the development site
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - new CP Action Log DocType
  - Vendor Settings console permission row
  - backfill of existing requisition comments and labels

## Completion evidence

- Pull request: https://github.com/tiwiex/vendor_app/pull/2
- Verification summary: Development-site migrate created `CP Action Log` and backfilled 17 requisition steps. `vendor.cp@ingentia.test` opened C&P Console Action Log and saw the `REQ-2026-00001` return, cancel, and amend history. Adaora did not see Action Log. Focused unit tests passed. See [2026-12-28-us-vnd-002-11-console-action-log.md](../../build-logs/2026-12-28-us-vnd-002-11-console-action-log.md).
