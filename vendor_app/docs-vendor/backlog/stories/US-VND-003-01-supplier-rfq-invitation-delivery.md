# US-VND-003-01: Resolve supplier RFQ invitation delivery

## Header

- Story ID: `US-VND-003-01`
- Title: Resolve supplier RFQ invitation delivery
- Epic: `EPIC-VND-003`
- State: In progress

## Story statement

**As a** supplier, **I want** RFQ invitations to arrive with the right portal link and instructions **so that** I can act without relying on internal users to explain the next step.

## Traceability

- Requirements: `CP-X01`, `CP-X04`
- Priority: Must
- Dependencies: None
- Planned branch: `story/us-vnd-003-01-supplier-rfq-invitation-delivery`
- Planned build note: `2026-08-05-supplier-portal-and-onboarding-reconstruction.md`

## Notes and scope

- In scope:
  - supplier invitation recipient resolution
  - usable portal links and instructions
  - send-status credibility
- Out of scope:
  - fully configurable template management
  - supplier training content
- Assumptions:
  - missing or weak invitation content still creates operational support burden

## Acceptance criteria

1. Given a submitted RFQ, when supplier invitation emails are sent, then they go to the correct supplier portal users.
2. Given no configured email template exists, when the invitation is sent, then a usable in-code fallback message is used.
3. Given invitation delivery fails or nothing was queued, when send status is reviewed, then success is not shown falsely.

## Verification plan

- Local checks:
  - review supplier invitation resolution logic
- Automated tests:
  - mail/template fallback checks where available
- Manual review or demo:
  - submit RFQ and verify supplier invitation content and recipients
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work: configurable procurement templates.
