# Vendor App Product Requirements Document

| Field | Value |
|---|---|
| Product | Vendor App |
| Document status | Draft for working use |
| Version | 0.1 |
| Date | 2026-08-05 |
| Product type | ERPNext procurement workflow extension |
| Primary interface | ERPNext desk, C&P console, supplier portal, workflow notifications |

## 1. Executive summary

Vendor App extends ERPNext to support a structured procurement workflow for Ingentia's C&P process. It covers requisition review, RFQ creation, supplier participation, bid opening, technical evaluation, approval gates, and downstream procurement operations.

The product already contains meaningful working functionality, but delivery discipline has lagged behind implementation. Requirements exist in the `Vendor Requirement` register, yet there is no stable product narrative, no epic structure, and no user-story backlog to support branch-based delivery and CI review. This documentation set closes that gap without discarding the work already done.

## 2. Problem statement

The current procurement workflow spans multiple actors, hidden approval rules, and several business-specific controls that standard ERPNext does not fully model. Teams need:

- a usable procurement console for C&P staff;
- a supplier-facing portal with reliable RFQ and quotation handling;
- controlled technical and commercial bid sequencing;
- approval and traceability controls suitable for audit-sensitive procurement; and
- a disciplined delivery structure so the implementation can evolve safely.

Without structure, the product risks drifting into inconsistent workflow behavior, duplicated logic, undocumented decisions, and hard-to-review changes.

## 3. Product vision

Provide a practical, auditable procurement operating layer on top of ERPNext that feels coherent to C&P users, understandable to suppliers, and maintainable for the delivery team.

## 4. Product goals

1. Support the end-to-end C&P process from requisition through post-award operations.
2. Make RFQ and supplier interactions reliable, clear, and traceable.
3. Enforce the technical-to-commercial bid progression rules required by the business.
4. Expose operational workflows through a role-aware C&P console instead of fragmented backend navigation.
5. Keep product requirements, implementation, branches, and verification traceable.
6. Reduce hidden manual work by capturing approvals, notifications, and supporting documents in-system.

## 5. Users and personas

### 5.1 C&P Officer

Creates RFQs, manages suppliers, coordinates evaluations, tracks committee actions, and maintains procurement records.

### 5.2 Requisition Approver

Reviews internal requests and ensures sourcing only begins after the correct authority approves.

### 5.3 Bid Opening Committee Member

Participates in technical and commercial opening actions with visibility limited by stage and committee assignment.

### 5.4 Technical Evaluator

Scores supplier technical bids against RFQ requirements and thresholds.

### 5.5 Final Technical Approver

Approves or rejects technical evaluation outcomes before commercial bids can proceed.

### 5.6 Supplier

Receives RFQs, saves drafts, submits quotations, and interacts with procurement through a portal rather than internal ERPNext views.

### 5.7 System Administrator / Delivery Team

Maintains permissions, workflow structure, reference data, templates, and release discipline.

## 6. Product principles

- **Workflow before workaround:** if the business relies on a repeated control, it should become explicit in the product.
- **Traceability matters:** requirements, RFQs, quotations, approvals, and documents should be linked rather than implied.
- **Stage visibility is deliberate:** users should see only the bid data appropriate to the current process stage.
- **Console first for operations:** the C&P console should be the preferred working surface for procurement users.
- **Supplier-facing clarity:** portal actions and notifications should be explicit, readable, and reliable.
- **ERPNext-compatible evolution:** extend ERPNext conservatively rather than fighting its core model without reason.
- **Delivery structure is part of the product:** branches, stories, and evidence are not separate from quality; they are part of it.

## 7. Scope

### 7.1 Current solution scope

The current product area includes:

- requisition approval support and related console workflows;
- RFQ creation, consolidation, currency handling, and source traceability;
- supplier portal access and quotation draft/submit workflows;
- two-stage technical and commercial bid opening controls;
- technical evaluator selection, per-evaluator scoring, and average score summaries;
- final technical approval gating before commercial progression;
- committee management and opening task handling;
- supplier-facing and evaluator-facing email notifications; and
- requirement tracking through the `Vendor Requirement` register.

