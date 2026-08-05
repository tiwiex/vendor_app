# EPIC-VND-006: Commercial, award, and post-award operations

## Outcome

The procurement flow continues cleanly from approved technical outcomes into commercial evaluation, award evidence, and downstream receipt-side operations.

## Scope and success

This epic covers the work that begins after technical approval and is still largely backlog. It succeeds when commercial-stage decisions and post-award continuity are visible and auditable in-system.

## Stories

### US-VND-006-01: Add commercial evaluation and Tender Board submission flow

**As a** C&P officer, **I want** commercial evaluation outcomes captured and routed to Tender Board **so that** award recommendation is traceable in the system.

- Requirements: CP-S1-12
- Priority: Must
- Dependencies: EPIC-VND-005 outcomes

Acceptance criteria:

1. Commercial evaluation can be recorded against the RFQ or comparison result.
2. Tender Board submission state and supporting information are visible.
3. The workflow clearly distinguishes technical approval from commercial recommendation.

### US-VND-006-02: Support award-document capture

**As a** C&P officer, **I want** award documents and related evidence attached to the procurement record **so that** downstream procurement actions can reference the actual decision package.

- Requirements: CP-S1-13
- Priority: Must
- Dependencies: US-VND-006-01

Acceptance criteria:

1. Award documentation can be uploaded and linked to the relevant procurement record.
2. Users can locate the award evidence from the working RFQ or downstream purchasing context.
3. The feature supports audit review without external file hunting.

### US-VND-006-03: Represent award instrument and receipt continuity

**As a** procurement or receiving user, **I want** PO-versus-contract guidance and GRM continuity represented in the system **so that** the final procurement path remains consistent after award.

- Requirements: CP-S1-14, CP-S1-15
- Priority: Should
- Dependencies: None

Acceptance criteria:

1. The product can express whether the award should proceed as PO or contract for the identified use case.
2. Goods receipt continuity is documented or linked through Purchase Receipt / GRM.
3. Users can follow the procurement trail from award into receipt.

