# EPIC-VND-005: Technical evaluation and approval

## Outcome

The system supports evaluator assignment, per-evaluator scoring, average score benchmarking, and final technical approval before any commercial progression.

## Scope and success

This epic covers technical bid evaluation after opening. It succeeds when evaluators can work independently, approvers can gate outcomes, and commercial progression follows approved average scores rather than manual interpretation.

## Stories

### US-VND-005-01: Stabilize evaluator assignment and draft reuse

**As a** technical evaluator, **I want** my RFQ evaluation to open my assigned document and reuse my existing draft **so that** I do not create duplicate or shared evaluation records.

- Requirements: CP-S1-09, CP-S1-10
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. Each selected evaluator receives a separate evaluation document for the RFQ.
2. Reopening an assigned evaluation returns the existing draft rather than creating a duplicate.
3. Non-selected users do not see evaluator actions for that RFQ.

### US-VND-005-02: Enforce average-score and final-approval gating

**As a** C&P officer or final approver, **I want** technical scores averaged and approved before commercial progression **so that** vendors only move forward after the required control points are met.

- Requirements: CP-S1-09, CP-S1-10, CP-S1-11
- Priority: Must
- Dependencies: US-VND-005-01

Acceptance criteria:

1. Supplier technical outcomes are calculated from the average of evaluator scores.
2. Commercial opening remains blocked until all active technical evaluations are approved.
3. RFQ actions expose `Send for Approval` and `Technical Final Approval` at the correct points in the workflow.

### US-VND-005-03: Improve evaluation summary and approval UX

**As a** C&P user, **I want** RFQ-level technical evaluation summaries to be understandable from the console **so that** I can see who evaluated, what the averages are, and which suppliers passed.

- Requirements: CP-S1-10, CP-S1-11, CP-X06
- Priority: Should
- Dependencies: US-VND-005-02

Acceptance criteria:

1. RFQ summaries show evaluator names, statuses, scores, and average pass/fail outcomes.
2. Final approvers can reach the right evaluation document without guessing.
3. Commercial totals remain hidden while technical approval is still pending.

