# Bid System Specification (ERPNext)

## Project: Sealed Bid Workflow for Contracting & Procurement

---

# 1. Objective

Implement a governance-grade sealed bid process in ERPNext using **Supplier Quotation** as the bid submission record.

Suppliers submit **Technical** and **Commercial** bid documents via the Supplier Portal (with email as fallback). Once submitted:

- Submissions become **SEALED**
- No internal user can view or download any documents or pricing before bid opening
- Only the **Bid Opening Committee** can open bids
- Opening happens in two stages:
  1) Technical Opening
  2) Commercial Opening
- All actions must be auditable (who opened, when)

Additionally, the system must support **Vendor Settings** for bid submission notifications:

- Maintain a global **Technical Bid Email** and **Commercial Bid Email**
- On Supplier Quotation submit:
  - Email technical documents to Technical Bid Email (if set)
  - Email the quotation + attachments to Commercial Bid Email (if set)
  - If any email is not set, do not send that email

This is a **process + system control** solution, not a cryptographic bid vault.

---

# 2. Current State

- Supplier Portal upload is already implemented
- Uploaded documents appear in the backend in **Supplier Quotation**
- There is currently:
  - No sealing
  - No workflow control
  - No visibility restrictions
  - No vendor settings
  - No automated submission emails

---

# 3. Target Behaviour

## 3.1 Sealed Bid Behaviour

- Supplier submits quotation via portal
- System sets status = **Sealed**
- Record becomes read-only
- Nobody (C&P, Evaluators, Finance) can:
  - View attachments
  - Download attachments
  - See pricing
- On bid opening day:
  - Bid Opening Committee changes status:
    - Sealed → Technical Opened
    - Technical Opened → Commercial Opened
- System logs:
  - Who opened
  - When it was opened

## 3.2 Vendor Settings + Email Notifications

- System has a **Vendor Settings** configuration page
- Fields:
  - Technical Bid Email
  - Commercial Bid Email
- On Supplier Quotation submit:
  - If Technical Bid Email is set:
    - Send email with **technical attachments**
  - If Commercial Bid Email is set:
    - Send email with **quotation + attachments**
  - If any email is empty:
    - Skip that email
- Email failure must **not block submission**
- Failure must be logged

---

# 4. Data Model

## 4.1 Primary DocTypes

- Supplier Quotation (standard ERPNext)
- Vendor Settings (new, is_single)

## 4.2 Supplier Quotation Fields

- technical_attachments (multiple files)
- commercial_attachments (multiple files)
- items table (pricing)
- Optional:
  - submission_channel (Portal / Email / Both)

## 4.3 Vendor Settings DocType

- DocType Name: Vendor Settings
- is_single = true
- Fields:
  - technical_bid_email (Email)
  - commercial_bid_email (Email)
  - enabled (Check, default = 1, optional)
- Permissions:
  - Only System Manager / Admin can edit

---

# 5. Roles

- Supplier (portal user, can see only own submission)
- C&P Officer (cannot see sealed bids)
- Evaluator (cannot see sealed bids)
- Bid Opening Committee (only role that can open bids)
- System Manager / Administrator

---

# 6. Workflow (Supplier Quotation)

## 6.1 States

1. Draft
2. Submitted
3. Sealed
4. Technical Opened
5. Commercial Opened
6. Evaluated (optional)
7. Awarded / Rejected (optional)

## 6.2 Transitions

- Supplier: Draft → Submitted
- System: Submitted → Sealed
- Bid Opening Committee:
  - Sealed → Technical Opened
  - Technical Opened → Commercial Opened

## 6.3 Rules

- Once in Sealed:
  - Document becomes read-only
  - No edits allowed
- No backward transitions allowed
- Only Bid Opening Committee can perform opening transitions

---

# 7. Visibility Rules

| Status | Who | Can See |
|--------|------|----------|
| Sealed | Anyone | Nothing (no attachments, no pricing) |
| Technical Opened | Evaluators | Technical attachments only |
| Commercial Opened | Evaluators | All attachments + pricing |

Additional rules:

- While Sealed:
  - Hide technical attachments
  - Hide commercial attachments
  - Hide pricing table
- While Technical Opened:
  - Show technical attachments
  - Hide commercial attachments
  - Hide pricing table
