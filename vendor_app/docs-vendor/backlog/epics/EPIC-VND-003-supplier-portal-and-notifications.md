# EPIC-VND-003: Supplier portal and notifications

## Outcome

Suppliers can receive RFQs, save drafts, submit quotations, and understand what action is required through a reliable portal and notification experience.

## Scope and success

This epic covers the supplier-facing side of procurement. It succeeds when supplier users are correctly mapped, invited, guided, and prevented from invalid actions after expiry.

## Stories

### US-VND-003-01: Resolve supplier RFQ invitation delivery

**As a** supplier, **I want** RFQ invitations to arrive with the right portal link and instructions **so that** I can act without relying on internal users to explain the next step.

- Requirements: CP-X01, CP-X04
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. Given a submitted RFQ, when supplier invitation emails are sent, then they go to the correct supplier portal users.
2. If no configured email template exists, a usable in-code fallback message is sent.
3. RFQ send status does not falsely indicate success when no invitation was actually queued.

### US-VND-003-02: Improve supplier draft and expiry behavior

**As a** supplier, **I want** draft saving and expiry handling to behave predictably **so that** I do not lose work or mistakenly think an expired quotation can still be submitted.

- Requirements: CP-S1-07
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. A supplier can save draft successfully before RFQ expiry.
2. An expired draft no longer presents a misleading submit path.
3. RFQ and quotation list states distinguish draft-in-progress from expired/closed correctly.

### US-VND-003-03: Add configurable notification templates for procurement events

**As a** system administrator or C&P owner, **I want** procurement emails to resolve through configurable templates with fallback behavior **so that** business copy can change without code edits.

- Requirements: CP-S1-16
- Priority: Should
- Dependencies: US-VND-003-01

Acceptance criteria:

1. Procurement notification events resolve a custom template when one is configured and active.
2. If no custom template exists, the current safe fallback content is used.
3. The supported events and merge fields are documented.

