# EPIC-VND-004: Bid opening and committee controls

## Outcome

Technical and commercial bid opening follow the intended committee-driven workflow, with the right visibility and task sequencing for C&P and committee members.

## Scope and success

This epic covers bid-opening mechanics and stage visibility. It succeeds when quotations stay sealed until the correct stage, committee actions are explicit, and commercial exposure cannot happen prematurely.

## Stories

### US-VND-004-01: Harden two-stage committee opening controls

**As a** bid opening committee member, **I want** technical and commercial opening actions to respect required sequencing **so that** bid confidentiality is preserved.

- Requirements: CP-X05
- Priority: Must
- Dependencies: None

Acceptance criteria:

1. Technical bids can be opened only through the intended committee stage.
2. Commercial bids remain unavailable until the product confirms they are allowed.
3. Opening tasks and RFQ status labels reflect real stage progress.

### US-VND-004-02: Improve committee management and action UX in the console

**As a** C&P officer, **I want** committee setup and RFQ action surfaces to be manageable from the console **so that** operational users are not forced into backend navigation for routine workflow actions.

- Requirements: CP-X02, CP-X08
- Priority: Should
- Dependencies: None

Acceptance criteria:

1. The console exposes committee configuration and committee-related RFQ actions clearly.
2. Opening and evaluation actions are visible only to the right roles and users.
3. Committee progress is understandable from RFQ summaries and task lists.

