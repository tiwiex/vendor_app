# Build Log: Show C&P action steps in the admin console

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Author | Cursor agent session |
| Story | `US-VND-002-11` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-S1-01`, `CP-X02` |
| Branch | `story/us-vnd-002-11-console-action-log` |
| Pull request | https://github.com/tiwiex/vendor_app/pull/2 |
| Status | In progress |

## Intended outcome

C&P Admin can open an Action Log view in C&P Console and see each requisition and console action step.

## Starting context

Requisition return and amend now work, but there was no single audit log. The form Activity timeline was split across the cancelled original and the amendment, and cancel/amend were not recorded as their own steps.

The current branch still carries uncommitted `US-VND-002-09`, `US-VND-002-10`, and Vendor Settings refresh-loop work.

## Plan

1. Store C&P action steps in a dedicated log DocType.
2. Record requisition lifecycle steps and console user switches.
3. Add an admin-only Action Log view to C&P Console.
4. Backfill existing requisition history and verify the development site.

## Story context

- Story title: Show C&P action steps in the admin console
- Acceptance criteria: actions are stored, C&P Admin can view them, and requesters cannot.
- Definition of Done checks: focused unit tests, development-site migrate, and browser review.

## Work performed

Added `CP Action Log` and recorded Created, Submitted, Stopped, Reopened, Approved, Returned, Cancelled, Amended, Resubmitted, and User Switched. C&P Console now has an Admin Action Log view for C&P Admin, Purchase Manager, and System Manager. Migrate created the DocType, added the console permission row, and backfilled 17 existing requisition steps.

### Commands and observations

```text
$ bench --site dev-ingentia.erpnow.com.ng migrate
Patch setup_cp_action_log ran. Action Log permission row created. 17 CP Action Log rows backfilled.

$ python -m unittest vendor_app.tests.test_console_action_log ...
10 tests OK, including related requisition console checks.
```

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Dedicated CP Action Log DocType | Reuse form comments only | Admin needs one ordered list across documents |
| Admin-only console view | Show the log to requesters | Action history includes other departments and console user switches |
| Backfill from comments, labels, and document timestamps | Start the log only from new actions | The current returned requisition already has a history that admin needs to see |

## Problems, failed approaches, and recovery

Adaora's console stayed limited to Dashboard and Requisition. After signing in as `vendor.cp@ingentia.test`, Action Log appeared under Admin and listed the `REQ-2026-00001` return, cancel, and amend steps.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 | Backfill and live hooks store requisition steps. Existing `REQ-2026-00001` history includes Created, Submitted, Returned, Stopped, Reopened, Cancelled, and the amendment Created/Amended rows | Pass |
| AC 2 | `vendor.cp@ingentia.test` opened C&P Console Action Log and saw When, User, Action, Document, and Details. Opening `REQ-2026-00001-1` from a log row opened the amendment | Pass |
| AC 3 | Impersonating Adaora, console navigation showed Dashboard and Requisition only. `get_console_data` returned no action logs for that user | Pass |
| Unit tests | `vendor_app.tests.test_console_action_log` | Pass |

## Material changes

- `vendor_app/doctype/cp_action_log/`: stores each action step.
- `vendor_app/utils/cp_action_log.py`: writes and backfills action rows.
- `vendor_app/api/console.py`: returns Action Log rows to permitted console users and records approve, return, and user switch.
- `vendor_app/page/cp_console/cp_console.js`: Admin Action Log view.
- `vendor_app/patches/setup_cp_action_log.py`: console permission and history backfill.

## Deviations and remaining risks

- RFQ, quotation, and purchase-order steps are not logged yet.
- Backfill used the first Pending label as the submit time. Older `MAT-MR-2026-00001` and `MAT-MR-2026-00002` submit rows show January dates from those labels.
- New live actions after this change are recorded with the acting user and current time.
- Changes are on the development site only. Source is uncommitted. No pull request.

## Lessons learned

A usable admin audit view needs its own ordered records. Document comments alone stay split across the cancelled original and the amendment.

## Next action

Review the Action Log with C&P Admin, then decide whether RFQ and purchase-order steps should be added. See [US-VND-002-11](../backlog/stories/US-VND-002-11-console-action-log.md).
