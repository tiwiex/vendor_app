# Build Log: Amend returned requisitions without a cancel step

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Author | Cursor agent session |
| Story | `US-VND-002-10` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-S1-01` |
| Branch | `story/us-vnd-002-10-returned-requisition-amend` |
| Pull request | https://github.com/tiwiex/vendor_app/pull/2 |
| Status | In progress |

## Intended outcome

A returned requisition opens as an editable amendment. The requester corrects and resubmits it without cancelling the submitted document.

## Starting context

`REQ-2026-00001` was returned by Administrator with reason "Change quantity." The approval state was Returned, but the document remained submitted with status Pending. Adaora opened it while impersonated and saw a Cancel button.

Return previously only updated the approval fields. Submitted Material Requests stay read-only until they are cancelled and amended.

The current branch still carries uncommitted `US-VND-002-09` and Vendor Settings refresh-loop work.

## Plan

1. On return, cancel the submitted requisition and create an amended draft owned by the requester.
2. Open that amendment when the requester opens the returned requisition.
3. Resubmitting the amendment returns it to Pending Approval.
4. Amend the current returned `REQ-2026-00001` on the development site and verify Adaora can edit it.

## Story context

- Story title: Amend returned requisitions without a cancel step
- Acceptance criteria: return creates an amendment, the requester opens that draft without cancelling, and resubmit returns the requisition to Pending Approval.
- Definition of Done checks: focused unit tests, development-site amendment, and browser review.

## Work performed

Return now records the return reason, cancels the submitted requisition, and creates an amendment owned by the original requester. Opening the cancelled original, or a still-submitted returned requisition, resolves to that amendment. The amendment stays in Returned with the return reason visible, and submit moves it back to Pending Approval.

Migrate on `dev-ingentia.erpnow.com.ng` converted the existing returned `REQ-2026-00001` into cancelled original plus draft `REQ-2026-00001-1`. Gunicorn workers were restarted after the Python change.

### Commands and observations

```text
$ bench --site dev-ingentia.erpnow.com.ng migrate
Patch amend_returned_requisitions ran. REQ-2026-00001 became docstatus 2 / Cancelled.
REQ-2026-00001-1 was created as Draft, owner aoyeocha@ingentiaenergies.com, approval Returned.

$ python -m unittest vendor_app.tests.test_returned_requisition_amend ...
10 tests OK, including console watch and C&P role checks.
```

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Cancel and amend on return | Leave the submitted document Returned and ask the requester to cancel | Frappe amendments require a cancelled original, and the requester should not perform that cancel step |
| Keep the amendment in Returned until resubmit | Reset it to Draft immediately | The requester can still see the return reason while correcting the draft |
| Hide cancelled originals that already have an amendment in C&P Console | Show both original and amendment | The requester should open the editable amendment |

## Problems, failed approaches, and recovery

The first diagnosis confirmed that return left `REQ-2026-00001` submitted, so Adaora saw Cancel. After migrate, opening the cancelled original redirected to `REQ-2026-00001-1`.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 | Development-site query showed `REQ-2026-00001` cancelled and `REQ-2026-00001-1` as Adaora's draft | Pass |
| AC 2 | Impersonating Adaora, console Open and direct open of `REQ-2026-00001` both landed on draft `REQ-2026-00001-1` with Submit, editable quantity, return reason, and no Cancel button | Pass |
| AC 3 | Submit handler now treats Returned like Draft and sets Pending Approval. Browser resubmit was not run so Adaora can still change the quantity | Pending browser resubmit |
| Unit tests | `vendor_app.tests.test_returned_requisition_amend` plus related requisition tests | Pass |

## Material changes

- `vendor_app/utils/requisition_amend.py`: cancel a returned requisition and create the requester-owned amendment.
- `vendor_app/api/console.py`: return creates the amendment; open resolves to it; resubmit returns to Pending Approval.
- `vendor_app/public/js/material_request.js`: open the amendment and show the return reason.
- `vendor_app/vendor_app/page/cp_console/cp_console.js`: console Open resolves to the amendment.
- `vendor_app/patches/amend_returned_requisitions.py`: amend already returned submitted requisitions and grant C&P Requisition amend.

## Deviations and remaining risks

- Browser resubmit of `REQ-2026-00001-1` was left undone so the requester can still correct the quantity.
- Desk list can still show the cancelled original; C&P Console hides it once the amendment exists.
- Cancel can still fail if the requisition is already linked in a way that blocks Material Request cancel.
- Changes are on the development site only. Source is uncommitted. No pull request.

## Lessons learned

A Returned approval state is not enough for correction. Submitted requisitions stay locked until Frappe cancel-and-amend runs.

## Next action

Have Adaora correct `REQ-2026-00001-1` and resubmit it, then confirm the approval state returns to Pending Approval. See [US-VND-002-10](../backlog/stories/US-VND-002-10-returned-requisition-amend.md).
