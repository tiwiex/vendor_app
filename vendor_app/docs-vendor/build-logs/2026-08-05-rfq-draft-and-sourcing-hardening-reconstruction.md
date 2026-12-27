# Build Log: RFQ draft, expiry, and sourcing hardening reconstruction

| Field | Value |
|---|---|
| Date | 2026-08-05 |
| Author | Codex |
| Story | `N/A` |
| Epic | `EPIC-VND-002`, `EPIC-VND-003` |
| Requirements | `CP-S1-03`, `CP-S1-04`, `CP-S1-05`, `CP-S1-06`, `CP-S1-07`, `CP-S1-08` |
| Branch | `N/A` |
| Pull request | `Not opened` |
| Status | Reconstructed |

## Intended outcome

Document the work that hardened RFQ sourcing, supplier drafts, expiry behavior, and quotation title/currency handling after real workflow testing.

## Starting context

This phase is visible in the commit stream:

- `0187b41` Capture C&P session findings in requirements
- `90cbd20` Harden RFQ draft save validation
- `651ea27` Fix RFQ draft page render error
- `f4953c8` Improve RFQ draft reload and requirements list
- `0c6a42c` Consolidate RFQ source items and show drafts
- `6cf57f6` Block expired RFQ draft submission
- `44f8081` Close expired RFQ draft pages
- `311351a` Show expired RFQs as closed before drafts

## Plan

1. Fix draft-save failures and render errors.
2. Make expiry behavior safe and understandable.
3. Improve RFQ sourcing and supplier-facing data clarity.

## Work performed

The team captured live session findings into the requirement register and then iterated quickly on RFQ and supplier-draft issues. The likely trigger was production-like testing, where draft save, reload behavior, expired submission paths, and sourcing/item display all showed weak points.

This phase consolidated source items into supplier-visible totals, improved draft-state visibility, and prevented misleading submission paths for expired drafts. It also dealt with RFQ render and reload failures, which indicates the portal was under active real-user exercise rather than only static implementation.

The current behavior is reflected across [api/quotation.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/quotation.py), [utils/supplier_portal.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/utils/supplier_portal.py), and [public/js/request_for_quotation.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/public/js/request_for_quotation.js).

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Consolidate compatible RFQ source items | Preserve every source line as a separate supplier-facing line | Suppliers price repeated items more reliably against one total requirement |
| Show expired state instead of preserving a misleading draft path | Allow draft pages to linger until submit attempt | The business wanted expired drafts to be treated as closed, not semi-open |
| Carry title and readable currency context deeper into RFQ and quotation flows | Leave ERPNext defaults and generated names untouched | Supplier-facing clarity mattered more than strict default behavior |

## Problems, failed approaches, and recovery

The phase contains multiple tightly sequenced fixes, which suggests issues were discovered in use rather than upfront. Draft save, render error, reload behavior, and expired-state handling were addressed iteratively rather than in one pass.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| `CP-S1-05` consolidated source items | Commit history and current RFQ sourcing behavior | Pass |
| `CP-S1-07` draft behavior hardened | Multiple draft and expiry commits plus current guard logic | Pass |
| `CP-S1-08` supplier quotation title carryover | Requirement captured and current implementation present | Pass |

## Material changes

- [api/quotation.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/quotation.py): quotation-context and RFQ-related logic
- [utils/supplier_portal.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/utils/supplier_portal.py): draft validation and portal workflow handling
- [public/js/request_for_quotation.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/public/js/request_for_quotation.js): RFQ client behavior
- [requirements_source.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/requirements_source.py): session-findings alignment

## Deviations and remaining risks

This reconstruction does not preserve the exact failing payloads or stack traces from the original investigation window. It records the implementation themes and resulting behavior, not every debugging step.

## Lessons learned

Once supplier-draft behavior exists, expiry semantics are no longer a minor UX detail; they become workflow controls with business meaning. Those controls deserve explicit requirements and explicit tests.

## Next action

Move remaining RFQ currency, notification-template, and draft-visibility work into dedicated story files under the new backlog structure.

## Correction history

- 2026-08-05: Entry created retrospectively from repository history.

