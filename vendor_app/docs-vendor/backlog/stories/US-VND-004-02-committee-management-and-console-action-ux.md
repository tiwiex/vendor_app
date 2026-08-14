# US-VND-004-02: Improve committee management and action UX in the console

## Header

- Story ID: `US-VND-004-02`
- Title: Improve committee management and action UX in the console
- Epic: `EPIC-VND-004`
- State: In progress

## Story statement

**As a** C&P officer, **I want** committee setup and RFQ action surfaces to be manageable from the console **so that** operational users are not forced into backend navigation for routine workflow actions.

## Traceability

- Requirements: `CP-X02`, `CP-X08`
- Priority: Should
- Dependencies: None
- Planned branch: `story/us-vnd-004-02-committee-management-and-console-action-ux`
- Planned build note: `2026-08-05-cp-console-foundation-reconstruction.md`

## Notes and scope

- In scope:
  - committee configuration from the console
  - clearer RFQ action exposure by role and stage
  - summary visibility for committee progress and tasks
- Out of scope:
  - evaluator scoring logic
  - supplier portal UX
- Assumptions:
  - committee management should stay on the console for daily use

## Acceptance criteria

1. Given a C&P user works from the console, when they need committee-related RFQ actions, then they can reach them clearly from the working surface.
2. Given a user lacks the right role or assignment, when they view RFQ actions, then committee and evaluation actions are hidden appropriately.
3. Given committee progress must be understood quickly, when RFQ summaries are reviewed, then the task state is understandable without backend digging.

## Verification plan

- Local checks:
  - review console role-based action rendering
- Automated tests:
  - console action checks where available
- Manual review or demo:
  - verify committee management and stage actions from the C&P console
- Documentation updates:
  - epic link
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work: continue simplifying committee and RFQ action surfaces as usage expands.
