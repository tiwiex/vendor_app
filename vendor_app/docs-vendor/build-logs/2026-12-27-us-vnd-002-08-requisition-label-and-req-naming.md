# Build Log: Show Material Request as Requisition with REQ- naming

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Author | Cursor agent session |
| Story | `US-VND-002-08` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-S1-01` |
| Branch | `story/us-vnd-002-07-console-watch-and-requisition-naming` |
| Pull request | Not opened |
| Status | In progress |

## Intended outcome

Users should see Material Request as Requisition, and new records should use a `REQ-` naming series.

## Starting context

The console already says Requisition, but the ERPNext form and list still said Material Request. The development site numbered requisitions as `MAT-MR-2026-00001` and `MAT-MR-2026-00002`.

## Plan

1. Override the Material Request form and list labels.
2. Add `REQ-.YYYY.-` as the default naming series.
3. Migrate the development site and confirm existing `MAT-MR-` names stay unchanged.

## Work performed

Form and list scripts now set the Requisition title. The naming patch adds `REQ-.YYYY.-` as the default and keeps `MAT-MR-.YYYY.-`. After an earlier browser check, the existing-form title still showed the Material Request heading, so the form script now reapplies the Requisition title after refresh.

### Commands and observations

```text
$ python -m unittest vendor_app.tests.test_console_watch_and_requisition
requisition script, translation, and series checks passed
```

Browser review on `https://dev-ingentia.erpnow.com.ng`:
- `/app/material-request/MAT-MR-2026-00001` title was `Requisition MAT-MR-2026-00001`
- `/app/material-request/new` title was `New Requisition` and naming series was `REQ-.YYYY.-`

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-S1-01` | Existing and new Material Request forms showed Requisition titles | Pass |
| AC 2 / `CP-S1-01` | New form defaulted to `REQ-.YYYY.-`. A draft `REQ-2026-00001` was created earlier and then deleted | Pass |
| AC 3 / `CP-S1-01` | Existing `MAT-MR-2026-00001` kept its original name | Pass |

## Material changes

- `vendor_app/public/js/material_request.js`: Requisition form title and default series.
- `vendor_app/public/js/material_request_list.js`: Requisition list title.
- `vendor_app/translations/en.csv`: Material Request label.
- `vendor_app/patches/set_requisition_naming_and_labels.py`: default `REQ-` series.

## Deviations and remaining risks

- The underlying DocType remains Material Request.
- Historical `MAT-MR-` records were not renamed.

## Next action

Include this story in the Vendor App pull request to remote `develop`. Related story: [US-VND-002-08](../backlog/stories/US-VND-002-08-requisition-label-and-req-naming.md).
