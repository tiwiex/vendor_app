# Build Log: Supplier portal and onboarding reconstruction

| Field | Value |
|---|---|
| Date | 2026-08-05 |
| Author | Codex |
| Story | `N/A` |
| Epic | `EPIC-VND-003` |
| Requirements | `CP-X01`, `CP-X04` |
| Branch | `N/A` |
| Pull request | `Not opened` |
| Status | Reconstructed |

## Intended outcome

Capture the phase where supplier-facing workflows became a real product capability rather than a thin add-on.

## Starting context

The relevant commit cluster is:

- `2ec71c8` Add C&P console and supplier portal controls
- `c70dd2b` Tighten RFQ vendor portal workflows
- `6e23b01` Polish vendor RFQ portal experience
- `bd68370` Add vendor registration approval portal
- `1cb75f7` Add vendor registration review to C&P console

## Plan

1. Improve supplier-facing RFQ interaction.
2. Add onboarding and registration review controls.
3. Connect supplier-facing flows back to internal procurement users.

## Work performed

This phase introduced and refined supplier-facing RFQ workflows, then expanded into vendor registration and approval handling. The product moved beyond simple internal procurement support and began acting as a two-sided workflow surface: internal users in the console and suppliers through the portal.

The onboarding flow also fed back into the console, where internal users could review registration state and requirements. Current code in [vendor_app/doctype/vendor_registration](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/doctype/vendor_registration) and the console module reflects that relationship.

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Build a distinct supplier-facing portal flow | Reuse raw backend forms for external users | External supplier usability and permission safety required a dedicated surface |
| Bring vendor registration review into the console | Keep approvals as isolated backend workflow steps | Procurement users needed visibility into onboarding state without context switching |

## Problems, failed approaches, and recovery

Commit wording suggests the portal required multiple rounds of tightening and polish, which is common when permission, UX, and submission-state behavior meet in the same flow. The current codebase later confirms that draft handling and email delivery still needed subsequent hardening.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| `CP-X01` supplier-facing portal exists | Current portal pages, supplier quotation flows, and RFQ routes | Pass |
| `CP-X04` onboarding and portal-user linkage became first-class concerns | Registration portal and review commits, plus supplier portal-user utilities in current repo | Pass |

## Material changes

- [utils/supplier_portal.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/utils/supplier_portal.py): supplier-facing workflow helpers and validation
- [vendor_app/doctype/vendor_registration](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/doctype/vendor_registration): registration model and workflow
- [vendor_app/page/cp_console/cp_console.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/page/cp_console/cp_console.js): registration review and internal actions

## Deviations and remaining risks

This milestone predates the formal notification-template strategy and the later RFQ invitation fallback work. Supplier communications remained an area of continued iteration after this phase.

## Lessons learned

Supplier workflows expose design and validation problems much faster than internal workflows because the user has less context and less tolerance for ambiguity. That makes portal work a strong candidate for story-sized delivery with explicit manual test notes.

## Next action

Carry supplier portal work forward through explicit stories for draft reliability, invitation delivery, and configurable notification templates.

## Correction history

- 2026-08-05: Entry created retrospectively from repository history.

