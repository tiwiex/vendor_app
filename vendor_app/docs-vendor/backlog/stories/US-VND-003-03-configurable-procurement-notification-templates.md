# US-VND-003-03: Add configurable notification templates for procurement events

## Header

- Story ID: `US-VND-003-03`
- Title: Add configurable notification templates for procurement events
- Epic: `EPIC-VND-003`
- State: Proposed

## Story statement

**As a** system administrator or C&P owner, **I want** procurement emails to resolve through configurable templates with fallback behavior **so that** business copy can change without code edits.

## Traceability

- Requirements: `CP-S1-16`
- Priority: Should
- Dependencies: `US-VND-003-01`
- Planned branch: `story/us-vnd-003-03-configurable-procurement-notification-templates`
- Planned build note: `2026-08-14-us-vnd-003-03-configurable-procurement-notification-templates.md`

## Notes and scope

- In scope:
  - configurable procurement notification templates
  - fallback to safe in-code messages
  - documented supported events and merge fields
- Out of scope:
  - external campaign tooling
  - unrelated ERPNext email-template cleanup
- Assumptions:
  - business users need to own message copy without code changes

## Acceptance criteria

1. Given a procurement notification event occurs, when an active custom template exists, then the product uses it.
2. Given no active custom template exists, when the event occurs, then the current safe fallback content is used.
3. Given an administrator needs to maintain message content, when they review the feature, then the supported events and merge fields are documented.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-003`
- Automated tests:
  - template resolution checks where available
- Manual review or demo:
  - exercise at least one configured and one fallback event
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - possible new template configuration records

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