- While Commercial Opened:
  - Show everything

---

# 8. Phased Delivery Plan

---

## Phase 1 — Vendor Settings (FOUNDATION)

Goal:
- Create Vendor Settings configuration page
- Allow Admin to configure:
  - Technical Bid Email
  - Commercial Bid Email
- No workflow, sealing, or submission logic yet

Deliverables:
- Vendor Settings DocType (is_single)
- Two email fields
- Permissions for admin only
- Basic validation

Acceptance Tests:
1. Admin can open Vendor Settings
2. Admin can save Technical Bid Email
3. Admin can save Commercial Bid Email
4. Non-admin cannot edit Vendor Settings
5. No change to Supplier Quotation behaviour

---

## Phase 2 — Workflow + Roles + Submit Emails

Goal:
- Implement sealing workflow
- Implement role permissions
- On submit:
  - Auto seal
  - Send emails using Vendor Settings

Behaviour:
- On Supplier Quotation submit:
  - Status becomes Sealed
  - If VendorSettings.technical_bid_email is set:
    - Send technical attachments
  - If VendorSettings.commercial_bid_email is set:
    - Send quotation + attachments
  - Email failure must not block submission

Deliverables:
- Workflow configuration
- Permission rules
- Submit hook / handler
- Email logic

Acceptance Tests:
1. Supplier submits → status becomes Sealed
2. Quotation becomes read-only
3. Committee can open; others cannot
4. Technical email sent only if configured
5. Commercial email sent only if configured
6. Missing emails are skipped
7. Email failure does not block submit

---

## Phase 3 — UI Hide/Show (Client Side)

Goal:
- Prevent users from seeing documents or pricing before opening

Tasks:
- Client scripts:
  - Hide everything when Sealed
  - Show only technical when Technical Opened
  - Show all when Commercial Opened
- Show banner: “SEALED — Awaiting Bid Opening”

Acceptance Tests:
1. Sealed: no attachments or pricing visible
2. Technical Opened: only technical visible
3. Commercial Opened: everything visible

---

## Phase 4 — Server-Side Enforcement (Security)

Goal:
- Block access even via direct URL or API

Tasks:
- Server-side checks in custom app:
  - Block attachment download when Sealed and not committee
  - Block pricing access when not Commercial Opened
  - Enforce read-only server-side

Acceptance Tests:
1. Direct URL download blocked for non-committee
2. API access blocked
3. Committee can access after opening

---

## Phase 5 — Email Redundancy (Mailbox Intake)

Goal:
- Allow email submissions to be attached to Supplier Quotation

Process:
- C&P uploads email docs
- Marks submission_channel = Email
- System still treats record as Sealed

Acceptance Tests:
- Portal and email behave identically once stored

---

## Phase 6 — Batch Opening (Optional)

Goal:
- Add button on RFQ: “Open All Technical Bids”

Behaviour:
- Changes status of all linked Supplier Quotations
- Logs who did it and when

---

# 9. Acceptance Test Summary

- Phase 1: Vendor settings exist and persist
- Phase 2: Auto sealing + emails work
- Phase 3: UI hides content
- Phase 4: Server blocks access
- Phase 5: Email intake works
- Phase 6: Batch open works

---

# 10. Technical Constraints

- Do NOT modify ERPNext core
- Use:
  - Custom App
  - Workflow
  - Client Scripts
  - Server-side hooks
  - Fixtures
- All changes must be upgrade-safe

---

# 11. Governance Statement

This system implements **governance-grade sealed bidding** using:

- Workflow control
- Role-based access
- UI restrictions
- Server-side enforcement
- Full audit trail

It does not implement cryptographic sealing and is not a substitute for a dedicated eTendering platform.

---

# 12. Implementation Order

1. Phase 1 — Vendor Settings
2. Phase 2 — Workflow + Roles + Submit Emails
3. Phase 3 — UI Hide/Show
4. Phase 4 — Server Enforcement
5. Phase 5 — Email Redundancy
6. Phase 6 — Batch Opening (Optional)

---

END OF SPEC


Prompts

“Read bid-system-spec.md. Implement Phase A only. Do not touch ERPNext core. Use custom app / workflow / permissions.”

