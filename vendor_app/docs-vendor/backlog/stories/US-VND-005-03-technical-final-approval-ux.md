# US-VND-005-03: Improve evaluation summary and approval UX

## Header

- Story ID: `US-VND-005-03`
- Title: Improve evaluation summary and approval UX
- Epic: `EPIC-VND-005`
- State: In progress

## Story statement

**As a** C&P user or technical final approver, **I want** RFQ-level technical approval actions to be visible and actionable from the console **so that** final approval is completed before commercial bids are opened.

## Traceability

- Requirements: `CP-S1-10`, `CP-S1-11`, `CP-X06`
- Priority: Should
- Dependencies: `US-VND-005-02`
- Planned branch: `story/us-vnd-005-02-final-approval-actions`
- Planned build note: `2026-08-05-us-vnd-005-03-technical-final-approval-ux.md`

## Notes and scope

- In scope:
  - RFQ console actions for pending final technical approvals
  - Approval summary visibility for selected final approvers
  - Clear approve or reject actions before commercial opening
- Out of scope:
  - New approval doc types
  - Commercial evaluation workflow
  - Email template system rollout
- Assumptions:
  - Final approvers continue to be sourced from the selected committee on the evaluation
  - Existing `Vendor Technical Evaluation` workflow states remain authoritative

## Acceptance criteria

1. Given an RFQ with evaluations in `Pending Final Approval`, when a selected final approver opens the RFQ from the C&P console, then the pending evaluation rows clearly show approval actions.
2. Given a user who is not selected as a final approver for an RFQ evaluation, when they view the RFQ summary, then they do not see approval controls for that evaluation.
3. Given at least one evaluation is still pending final approval, when a user attempts to progress to commercial opening, then the RFQ remains blocked until the approvals are completed.

## Verification plan

- Local checks:
  - `python3 -m py_compile api/technical_evaluation.py api/console.py`
  - `node --check vendor_app/page/cp_console/cp_console.js`
  - `node --check public/js/vendor_technical_evaluation.js`
- Automated tests:
  - Existing RFQ and technical evaluation checks where available
- Manual review or demo:
  - Open RFQ console summary as final approver and verify approve or reject controls
  - Verify non-approvers do not see approval actions
  - Verify commercial bid remains blocked while approval is pending
- Documentation updates:
  - Build log entry
- Data or migration impact:
  - None

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
