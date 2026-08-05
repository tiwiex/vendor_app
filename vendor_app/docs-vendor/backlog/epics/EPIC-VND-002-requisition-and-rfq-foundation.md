# EPIC-VND-002: Requisition and RFQ foundation

## Outcome

C&P can move from approved requisition to valid RFQ with the correct source traceability, documentation, currency handling, and controlled creation flow.

## Scope and success

This epic covers the upstream internal procurement flow before supplier engagement begins. It succeeds when an RFQ can be created from approved requisitions without losing source intent, budget traceability, or basic RFQ data quality.

## Stories

### US-VND-002-01: Enforce budget approval prerequisites on requisitions

**As a** C&P officer, **I want** budget approval evidence required before sourcing starts **so that** procurement cannot proceed without financial authorization.

- Requirements: CP-S1-02, CP-S1-03
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. Given a requisition without budget approval evidence, when a user attempts to move it into sourcing, then the workflow blocks with a clear reason.
2. Given a requisition with budget approval evidence, when an RFQ is created from it, then the audit link or attachment remains accessible from the RFQ.
3. Validation behavior is documented for approvers and C&P users.

### US-VND-002-02: Preserve RFQ source item selection through refresh and draft flow

**As a** C&P officer, **I want** selected requisition source items to survive UI refresh and intermediate workflow steps **so that** I do not lose RFQ setup work.

- Requirements: CP-S1-04
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. Given selected source requisition items, when the console refreshes or the modal is reopened, then the intended selection is still available.
2. RFQ generation uses the persisted selection rather than requiring reselection.
3. Canceling the flow clears stale selection state deliberately.

### US-VND-002-03: Finalize RFQ currency and exchange-rate controls

**As a** C&P officer, **I want** RFQ currency and readable exchange-rate handling to be explicit and reliable **so that** suppliers quote against the intended commercial basis.

- Requirements: CP-S1-06
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. RFQ currency must be explicitly selected before the RFQ can proceed.
2. Readable exchange-rate entry and stored ERPNext conversion values stay synchronized.
3. Supplier quotation drafts inherit the intended RFQ currency context consistently.