### 7.2 Active expansion scope

The next working scope should include:

- final approval UX hardening so commercial opening never appears prematurely;
- configurable email templates with code fallback;
- budget-approval prerequisite enforcement and attachment carryover;
- commercial evaluation and tender-board workflow support;
- award-document handling;
- stronger delivery artifacts: PRD, epics, story backlog, build logs, and branch conventions.

### 7.3 Out of scope for this planning set

- generalized contract lifecycle management beyond the identified procurement use cases;
- a complete standalone sourcing platform outside ERPNext;
- multi-tenant vendor onboarding for unrelated businesses;
- replacing ERPNext purchasing and stock modules wholesale.

## 8. Key workflows

### 8.1 Requisition to RFQ

1. A department raises a requisition.
2. The correct approver reviews it.
3. Budget evidence is available before sourcing starts.
4. C&P selects source items and creates an RFQ.
5. Related source lines remain traceable after consolidation.

### 8.2 RFQ to supplier quotation

1. C&P defines RFQ title, currency, closing date/time, and invited suppliers.
2. Suppliers receive portal notifications and open the RFQ.
3. Suppliers save drafts or submit quotations before expiry.
4. Draft and expired states behave predictably and visibly.

### 8.3 Technical bid opening and evaluation

1. Technical bids are opened by the required committee members.
2. C&P sends the RFQ for evaluation to selected evaluators.
3. Each evaluator works on an assigned evaluation document.
4. Scores are summarized and averaged against the RFQ threshold.
5. Final approvers review the evaluations before any commercial opening.

### 8.4 Commercial progression and award

1. Only technically approved suppliers move to the commercial stage.
2. C&P compares commercial outcomes and prepares recommendation outputs.
3. Tender Board and award documentation workflows capture the business decision.
4. The result flows into Purchase Order or Contract decisions as appropriate.

### 8.5 Post-award receipt

1. Contract holder or warehouse receives goods.
2. Receipt is recorded in ERPNext as Purchase Receipt / GRM.
3. Procurement traceability continues into fulfillment and receipt.

## 9. Requirements themes

The existing requirement register groups naturally into these delivery themes:

- Foundation and governance
- RFQ and supplier portal
- Bid opening and committee controls
- Technical evaluation and approval
- Commercial evaluation and award
- Post-award operations
- Notifications and templates

The backlog epics in this folder are derived from those themes.

## 10. Success measures

Initial working success measures for the next delivery cycle:

| Measure | Target |
|---|---|
| Requirement traceability | Every active implementation branch references a story and requirement IDs |
| RFQ notification reliability | No submitted RFQ silently skips supplier invitation because of missing template configuration |
| Bid-stage enforcement | Commercial opening is unavailable until final technical approval is complete |
| Supplier draft reliability | Saving draft works consistently before expiry and clearly blocks after expiry |
| Console usability | Core C&P RFQ, supplier, committee, and evaluation actions are reachable without backend navigation |
| Documentation structure | PRD, epics, and story template exist and are usable for branch planning |

## 11. Delivery recommendations

The current codebase is past the point where "just keep shipping" is safe without structure. The immediate recommendation is:

1. Treat the requirement register as the business source.
2. Treat this PRD as the product source.
3. Deliver new work through story branches tied to epic and requirement IDs.
4. Add build-log notes for meaningful implementation slices, especially workflow and data-shape changes.
5. Add ADRs once decisions become durable enough that future contributors would otherwise guess.

## 12. Traceability approach

Use this chain:

```text
Vendor Requirement -> PRD theme -> Epic -> User story -> Story branch -> Pull request -> Checks/tests -> Build log -> Merge
```

Stable identifiers should appear wherever practical:

- Epic: `EPIC-VND-001`
- Story: `US-VND-001-01`
- Branch: `story/us-vnd-001-01-short-description`
- Build log: `YYYY-MM-DD-us-vnd-001-01-short-description.md`

