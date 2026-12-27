# US-VND-002-08: Show Material Request as Requisition with REQ- naming

## Header

- Story ID: `US-VND-002-08`
- Title: Show Material Request as Requisition with REQ- naming
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** department requester, **I want** the Material Request form to read Requisition and to number new records with `REQ-` **so that** internal requests use the business name and series instead of ERPNext's material wording.

## Traceability

- Requirements: `CP-S1-01`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-002-07-console-watch-and-requisition-naming`
- Planned build note: [2026-12-27-us-vnd-002-08-requisition-label-and-req-naming.md](../../build-logs/2026-12-27-us-vnd-002-08-requisition-label-and-req-naming.md)

## Notes and scope

- In scope:
  - Material Request form, list, and console labels read Requisition
  - new records default to naming series `REQ-.YYYY.-`
  - existing `MAT-MR-` records keep their current names
- Out of scope:
  - renaming the underlying DocType
  - renaming historical `MAT-MR-` documents
- Assumptions:
  - ERPNext continues to store the records as Material Request
  - `MAT-MR-.YYYY.-` remains available so older drafts can still be saved

## Acceptance criteria

1. Given a user opens the Material Request form or list, when the page renders, then the visible title reads Requisition.
2. Given a user creates a new requisition, when the record is saved, then its name starts with `REQ-`.
3. Given existing `MAT-MR-` requisitions, when the naming change is applied, then those records keep their original names.

## Verification plan

- Local checks:
  - form and list scripts
  - naming-series patch
- Automated tests:
  - `vendor_app.tests.test_console_watch_and_requisition`
- Manual review or demo:
  - migrate the development site and confirm a new draft uses `REQ-`
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - Property Setters for Material Request naming series
  - existing records are not renamed

## Completion evidence

- Pull request: Not opened
- Verification summary: Existing form title read Requisition, new form defaulted to `REQ-.YYYY.-`, and `MAT-MR-2026-00001` kept its original name.
- Follow-up work:
