# Build Log: Watch C&P Console for new records

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Author | Cursor agent session |
| Story | `US-VND-002-07` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-X02` |
| Branch | `story/us-vnd-002-07-console-watch-and-requisition-naming` |
| Pull request | Not opened |
| Status | In progress |

## Intended outcome

The C&P Console should load newly created records without a manual refresh.

## Starting context

The console already listened for `doc_update` and `list_update`, but it never joined the DocType rooms Frappe uses for list updates. The silent poll also skipped the Requisition view.

## Plan

1. Subscribe the console to watched DocTypes.
2. Refresh the current view when those records change, including Requisitions.
3. Verify the script and, if login is available, the live console.

## Work performed

The console now subscribes to watched DocTypes and includes Requisition in the silent poll. Earlier in this session, a draft requisition appeared on the open console without a manual refresh and was then deleted. Later, `vendor.cp@ingentia.test` opened `/app/cp-console` successfully.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-X02` | Console script subscribes with `frappe.realtime.doctype_subscribe` | Pass |
| AC 2 / `CP-X02` | Earlier browser check: a new requisition appeared on the open Requisition view without Refresh | Pass |
| AC 3 | Source-item selection preservation was not rechecked in the later test-user session | Partial |
| Unit tests | `test_console_watch_and_requisition` passed | Pass |

## Material changes

- `vendor_app/vendor_app/page/cp_console/cp_console.js`: DocType room subscription and Requisition silent poll.

## Deviations and remaining risks

- Source Items checkbox preservation during silent refresh was not re-verified after the later login checks.

## Next action

Include this story in the Vendor App pull request to remote `develop`. Related story: [US-VND-002-07](../backlog/stories/US-VND-002-07-console-live-record-watcher.md).
