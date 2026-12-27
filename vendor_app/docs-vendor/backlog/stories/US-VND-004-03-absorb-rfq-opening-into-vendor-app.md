# US-VND-004-03: Absorb RFQ opening into Vendor App

## Header

- Story ID: `US-VND-004-03`
- Title: Absorb RFQ opening into Vendor App
- Epic: `EPIC-VND-004`
- State: In progress

## Story statement

**As a** C&P officer, **I want** committee opening, sealing, and bid-status controls to live in Vendor App **so that** the Ingentia development site can run the full RFQ opening workflow without a second procurement app.

## Traceability

- Requirements: `CP-X05`, `CP-X02`, `CP-X08`
- Priority: Must
- Dependencies: `US-VND-004-01`, `US-VND-005-02`
- Planned branch: `story/us-vnd-004-03-absorb-rfq-opening`
- Planned build note: [2026-12-27-us-vnd-004-03-absorb-rfq-opening.md](../../build-logs/2026-12-27-us-vnd-004-03-absorb-rfq-opening.md)

## Notes and scope

- In scope:
  - Committee, signature, minutes, and RFQ Opening Settings DocTypes
  - RFQ closing, committee, sealing, two-stage opening, and Supplier Quotation visibility
  - Console, ToDo, and RFQ form/list opening actions
- Out of scope:
  - Uninstalling `rfq_opening_process` from non-Ingentia sites
  - Live-site rollout
- Assumptions:
  - The Ingentia development site does not currently have `rfq_opening_process` installed
  - DocType and field names stay the same so existing vendor_app evaluation code continues to work

## Acceptance criteria

1. Given Vendor App is installed, when the site is migrated, then Committee, RFQ Opening Settings, and RFQ closing fields exist without `rfq_opening_process`.
2. Given a sealed Supplier Quotation, when a non-Administrator user opens the list or form, then prices stay hidden until commercial opening.
3. Given a closed RFQ, when committee members complete technical opening, then commercial opening still waits for approved technical evaluation.
4. Given the RFQ list, when it renders, then both Send for Evaluation and bid-status pills remain available.

## Verification plan

- Local checks:
  - import and hook review
  - focused unit tests for sealing and ownership
- Automated tests:
  - `vendor_app.tests.test_rfq_opening`
- Manual review or demo:
  - migrate the Ingentia development site and confirm Committee and RFQ Opening Settings exist
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - new DocTypes and custom fields on the development site

## Completion evidence

- Pull request: Not opened
- Verification summary: Opening DocTypes and fields are present on `dev-ingentia.erpnow.com.ng` after migrate. Seven ownership and sealing tests passed. Desk review is pending login, and the development site currently has no RFQs or Supplier Quotations. Build log: [2026-12-27-us-vnd-004-03-absorb-rfq-opening.md](../../build-logs/2026-12-27-us-vnd-004-03-absorb-rfq-opening.md)
- Follow-up work: desk review of opening screens; uninstall `rfq_opening_process` only on sites that still have it, after a data migration.
