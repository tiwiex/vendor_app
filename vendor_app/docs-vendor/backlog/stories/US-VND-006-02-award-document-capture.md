# US-VND-006-02: Support award-document capture

## Header

- Story ID: `US-VND-006-02`
- Title: Support award-document capture
- Epic: `EPIC-VND-006`
- State: Proposed

## Story statement

**As a** C&P officer, **I want** award documents and related evidence attached to the procurement record **so that** downstream procurement actions can reference the actual decision package.

## Traceability

- Requirements: `CP-S1-13`
- Priority: Must
- Dependencies: `US-VND-006-01`
- Planned branch: `story/us-vnd-006-02-award-document-capture`
- Planned build note: `2026-08-14-us-vnd-006-02-award-document-capture.md`

## Notes and scope

- In scope:
  - upload and link award evidence
  - find award evidence from the RFQ and downstream context
  - support audit review without external file hunting
- Out of scope:
  - document-management system integration
  - contract-lifecycle workflows
- Assumptions:
  - award evidence is a core audit artifact

## Acceptance criteria

1. Given an award decision exists, when users upload supporting documents, then the files link to the right procurement record.
2. Given downstream users need the award package, when they inspect the RFQ or purchasing context, then the evidence is easy to locate.
3. Given audit review occurs, when evidence is checked, then users can review it without hunting outside the system.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-006`
- Automated tests:
  - document-link checks where available
- Manual review or demo:
  - upload and retrieve award evidence from the working record
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - attachment or award-link data changes possible

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
