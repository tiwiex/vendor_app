# Ingentia C&P Implementation Plan

![GCET](assets/gcet_logo.jpeg)

![Ingentia Energies](assets/ingentia-logo.png)

**Contracting & Procurement · Draft for stakeholder review · 17 November 2026 · Version 1.0**

**Sent by GCET**

## 1. Executive summary

Complete, validate, and roll out the existing Vendor App as Ingentia's controlled procurement workflow, from approved requisition through supplier participation, bid opening, evaluation, award, and receipt. The proposed delivery horizon is **12 weeks from an agreed kickoff**, including a controlled pilot in Week 11 and stabilization and handover in Week 12.

The plan covers engagement workstreams, requirements workshops, overlapping delivery activities, a weekly Gantt, milestone acceptance, and operational handover. Its duration is tailored to the existing C&P module. This is an indicative delivery baseline, subject to Week 1 validation of remaining effort, staffing, policy decisions, and the live requirement register. Calendar dates and commercial fees are not yet agreed.

## 2. Starting position and delivery boundary

Repository inspection shows an existing C&P console, requisition/RFQ handling, supplier portal, committee opening controls, technical evaluation, notifications, and requirement tracking. The PRD and stories record additional hardening and proposed work, especially commercial evaluation, Tender Board submission, award evidence, and receipt continuity. Source presence and historical status labels do not establish production readiness; validate them against the current environment in Week 1.

| Area | Planning treatment | Expected rollout outcome |
|---|---|---|
| Console, requisitions and RFQs | Validate and close documented gaps | Approved, budget-supported requisitions become traceable RFQs |
| Supplier onboarding and portal | Validate access, drafts, deadlines and delivery | Invited suppliers reliably receive, save and submit bids |
| Committee opening | Verify and harden stage and access controls | Technical and commercial opening follow assigned committee actions |
| Technical evaluation | Complete scoring and approval gates | Approved technical outcomes control commercial eligibility |
| Commercial, award and receipt | Refine and implement remaining backlog | Recommendation, authorization, award and receipt retain source links |
| Training and operations | Prepare and demonstrate readiness | Users execute their roles and support owns the service |

Included: agreed C&P workflow, role configuration, supplier master cleanup, scoped migration, notifications, reporting needed for operational acceptance, UAT, training, pilot, and handover. Use ERPNext purchasing and receipt records where suitable and keep extensions in the custom app.

Excluded unless separately approved: a standalone tendering platform, cryptographic bid sealing, full contract lifecycle management, electronic signature integrations, payment/accounting redesign, complete historical transaction migration, and unrelated ERP modules. Legal review, concurrence, signature and distribution steps in the original process must be resolved in discovery: capture required documents and milestones in the agreed award flow, or explicitly defer them with business sign-off.

## 3. Engagement workstreams and deliverables

| ID / timing | Workstream and activities | Deliverables | Accountable business owner / delivery lead |
|---|---|---|---|
| A · W1–2 | Discovery, scope and governance: review live requirements, demonstrate current workflows, agree authority matrix, exceptions and pilot boundary | Signed scope, gap register, process map, decision log, accepted backlog and release criteria | C&P process owner / Project manager and business analyst |
| B · W2–4 | Requisition and RFQ: budget evidence, approval routing, attachment carryover, source consolidation, currency, request modes, deadlines and reopening | Validated requisition-to-RFQ workflow and traceability evidence | C&P lead and budget approvers / Functional consultant and developer |
| C · W2–5 | Suppliers and communications: clean contacts, verify portal links, invitations, templates, draft/submit behavior, expiry and reminders | Reconciled supplier pilot list, portal onboarding pack, tested notifications and email failure log | Supplier onboarding lead / Functional consultant and developer |
| D · W3–6 | Committee controls: assignment, technical/commercial sequence, opening times, audit events, attachment and pricing restrictions | Approved role matrix, negative access checks, committee workflow and opening audit evidence | Committee chair / Technical lead and QA |
| E · W4–7 | Technical evaluation: evaluator workspace, criteria, score averaging, threshold changes and sequential final approvals | Evaluator workflow, approval history, enforced commercial eligibility and regression evidence | Head of Technical and MD / Functional consultant, developer and QA |
| F · W6–8 | Commercial evaluation and Tender Board: comparison, normalization rules, negotiation evidence, recommendation and board decision | Commercial recommendation pack and traceable Tender Board decision workflow | C&P lead and Tender Board / Business analyst and developer |
| G · W7–9 | Award and receipt: award documents, PO-versus-contract rules, required legal milestones, contract holder and warehouse receipt | Award checklist, linked PO/contract evidence and demonstrated Purchase Receipt/GRM continuity | C&P lead, Legal and warehouse lead / Functional consultant and developer |
| H · W8–10 | Integrated testing, data rehearsal and UAT: representative procurements, exception cases, permission checks, defect closure and migration reconciliation | Signed UAT evidence, reconciled data load, cutover rehearsal and readiness report | C&P process owner / QA and data lead |
| I · W9–10 | Training and change readiness: role-based practice for suppliers, C&P, committees, evaluators, approvers and receivers | Quick guides, attendance, practical assessments, support and escalation instructions | Business change lead / Trainer and functional consultant |
| J · W11–12 | Controlled pilot, stabilization and handover: limited production cohort, daily triage, evidence review and support transition | Pilot acceptance, resolved critical defects, operations runbook and handover sign-off | Executive sponsor and C&P owner / Project manager and support lead |

