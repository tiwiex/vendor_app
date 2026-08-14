# US-VND-001-02: Add build-note and PR traceability conventions

## Header

- Story ID: `US-VND-001-02`
- Title: Add build-note and PR traceability conventions
- Epic: `EPIC-VND-001`
- State: Done

## Story statement

**As a** maintainer, **I want** each story branch and pull request to reference story and requirement IDs **so that** review and audit context do not depend on chat history.

## Traceability

- Requirements: `CP-X03`, product goal 5
- Priority: Should
- Dependencies: `US-VND-001-01`
- Planned branch: `story/us-vnd-001-02-build-note-and-pr-traceability-conventions`
- Planned build note: `2026-08-05-vendor-delivery-structure-backfill.md`

## Notes and scope

- In scope:
  - story, branch, and PR naming guidance
  - build-log conventions
  - verification-evidence expectations
- Out of scope:
  - GitHub workflow automation
  - release-process automation
- Assumptions:
  - story IDs remain the primary delivery identifiers

## Acceptance criteria

1. Given the development process is reviewed, when a maintainer checks the conventions, then story, branch, and PR naming are clearly defined.
2. Given active implementation work is reviewed, when the reviewer checks references, then requirement IDs can be connected back to the business request.
3. Given a workflow-sensitive change is delivered, when the evidence is checked, then the expected verification trail is documented.

## Verification plan

- Local checks:
  - review `docs-vendor/DEVELOPMENT_PROCESS.md`
  - review `docs-vendor/build-logs/README.md`
- Automated tests:
  - none
- Manual review or demo:
  - verify conventions are sufficient for branch-based delivery and review
- Documentation updates:
  - development process
  - build-log conventions
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary: Conventions documented as part of the delivery-structure baseline.
- Follow-up work: Keep story IDs and build logs current for every new vendor change.
