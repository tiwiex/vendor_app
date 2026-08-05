# Build Log: C&P console and requisition workflow reconstruction

| Field | Value |
|---|---|
| Date | 2026-08-05 |
| Author | Codex |
| Story | `N/A` |
| Epic | `EPIC-VND-002`, `EPIC-VND-004` |
| Requirements | `CP-X02`, `CP-X03`, `CP-S1-01`, `CP-S1-04`, `CP-S1-05` |
| Branch | `N/A` |
| Pull request | `Not opened` |
| Status | Reconstructed |

## Intended outcome

Backfill a coherent record for the phase where the product shifted from isolated vendor customizations into an operational C&P console with requisition sourcing workflows.

## Starting context

Repository history shows the early product moving through these commits:

- `2ec71c8` Add C&P console and supplier portal controls
- `e675e5b` Add C&P console requirements and requisition approval flow
- `eec2b5e` Add purchase orders to C&P console
- `f9f613b` Prevent duplicate RFQ sourcing from requisitions
- `bd7d7f0` Add requisition items quick view
- `02cd326` Generate RFQs from requisition balances
- `12ed02d` Fix requisition quick view actions
- `6d924dc` Enhance C&P console sourcing workflow
- `74611ba` Refine C&P requisition sourcing workflow

Before this phase, the product had vendor-specific UI work but no structured procurement operating surface.

## Plan

1. Introduce a role-aware C&P console.
2. Add requisition, sourcing, and RFQ-generation support.
3. Improve usability and reduce duplicate sourcing behavior.

## Story context

- Story title: `N/A`
- Acceptance criteria: reconstructed from commit intent and current repo behavior
- Definition of Done checks: not formally defined at the time

## Work performed

This phase introduced the C&P console as the main operational surface for internal procurement users. The console began aggregating RFQs, requisitions, purchase orders, suppliers, requirements, committees, and related actions into one desk experience rather than relying on scattered backend forms.

The requisition flow was then extended so users could inspect requisition items, derive RFQs from available balances, and avoid duplicate sourcing from the same requisition items. The later refinement commits indicate the team was already iterating on sourcing friction and quick-view ergonomics, which is consistent with the current codebase shape in [api/console.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/console.py) and [vendor_app/page/cp_console/cp_console.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/page/cp_console/cp_console.js).

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Build an operational console instead of relying only on ERPNext standard lists | Pure ERPNext navigation; custom reports only | Procurement users needed one working surface for repeated operational actions |
| Add sourcing controls directly to the console flow | Leave sourcing entirely in backend DocType forms | Reduced user friction and made implementation requirements more visible |
| Patch duplicate sourcing behavior as the flow matured | Accept duplicate sourcing and rely on manual discipline | Duplicate RFQ sourcing creates real procurement traceability errors |

## Problems, failed approaches, and recovery

Early commit sequencing suggests the initial sourcing workflow exposed gaps around duplicate RFQ generation and weak item visibility. Those gaps were addressed incrementally through quick-view and sourcing refinement commits rather than a single rewrite.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| `CP-X02` operational console exists | Current console code and commit sequence centered on C&P console introduction | Pass |
| `CP-X03` requirements are manageable from the console | Requirements-related console API and UI in current repo | Pass |
| Requisition sourcing matured beyond one-off generation | Multiple commits dedicated to requisition quick view, balances, and duplicate prevention | Pass |

## Material changes

- [api/console.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/console.py): console aggregation APIs and requisition/RFQ support
- [vendor_app/page/cp_console/cp_console.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/page/cp_console/cp_console.js): console UI, routing, and action surfaces

## Deviations and remaining risks

This entry is retrospective and does not reconstruct exact test evidence from the original implementation window. It documents the most defensible milestone narrative from commits and current code.

## Lessons learned

The console became the real product surface for procurement operators. That should have triggered formal epic and story structure earlier, because once operational workflows centralize in one custom UI, the blast radius of untracked changes becomes much larger.

## Next action

Refine console-related work going forward under explicit stories, especially around action menus, approval visibility, and sealed/commercial state handling.

## Correction history

- 2026-08-05: Entry created retrospectively from repository history.