## 4. Implementation Gantt

**Legend:** ■ = planned activity; · = no scheduled activity. Week numbers are relative to kickoff. Bars show elapsed windows, not person-weeks or completion percentages.

| Workstream | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A · Discovery and governance | ■ | ■ | · | · | · | · | · | · | · | · | · | · |
| B · Requisition and RFQ | · | ■ | ■ | ■ | · | · | · | · | · | · | · | · |
| C · Suppliers and notifications | · | ■ | ■ | ■ | ■ | · | · | · | · | · | · | · |
| D · Committee and bid controls | · | · | ■ | ■ | ■ | ■ | · | · | · | · | · | · |
| E · Evaluation and approvals | · | · | · | ■ | ■ | ■ | ■ | · | · | · | · | · |
| F · Commercial and Tender Board | · | · | · | · | · | ■ | ■ | ■ | · | · | · | · |
| G · Award and receipt | · | · | · | · | · | · | ■ | ■ | ■ | · | · | · |
| H · Integrated testing and UAT | · | · | · | · | · | · | · | ■ | ■ | ■ | · | · |
| I · Training and readiness | · | · | · | · | · | · | · | · | ■ | ■ | · | · |
| J · Pilot and stabilization | · | · | · | · | · | · | · | · | · | · | ■ | ■ |

Weekly governance, demonstrations, requirements traceability and defect review continue throughout W1–12. Each build workstream includes its own focused testing; H is the integrated business acceptance window.

## 5. Dependencies and sequencing

The controlling sequence is scope and authority decisions → requisition/RFQ readiness → committee and technical approval controls → commercial eligibility → Tender Board and award → integrated acceptance → pilot → handover. Workstreams overlap for design, implementation and testing, with staged inputs rather than waiting for every preceding activity to finish.

- B and C start in W2 only after their relevant requirements and sample data have been agreed; complete the overall scope sign-off by the end of W2.
- D consumes a stable RFQ and supplier scenario from B/C. E requires agreed evaluation criteria and stage-access rules.
- F design may start in W6, but commercial progression must remain blocked until E's technical and final approval gates pass in W7.
- G design starts in W7; award execution requires F's recorded Tender Board authorization. Unresolved legal or contract rules block award acceptance.
- H starts in W8 with the completed upstream scenarios; include award and receipt cases after G completes in W9. UAT closes in W10 only after all mandatory scenarios pass.
- J starts only after W10 readiness sign-off. Missed gates move dependent activities and the pilot date; escalate the revised forecast through weekly governance.

## 6. Delivery milestones and acceptance gates

