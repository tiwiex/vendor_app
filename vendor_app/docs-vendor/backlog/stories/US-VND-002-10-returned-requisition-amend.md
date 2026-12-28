# US-VND-002-10: Amend returned requisitions without a cancel step

## Header

- Story ID: `US-VND-002-10`
- Title: Amend returned requisitions without a cancel step
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** department requester, **I want** a returned requisition to open as an editable amendment **so that** I can correct it and resubmit without cancelling the submitted document myself.

## Traceability

- Requirements: `CP-S1-01`
- Priority: Must
- Dependencies: `US-VND-002-08`, `US-VND-002-09`
- Planned branch: `story/us-vnd-002-10-returned-requisition-amend`
- Planned build note: [2026-12-28-us-vnd-002-10-returned-requisition-amend.md](../../build-logs/2026-12-28-us-vnd-002-10-returned-requisition-amend.md)

## Notes and scope

- In scope:
  - return cancels the submitted requisition and creates an amendment
  - requester opens the amended draft directly
  - resubmitting the amendment returns it to Pending Approval
- Out of scope:
  - changing approval authority routing
  - amending requisitions that already have purchase orders or RFQs if cancel is blocked
- Assumptions:
  - Frappe amendment naming remains the standard cancelled-document amendment path
  - the requester remains the owner of the amended draft

## Acceptance criteria

1. Given a submitted requisition is returned, when the return completes, then the original is cancelled and an amended draft exists for the requester.
2. Given a requester opens a returned requisition, when the form loads, then the amended draft opens in edit mode and no cancel step is required.
3. Given the requester corrects and submits the amendment, when submit completes, then the requisition returns to Pending Approval.

## Verification plan

- Local checks:
  - return creates a cancelled original and an amended draft
- Automated tests:
  - `vendor_app.tests.test_returned_requisition_amend`
- Manual review or demo:
  - Adaora opens returned `REQ-2026-00001` on the development site
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - existing returned submitted requisitions are amended on migrate

## Completion evidence

- Pull request: https://github.com/tiwiex/vendor_app/pull/2
- Verification summary: Development-site migrate converted returned `REQ-2026-00001` into cancelled original plus draft `REQ-2026-00001-1`. Impersonating Adaora, both console Open and the original URL opened the editable amendment with Submit and no Cancel. Focused unit tests passed. Browser resubmit is still pending so the quantity can be corrected. See [2026-12-28-us-vnd-002-10-returned-requisition-amend.md](../../build-logs/2026-12-28-us-vnd-002-10-returned-requisition-amend.md).
