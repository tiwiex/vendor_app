# US-VND-002-04: Add RFQ request modes and controlled deadline reopening

## Header

- Story ID: `US-VND-002-04`
- Title: Add RFQ request modes and controlled deadline reopening
- Epic: `EPIC-VND-002`
- State: In Progress

## Story statement

**As a** C&P officer, **I want** RFQs to support the right request mode and approved deadline shifts **so that** sourcing behavior matches the procurement method in use.

## Traceability

- Requirements: `CP-S2-01`, `CP-S2-02`, `CP-S2-04`
- Priority: Must
- Dependencies: `US-VND-002-03`
- Planned branch: `story/us-vnd-002-04-rfq-request-modes-and-deadline-reopening`
- Planned build note: `2026-08-14-us-vnd-002-04-rfq-request-modes-and-deadline-reopening.md`

## Notes and scope

- In scope:
  - RFQ request mode selection for quotation-only, staged RFP, and double-envelope paths
  - deadline extension and controlled reopen flow for distributed RFQs
  - opening and closing date-time validation for invalid or expired combinations
- Out of scope:
  - supplier technical evaluation scoring logic
  - award and commercial evaluation workflow
  - supplier training assets
- Assumptions:
  - request mode affects both user expectations and downstream system behavior
  - reopening a closed RFQ requires explicit approval context and auditability

## Acceptance criteria

1. Given a new sourcing request, when C&P prepares the RFQ, then they can select quotation-only, staged RFP, or double-envelope mode explicitly.
2. Given a closed RFQ receives approved deadline extension, when C&P updates the submission deadline, then the RFQ can reopen through a controlled and auditable path.
3. Given an RFQ date or time combination is invalid or already expired, when the user attempts to submit it, then the system blocks the action with a clear reason.

## Verification plan

- Local checks:
  - confirm the story is linked under `EPIC-VND-002`
- Automated tests:
  - RFQ validation checks where available
- Manual review or demo:
  - create RFQs across the three request modes
  - verify a closed RFQ can reopen only through the approved extension path
  - verify invalid past closing date/time combinations are blocked
- Documentation updates:
  - epic story list
  - story file
- Data or migration impact:
  - possible new RFQ mode field or workflow metadata

## Completion evidence

- Pull request:
- Verification summary: RFQ mode field, deadline submit validation, controlled deadline extension API, and quotation-only technical-evaluation suppression implemented; migrate/build and manual flow verification pending.
- Follow-up work: Confirm whether staged RFP and double-envelope need deeper opening-path divergence beyond the shared technical workflow now in place.