| Gate / target | Acceptance evidence | Sign-off |
|---|---|---|
| M1 · End W2 · Scope baseline | Current-state demonstration completed; requirements reconciled; authority, committee, data and pilot decisions recorded; mandatory scope and owners agreed | C&P owner and executive sponsor |
| M2 · End W5 · Sourcing and supplier readiness | Approved request produces a traceable RFQ; budget evidence carries forward; invited suppliers receive, save and submit; deadline and currency controls pass | C&P lead and supplier onboarding lead |
| M3 · End W7 · Controlled bid progression | Assigned committee opens technical bids; assigned evaluators submit scores; averaging and thresholds pass; Head of Technical then MD approval enforced; premature commercial access denied | Committee chair, Head of Technical and MD |
| M4 · End W9 · End-to-end workflow complete | Eligible commercial comparison, Tender Board authorization, award evidence, PO/contract choice and receipt demonstrated with source links; required legal steps evidenced | C&P owner, Tender Board, Legal and warehouse lead |
| M5 · End W10 · Production readiness | All mandatory UAT scenarios accepted; no open critical/high defects affecting access, approvals, data integrity or mandatory workflows; data reconciliation, restore rehearsal, training and cutover checklist signed | C&P owner and IT lead |
| M6 · W11 · Pilot acceptance | Approved pilot cohort completes applicable workflow steps in production; access and notification checks pass; exceptions reviewed daily; expansion explicitly authorized | C&P owner and executive sponsor |
| M7 · End W12 · Handover | Critical/high release defects closed; remaining low-risk items have owners and dates; support accepts runbook, monitoring, access and escalation responsibilities | C&P owner and support lead |

Long-running procurement cycles may exceed the pilot window. UAT must demonstrate every mandatory stage using representative test scenarios; pilot acceptance must state which stages were actually observed in production and assign follow-up monitoring for the rest.

## 7. Business engagement and responsibility

| Participant | Required contribution |
|---|---|
| Executive sponsor | Resolve escalations, secure resources, approve scope changes and pilot expansion |
| C&P process owner | Own scope, procurement rules, UAT acceptance and operational adoption |
| Head of Technical, COO and MD | Confirm requisition authority rules; Head of Technical and MD validate the proposed sequential technical approval path |
| Committee chair and evaluators | Confirm assignment/quorum rules, opening times, scoring, threshold changes, rejection and rework behavior |
| Tender Board, Legal and warehouse | Approve recommendation/award controls, legal evidence and receipt responsibilities |
| IT and data owners | Provide environments, user access, SMTP/scheduler configuration, migration approval, backups and recovery evidence |
| Delivery project manager | Maintain schedule, decisions, risks, weekly demos and acceptance records |
| Functional, engineering and QA team | Configure and complete agreed gaps, prepare evidence, support UAT and hand over the release |

Hold two discovery workshops per week during W1–2, weekly demonstrations and decision reviews during W3–9, scheduled UAT and role-based training in W9–10, and daily pilot triage in W11–12. Business owners should resolve routine decisions within two working days or accept the resulting schedule impact.

## 8. Data, testing and cutover approach

**Data:** agree the supplier, contact, portal-user, item, UOM, currency, committee and user-role scope in W1–2. Clean and deduplicate before loading, reconcile counts and business samples, and obtain data-owner sign-off. Inventory open requisitions, RFQs and quotations individually; agree whether to complete them in the current process or transition them with preserved identifiers, attachments and audit history. Retain historical access; avoid bulk historical migration without an approved mapping and reconciliation plan.

**UAT:** execute at least one representative goods procurement and one service/contract case, plus rejection/rework, non-passing technical scores, unauthorized opening, direct file/API access, deadline expiry/reopening, notification failure, duplicate source selection, and partial receipt where applicable. Record scenario, role, expected result, actual result, evidence, defect and business acceptance. Verify supplier isolation and commercial pricing protection through server/file/report paths as well as the console. Confirm notifications do not disclose sealed documents or pricing to unauthorized recipients; reconcile the older submit-email specification with the approved access policy.

**Cutover:** approve the release and pilot population, freeze scoped configuration/data changes, take a verified backup, rehearse restore, deploy the reviewed app changes and migrations, reconcile the load, verify scheduler/email, and run role-based smoke checks. IT owns recovery; C&P owns procurement continuity and supplier communications. Agree rollback triggers and the decision window before deployment. If new production transactions exist, reconcile and preserve them before any restore; do not assume restoring the pre-cutover backup is safe. Use a controlled manual procurement log if service is interrupted and reconcile it before resuming.

**Handover:** provide configuration and role matrices, approved workflows, training guides, migration reconciliation, test evidence, release notes, backup/recovery instructions, scheduler/email checks, known issues, monitoring ownership and support contacts. Scope and response targets for support after W12 require agreement.

## 9. Resourcing, assumptions and risks

Planning capacity: one project manager/business analyst at approximately 0.5 FTE, one functional consultant at 1 FTE, one primary developer at 1 FTE, a second developer at approximately 0.5 FTE during W3–9, QA at approximately 0.5 FTE during W3–7 and 1 FTE during W8–10, and shared IT/data/training support. These are capacity assumptions, not an approved staffing commitment or fee estimate. The second developer supports the overlapping technical, commercial and award work; if unavailable, resequence and re-estimate at M1.

Assume a usable staging environment in W1, representative source data and process-owner availability, existing ERPNext purchasing/stock foundations, and prompt policy decisions. Week numbers do not account for public holidays or year-end availability; set actual dates and working calendars at kickoff.

| Risk or decision | Required response / owner |
|---|---|
| Repository labels differ from deployed or live requirement status | Demonstrate and reconcile in W1 before confirming remaining effort / C&P owner and technical lead |
| Approval authority, quorum or contract route remains unclear | Decide by M1; unresolved rules block affected acceptance / Sponsor and process owners |
| Sealed files, reports or emails expose bid content early | Treat as release-blocking; verify server enforcement and distribution policy / Technical lead and QA |
| Poor supplier contacts or unreliable email/scheduler | Clean and test using pilot users by M2 / Data owner and IT |
| Commercial and legal work is larger than the backlog suggests | Refine in discovery; approve additional time or explicit scope deferral / C&P, Legal and project manager |
| Stakeholders or engineering capacity unavailable | Confirm bookings at kickoff and revise forecast at M1 / Sponsor and project manager |
| UAT defects consume planned pilot time | Reserve W10 for closure and move pilot if M5 fails / QA and C&P owner |

## 10. Requirement and backlog traceability

The live Vendor Requirement register remains the status authority. The mappings below reference existing stories; they allocate planned work without changing their status or declaring completion.

| Workstream | Existing story references | Requirement / scope reference |
|---|---|---|
| A | US-VND-001-01, US-VND-001-02 | PRD delivery governance and traceability |
| B | US-VND-002-01 through US-VND-002-06 | CP-S1-01 through CP-S1-06; CP-S2-01 through CP-S2-04; validate detailed allocation at M1 |
| C | US-VND-003-01 through US-VND-003-03 | CP-X01, CP-X04, CP-S1-07, CP-S1-08, CP-S1-16 |
| D | US-VND-004-01, US-VND-004-02 | CP-X05, CP-X08 and original bid-opening requirements |
| E | US-VND-005-01 through US-VND-005-05 | CP-S1-09, CP-S1-10, CP-S1-11, CP-S2-05 |
| F | US-VND-006-01 | CP-S1-12; original commercial/negotiation steps |
| G | US-VND-006-02, US-VND-006-03 | CP-S1-13 through CP-S1-15; original contracting/post-award steps |
| H / I / J | Cross-workstream acceptance; US-VND-001-03 for training | CP-S2-06 and release evidence for mandatory requirements |

Track requirement → story → implementation change → verification evidence → acceptance. Use existing story branches for implementation and dated build logs for delivery evidence. If discovery identifies uncovered scope, refine the backlog through the established process before starting that work.

## 11. Basis and next planning action

Basis: [Vendor App PRD](../PRD.md), [existing epic/story backlog](../backlog/README.md), [development process](../DEVELOPMENT_PROCESS.md), the C&P workbook and requirement source, and source inspection of the console and custom DocTypes. The older bid-system specification is historical input and must be reconciled with the current controls. Live records, deployed behavior and production readiness were not verified during preparation of this plan.

Next planning action: review the 12-week baseline with the C&P owner, confirm the named team and kickoff date, and use the Week 1 assessment to finalize remaining effort and the scope baseline. No implementation pricing or contractual commitment is implied by this plan.
