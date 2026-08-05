from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

APP_ROOT = Path(__file__).resolve().parent
WORKBOOK_CANDIDATES = (
    APP_ROOT / "Ingentia Questions for C&P.xlsx",
    APP_ROOT / "vendor_app" / "Ingentia Questions for C&P.xlsx",
)

NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL_NS = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

PHASE_BY_STEP = [
    (1, 3, "Foundation"),
    (4, 8, "RFQ & Supplier Portal"),
    (9, 15, "Bid Opening"),
    (16, 19, "Evaluation"),
    (20, 20, "Approval"),
    (21, 25, "Contracting"),
    (26, 26, "Post-Award"),
]

MODULE_BY_STEP = {
    1: "Material Request",
    2: "Workflow",
    3: "C&P Review",
    4: "Request for Quotation",
    5: "Bid Opening",
    6: "Evaluation Templates",
    7: "Supplier Portal",
    8: "Supplier Portal",
    9: "Bid Opening Committee",
    10: "Evaluation Access",
    11: "Technical Evaluation",
    12: "Technical Evaluation",
    13: "Workflow",
    14: "Bid Opening",
    15: "Bid Opening Committee",
    16: "Supplier Quotation Comparison",
    17: "Approval Workflow",
    18: "Negotiation",
    19: "Award Recommendation",
    20: "Approval Workflow",
    21: "Purchase Order / Contract",
    22: "Legal Review",
    23: "Contractor Concurrence",
    24: "Contract Signature",
    25: "Contract Distribution",
    26: "Post-Award Management",
}

STATUS_BY_STEP = {
    1: "Covered", 2: "Partially Covered", 3: "Gap",
    4: "Covered", 5: "Partially Covered", 6: "Gap", 7: "Covered", 8: "Covered",
    9: "Covered", 10: "Partially Covered", 11: "Gap", 12: "Partially Covered",
    13: "Gap", 14: "Partially Covered", 15: "Covered", 16: "Partially Covered",
    17: "Gap", 18: "Gap", 19: "Gap", 20: "Gap", 21: "Gap", 22: "Gap",
    23: "Gap", 24: "Gap", 25: "Gap", 26: "Gap",
}

IMPLEMENTATION_BY_STATUS = {
    "Covered": "Done",
    "Partially Covered": "In Progress",
    "Gap": "Backlog",
    "Decision Required": "In Analysis",
}

EXTRA_REQUIREMENTS = [
    {
        "requirement_id": "CP-X01",
        "requirement_title": "Supplier Self-Service Portal",
        "source_document": "Scope Extension / Assumed Requirement",
        "step_no": 101,
        "process_step": "Supplier Self-Service Portal",
        "process_owner": "C&P",
        "business_requirement": "Suppliers should be able to access RFQ invitations, submit quotations, and view their own procurement records through a self-service portal.",
        "current_method": "Assumed as part of the RFQ process rather than stated as a separate spreadsheet requirement.",
        "target_solution": "Vendor portal pages and supplier-specific access controls in ERPNext.",
        "erp_classification": "ERP",
        "comments_questions": "Treated as an assumed requirement because supplier participation depends on portal access, even though it was not documented as a standalone requirement.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Supplier Portal",
        "priority": "Must Have",
        "coverage_status": "Covered",
        "scope_status": "Assumed Requirement",
        "implementation_status": "Done",
        "related_doctype": "Supplier",
        "related_feature": "Supplier Portal Users",
    },
    {
        "requirement_id": "CP-X02",
        "requirement_title": "C&P Console",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 102,
        "process_step": "C&P Console",
        "process_owner": "C&P",
        "business_requirement": "C&P users need one operational console for RFQs, suppliers, quotations, committees, settings, and opening tasks.",
        "current_method": "Not documented in the source guide as a single console requirement.",
        "target_solution": "cp-console desk page with role-aware navigation and modal actions.",
        "erp_classification": "ERP",
        "comments_questions": "Marked out of documented scope because it was introduced to simplify operations and reduce navigation friction.",
        "phase": "Foundation",
        "module_area": "C&P Console",
        "priority": "Should Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_feature": "cp-console",
    },
    {
        "requirement_id": "CP-X03",
        "requirement_title": "Inline Requirements Tracker",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 103,
        "process_step": "Inline Requirements Tracker",
        "process_owner": "Project Team",
        "business_requirement": "Implementation requirements should be reviewed and updated from the console without opening each backend record manually.",
        "current_method": "Backend DocType list/form update.",
        "target_solution": "Requirement register inside the C&P Console with filters, counters, and inline status updates.",
        "erp_classification": "ERP",
        "comments_questions": "Requested during implementation review after comparing the guide and C&P question list.",
        "phase": "Foundation",
        "module_area": "Requirements Management",
        "priority": "Should Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_doctype": "Vendor Requirement",
        "related_feature": "Requirements Console",
    },
    {
        "requirement_id": "CP-X04",
        "requirement_title": "Supplier Portal User Migration and Audit",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 104,
        "process_step": "Supplier Portal User Migration and Audit",
        "process_owner": "C&P / System Admin",
        "business_requirement": "Supplier contacts with usable email addresses should be converted into supplier portal users with an audit log of changes.",
        "current_method": "Supplier/contact email fields contained combined addresses and inconsistent user links.",
        "target_solution": "Migration utility, portal-user links, primary email indicators, and user creation log.",
        "erp_classification": "ERP",
        "comments_questions": "Not explicit in original requirements but necessary for reliable RFQ email delivery and portal access.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Supplier Portal",
        "priority": "Should Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_doctype": "Supplier",
        "related_feature": "Portal User Audit",
    },
    {
        "requirement_id": "CP-X05",
        "requirement_title": "Two-Stage Committee Bid Opening Controls",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 105,
        "process_step": "Two-Stage Committee Bid Opening Controls",
        "process_owner": "C&P Committee",
        "business_requirement": "Technical bids should be opened before commercial bids, and quotations should remain hidden until required committee actions are completed.",
        "current_method": "Initial RFQ app controls did not fully represent the desired technical/commercial sequence.",
        "target_solution": "Committee ToDos, status labels, opening buttons, and sealed quotation restrictions.",
        "erp_classification": "ERP",
        "comments_questions": "Derived from bid-opening discussions and testing; related to but more detailed than the original guide.",
        "phase": "Bid Opening",
        "module_area": "Bid Opening Committee",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Request for Quotation",
        "related_feature": "Technical / Commercial Opening",
    },
    {
        "requirement_id": "CP-X06",
        "requirement_title": "Custom Supplier Quotation Comparison",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 106,
        "process_step": "Custom Supplier Quotation Comparison",
        "process_owner": "C&P / Evaluation Team",
        "business_requirement": "Evaluators should compare supplier quotation lines with totals, supplier filters, item filters, and bid-opening protections.",
        "current_method": "Standard ERPNext report has permission and usability limitations for committee users.",
        "target_solution": "Role-aware comparison view or report that respects sealed/commercial opening state.",
        "erp_classification": "ERP",
        "comments_questions": "Identified during RFQ testing; still needs final UX and access-control confirmation.",
        "phase": "Evaluation",
        "module_area": "Supplier Quotation Comparison",
        "priority": "Should Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Supplier Quotation",
        "related_feature": "Quotation Comparison",
    },
    {
        "requirement_id": "CP-X07",
        "requirement_title": "Switch-User Test Support",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 107,
        "process_step": "Switch-User Test Support",
        "process_owner": "System Admin",
        "business_requirement": "Administrators need controlled switch-user access for validating supplier, committee, and console permissions.",
        "current_method": "Manual impersonation/testing outside the C&P console.",
        "target_solution": "Switch-user actions and switch-enabled supplier/user filters in the C&P Console.",
        "erp_classification": "ERP",
        "comments_questions": "Testing aid, not a production business process requirement.",
        "phase": "Foundation",
        "module_area": "Access Testing",
        "priority": "Could Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_doctype": "User",
        "related_feature": "Switch User",
    },
    {
        "requirement_id": "CP-X08",
        "requirement_title": "Scheduled Committee Opening Notifications",
        "source_document": "Scope Extension / Implementation Finding",
        "step_no": 108,
        "process_step": "Scheduled Committee Opening Notifications",
        "process_owner": "C&P Committee",
        "business_requirement": "Committee members should receive notification when an RFQ has closed and is due for opening.",
        "current_method": "Manual monitoring of RFQ closing dates.",
        "target_solution": "Scheduled notification process for bid-opening ToDos and committee members.",
        "erp_classification": "ERP",
        "comments_questions": "Requested during testing after scheduler status and email behavior were reviewed.",
        "phase": "Bid Opening",
        "module_area": "Notifications",
        "priority": "Should Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_doctype": "ToDo",
        "related_feature": "Opening Notifications",
    },
    {
        "requirement_id": "CP-S1-01",
        "requirement_title": "Requisition Approval Authority Rules",
        "source_document": "C&P Session 1",
        "step_no": 201,
        "process_step": "Requisition Approval",
        "process_owner": "Head of Technical / Chief Operating Officer / MD",
        "business_requirement": "Every procurement requisition must be approved by the correct authority before C&P sourcing starts. Most requisitions are approved by the Head of Technical, while the Chief Operating Officer and MD are approval authorities for applicable cases.",
        "current_method": "Approval authority is handled outside the implemented requisition approval flow and varies by department and value/context.",
        "target_solution": "Configurable requisition approval workflow with authority routing for Head of Technical, COO, and MD before C&P action.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified that COO can approve requisitions, Head of Technical approves most requisitions, and MD may be a final authority in some cases.",
        "phase": "Foundation",
        "module_area": "Workflow",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Material Request",
        "related_feature": "Requisition Approval Workflow",
    },
    {
        "requirement_id": "CP-S1-02",
        "requirement_title": "Budget Approval Prerequisite",
        "source_document": "C&P Session 1",
        "step_no": 202,
        "process_step": "Budget Approval",
        "process_owner": "Requesting Department / Budget Owner",
        "business_requirement": "Every requisition must include a completed budget approval form before C&P begins sourcing.",
        "current_method": "Budget approval document is handled as an external prerequisite and is not enforced on requisitions.",
        "target_solution": "Add budget approval fields and mandatory attachment validation on requisitions before approval or RFQ creation.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified that budget approval happens before C&P and the approval document may need to be attached through to the RFQ.",
        "phase": "Foundation",
        "module_area": "Material Request",
        "priority": "Must Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Material Request",
        "related_feature": "Budget Approval Attachment",
    },
    {
        "requirement_id": "CP-S1-03",
        "requirement_title": "Carry Budget Approval Documents to RFQ",
        "source_document": "C&P Session 1",
        "step_no": 203,
        "process_step": "RFQ Documentation",
        "process_owner": "C&P",
        "business_requirement": "Budget approval documents attached to requisitions should remain available when C&P creates the RFQ.",
        "current_method": "RFQ creation does not explicitly carry budget approval evidence forward.",
        "target_solution": "Copy or link budget approval attachments from source requisitions to the generated RFQ for audit continuity.",
        "erp_classification": "ERP",
        "comments_questions": "Related to the budget prerequisite and audit trail for C&P sourcing.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Request for Quotation",
        "priority": "Must Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "implementation_notes": "Compatible requisition source items are consolidated into one RFQ line with summed quantities, while a hidden source breakdown keeps each original requisition item traceable for C&P sourcing status.",
        "related_doctype": "Request for Quotation",
        "related_feature": "Budget Attachment Carryover",
    },
    {
        "requirement_id": "CP-S1-04",
        "requirement_title": "Persist RFQ Source Item Selection",
        "source_document": "C&P Session 1",
        "step_no": 204,
        "process_step": "RFQ Creation",
        "process_owner": "C&P",
        "business_requirement": "Selected source requisition items must not be lost when the C&P console refreshes during RFQ creation.",
        "current_method": "Page refresh can clear selected source items before the RFQ is generated.",
        "target_solution": "Persist selected source items in client state or draft generation context until RFQ creation is completed or cancelled.",
        "erp_classification": "ERP",
        "comments_questions": "Observed during engagement testing.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "C&P Console",
        "priority": "Must Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Material Request Item",
        "related_feature": "RFQ Source Selection",
    },
    {
        "requirement_id": "CP-S1-05",
        "requirement_title": "Consolidated Source Items for RFQs",
        "source_document": "C&P Session 1",
        "step_no": 205,
        "process_step": "RFQ Item Consolidation",
        "process_owner": "C&P",
        "business_requirement": "When multiple selected source items represent the same RFQ requirement, they should be merged into one RFQ line and suppliers should see the total quantity or amount required.",
        "current_method": "Selected source items can remain separate, which may confuse supplier pricing and totals.",
        "target_solution": "Group compatible requisition source items into consolidated RFQ lines while retaining traceability back to the original source items.",
        "erp_classification": "ERP",
        "comments_questions": "Session wording: merge both source items as one for RFQs and show the supplier the total amount.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Request for Quotation",
        "priority": "Must Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "implementation_notes": "Compatible requisition source items are consolidated into one RFQ line with summed quantities, while a hidden source breakdown keeps each original requisition item traceable for C&P sourcing status.",
        "related_doctype": "Request for Quotation Item",
        "related_feature": "Source Item Consolidation",
    },
    {
        "requirement_id": "CP-S1-06",
        "requirement_title": "RFQ Currency Must Be Explicitly Selected",
        "source_document": "C&P Session 1",
        "step_no": 206,
        "process_step": "RFQ Currency Selection",
        "process_owner": "C&P",
        "business_requirement": "RFQ currency should default to blank so C&P must intentionally select the currency before supplier quotation activity.",
        "current_method": "Currency can default from company or supplier context, allowing accidental currency selection.",
        "target_solution": "Keep RFQ currency blank on creation and validate that a currency is selected before submission or email send.",
        "erp_classification": "ERP",
        "comments_questions": "Session finding: make currency selection for RFQ default to blank to force a currency selection.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Request for Quotation",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Request for Quotation",
        "related_feature": "RFQ Currency Validation",
    },
    {
        "requirement_id": "CP-S1-07",
        "requirement_title": "Supplier Quotation Draft Save Reliability",
        "source_document": "C&P Session 1",
        "step_no": 207,
        "process_step": "Supplier Portal Draft Save",
        "process_owner": "Supplier / C&P",
        "business_requirement": "Suppliers should be able to save draft quotations before the RFQ closes without errors caused by missing or malformed closing time data.",
        "current_method": "Draft save error was observed in the supplier portal, possibly related to closing time handling.",
        "target_solution": "Validate RFQ closing date/time consistently and default missing closing time safely for draft save, draft update, and final submit.",
        "erp_classification": "ERP",
        "comments_questions": "Session finding to investigate and fix save draft failure in supplier portal.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Supplier Portal",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Supplier Quotation",
        "related_feature": "Draft Quotation Save",
    },
    {
        "requirement_id": "CP-S1-08",
        "requirement_title": "Supplier Quotation Title Carryover",
        "source_document": "C&P Session 1",
        "step_no": 208,
        "process_step": "Supplier Quotation Creation",
        "process_owner": "Supplier / C&P",
        "business_requirement": "Supplier Quotations created from an RFQ should carry the RFQ title so PUR-SQTN records are identifiable by purpose, not only by document number.",
        "current_method": "Supplier Quotation records keep the generated PUR-SQTN number without carrying the RFQ title into the quotation title.",
        "target_solution": "Copy RFQ Title or title into Supplier Quotation title where the field exists during draft creation, draft update, and final submission.",
        "erp_classification": "ERP",
        "comments_questions": "User observed PUR-SQTN records do not carry RFQ title over.",
        "phase": "RFQ & Supplier Portal",
        "module_area": "Supplier Portal",
        "priority": "Should Have",
        "coverage_status": "Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Done",
        "related_doctype": "Supplier Quotation",
        "related_feature": "Title Carryover",
    },
    {
        "requirement_id": "CP-S1-09",
        "requirement_title": "Technical Evaluation Threshold",
        "source_document": "C&P Session 1",
        "step_no": 209,
        "process_step": "Technical Evaluation",
        "process_owner": "Applying Department / Technical Department",
        "business_requirement": "After technical bids are submitted and opened, the applying department must evaluate vendors against a threshold, usually 60 percent. Vendors below the threshold must not progress to commercial bid opening.",
        "current_method": "RFQs carry a configurable technical evaluation threshold hidden from suppliers. Technical evaluations now use a workflow document with supplier scores; commercial opening is blocked until a final technical evaluation is approved.",
        "target_solution": "Evaluation templates, evaluator scoring, RFQ-level pass threshold, and automated gating before commercial bid progression.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified the applying department evaluates technical bids and failed vendors do not progress commercially.",
        "phase": "Evaluation",
        "module_area": "Technical Evaluation",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Request for Quotation",
        "related_feature": "Technical Evaluation Threshold",
    },
    {
        "requirement_id": "CP-S1-10",
        "requirement_title": "Average Multi-Evaluator Technical Scores",
        "source_document": "C&P Session 1",
        "step_no": 210,
        "process_step": "Technical Evaluation Consolidation",
        "process_owner": "C&P / Evaluation Team",
        "business_requirement": "C&P must average multiple technical evaluations and compare the average score against the agreed threshold before vendors move to the commercial stage.",
        "current_method": "Multiple evaluator score rows and RFQ evaluation summary now calculate average vendor scores against the RFQ threshold, but the Send for Approval action and commercial-opening visibility still need to be tightened.",
        "target_solution": "Capture evaluator scores, calculate average vendor score, benchmark against threshold, and lock commercial progression to vendors that pass only after final technical approval is completed.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified C&P takes the average of multiple evaluations after final approval.",
        "phase": "Evaluation",
        "module_area": "Technical Evaluation",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Supplier Quotation",
        "related_feature": "Evaluation Score Aggregation",
    },
    {
        "requirement_id": "CP-S1-11",
        "requirement_title": "Technical Evaluation Final Approval Gate",
        "source_document": "C&P Session 1",
        "step_no": 211,
        "process_step": "Technical Evaluation Approval",
        "process_owner": "Head of Technical / MD",
        "business_requirement": "The Head of Technical or MD must approve the final technical evaluation before vendors can progress into commercial bid opening.",
        "current_method": "Technical evaluation final approval lives on the Vendor Technical Evaluation workflow, but the RFQ action surface still exposes commercial bid opening too early and does not yet provide a clear Send for Approval / Technical Final Approval action sequence.",
        "target_solution": "After evaluators complete their evaluations, show a Send for Approval action to trigger final technical approval. Final approvers should receive/see a Technical Final Approval action, while Open Commercial Bid stays hidden until final approval is complete and the averaged threshold result is accepted.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified Head of Technical or MD gives final technical evaluation approval. UX should prefer an action dropdown pattern similar to the Ingentia Console purchase invoice actions.",
        "phase": "Evaluation",
        "module_area": "Approval Workflow",
        "priority": "Must Have",
        "coverage_status": "Partially Covered",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "In Progress",
        "related_doctype": "Request for Quotation",
        "related_feature": "Technical Approval Gate",
    },
    {
        "requirement_id": "CP-S1-12",
        "requirement_title": "Commercial Evaluation and Tender Board Submission",
        "source_document": "C&P Session 1",
        "step_no": 212,
        "process_step": "Commercial Evaluation",
        "process_owner": "C&P / Tender Board",
        "business_requirement": "Commercial evaluation results must be prepared by C&P and submitted to the Tender Board for award consideration.",
        "current_method": "Commercial evaluation and Tender Board submission are not fully represented in the system workflow.",
        "target_solution": "Commercial evaluation summary, approval routing, and Tender Board submission status with supporting documents.",
        "erp_classification": "ERP",
        "comments_questions": "Session finding: commercial evaluation result is submitted to Tender Board.",
        "phase": "Evaluation",
        "module_area": "Commercial Evaluation",
        "priority": "Must Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Supplier Quotation",
        "related_feature": "Tender Board Submission",
    },
    {
        "requirement_id": "CP-S1-13",
        "requirement_title": "Award Document Upload",
        "source_document": "C&P Session 1",
        "step_no": 213,
        "process_step": "Award Documentation",
        "process_owner": "C&P",
        "business_requirement": "After Tender Board decision, C&P should upload the award document and relevant supporting documents to the procurement record.",
        "current_method": "Award documents are handled outside the current system flow.",
        "target_solution": "Award document attachment section linked to RFQ, quotation comparison, purchase order, or contract record.",
        "erp_classification": "ERP",
        "comments_questions": "Session finding: C&P should be able to upload award and related documents.",
        "phase": "Contracting",
        "module_area": "Award Recommendation",
        "priority": "Must Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Request for Quotation",
        "related_feature": "Award Documentation",
    },
    {
        "requirement_id": "CP-S1-14",
        "requirement_title": "Purchase Order Versus Contract Decision",
        "source_document": "C&P Session 1",
        "step_no": 214,
        "process_step": "Award Instrument Selection",
        "process_owner": "C&P",
        "business_requirement": "One-off procurement should use a Purchase Order, while longer-term engagements of six months or more should use a Contract.",
        "current_method": "PO versus contract selection is a business rule outside the current system guidance.",
        "target_solution": "Add award instrument guidance or validation for PO versus contract based on duration and procurement type.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified one-off purchases use PO; long-term engagements of six months or more can use Contract.",
        "phase": "Contracting",
        "module_area": "Purchase Order / Contract",
        "priority": "Should Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Purchase Order",
        "related_feature": "Award Instrument Decision",
    },
    {
        "requirement_id": "CP-S1-15",
        "requirement_title": "Contract Holder Goods Receipt",
        "source_document": "C&P Session 1",
        "step_no": 215,
        "process_step": "Goods Receipt",
        "process_owner": "Contract Holder / Warehouse / User Department",
        "business_requirement": "When items are received, the contract holder, warehouse, or requesting department should scan products into the system and create the goods receipt.",
        "current_method": "Receipt process is described operationally as product received or GRM and is not linked to the C&P portal workflow.",
        "target_solution": "Use ERPNext Purchase Receipt as the GRM/product received transaction with barcode or scan support where applicable.",
        "erp_classification": "ERP",
        "comments_questions": "Session clarified GRM means Purchase Receipt and can be performed by warehouse or the user department making the request.",
        "phase": "Post-Award",
        "module_area": "Post-Award Management",
        "priority": "Should Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Purchase Receipt",
        "related_feature": "Goods Receipt / GRM",
    },
    {
        "requirement_id": "CP-S1-16",
        "requirement_title": "Custom Email Template Registry",
        "source_document": "C&P Session 1",
        "step_no": 216,
        "process_step": "Procurement Notifications",
        "process_owner": "C&P / System Admin",
        "business_requirement": "All procurement email messages should use a configurable custom template system so business users can maintain subject, body, instructions, and context without code changes.",
        "current_method": "Some emails use ERPNext Email Template when configured; recent supplier and evaluator notifications fall back to in-code templates when no email template exists.",
        "target_solution": "Create a vendor email template registry keyed by notification event, with merge fields for RFQ, supplier, quotation, evaluator, approval, threshold, closing date, and portal links. If no active custom template exists for an event, keep the current in-code fallback.",
        "erp_classification": "ERP",
        "comments_questions": "Requested after supplier/evaluator notification testing. Covers RFQ invitations, evaluator assignment, final approval requests, bid-opening notices, supplier quotation submission notices, and award/commercial workflow emails.",
        "phase": "Foundation",
        "module_area": "Notifications",
        "priority": "Should Have",
        "coverage_status": "Gap",
        "scope_status": "Out of Documented Scope",
        "implementation_status": "Backlog",
        "related_doctype": "Email Template",
        "related_feature": "Vendor Notification Templates",
    },
]


def workbook_path() -> Path:
    for path in WORKBOOK_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Ingentia Questions for C&P.xlsx was not found in vendor_app")


def _column_number(cell_ref: str) -> int:
    number = 0
    for char in re.match(r"[A-Z]+", cell_ref).group(0):
        number = number * 26 + ord(char) - 64
    return number


def _shared_strings(zip_file: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zip_file.namelist():
        return []
    root = ET.fromstring(zip_file.read("xl/sharedStrings.xml"))
    return ["".join((node.text or "") for node in item.findall(".//a:t", NS)) for item in root.findall("a:si", NS)]


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join((node.text or "") for node in cell.findall(".//a:t", NS)).strip()
    value = cell.find("a:v", NS)
    if value is None or value.text is None:
        return ""
    if cell_type == "s":
        return shared_strings[int(value.text)].strip()
    return value.text.strip()


def _sheet_rows(zip_file: zipfile.ZipFile, path: str, shared_strings: list[str]) -> list[list[str]]:
    root = ET.fromstring(zip_file.read(path))
    rows = []
    for row in root.findall(".//a:sheetData/a:row", NS):
        values = {}
        for cell in row.findall("a:c", NS):
            values[_column_number(cell.attrib["r"])] = _cell_value(cell, shared_strings)
        if values:
            rows.append([values.get(i, "") for i in range(1, max(values) + 1)])
    return rows


def _read_workbook() -> dict[str, list[list[str]]]:
    path = workbook_path()
    with zipfile.ZipFile(path) as zip_file:
        workbook = ET.fromstring(zip_file.read("xl/workbook.xml"))
        relationships = ET.fromstring(zip_file.read("xl/_rels/workbook.xml.rels"))
        relmap = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relationships.findall("rel:Relationship", REL_NS)}
        shared_strings = _shared_strings(zip_file)
        sheets = {}
        for sheet in workbook.findall("a:sheets/a:sheet", NS):
            name = sheet.attrib["name"]
            target = relmap[sheet.attrib[REL_ID]]
            sheet_path = "xl/" + target.lstrip("/") if not target.startswith("xl/") else target
            sheets[name] = _sheet_rows(zip_file, sheet_path, shared_strings)
        return sheets


def _clean(value: str) -> str:
    return " ".join((value or "").split())


def _phase(step_no: int) -> str:
    for start, end, phase in PHASE_BY_STEP:
        if start <= step_no <= end:
            return phase
    return "Discovery"


def _priority(step_no: int) -> str:
    if step_no in {4, 7, 8, 9, 15, 16}:
        return "Must Have"
    if step_no in {1, 2, 3, 6, 10, 11, 12, 13, 17, 20, 21}:
        return "Should Have"
    return "Could Have"


def get_vendor_requirement_rows() -> list[dict[str, str]]:
    workbook = _read_workbook()
    rows = []
    sheet_rows = workbook.get("Sheet1") or []
    if not sheet_rows:
        return rows
    headers = sheet_rows[0]
    for raw in sheet_rows[1:]:
        padded = raw + [""] * max(0, len(headers) - len(raw))
        source = {header: _clean(padded[index]) for index, header in enumerate(headers)}
        try:
            step_no = int(float(source.get("Step No") or 0))
        except ValueError:
            step_no = 0
        if not step_no:
            continue
        title = source.get("Process Step") or f"C&P Step {step_no}"
        coverage = STATUS_BY_STEP.get(step_no, "Not Reviewed")
        rows.append({
            "requirement_id": f"CP-{step_no:03d}",
            "requirement_title": title,
            "source_document": "Ingentia Questions for C&P.xlsx",
            "step_no": step_no,
            "process_step": title,
            "process_owner": source.get("Owner"),
            "business_requirement": source.get("Description") or title,
            "current_method": source.get("Current Tool / Method"),
            "target_solution": source.get("To-Be in ERPNext / Portal"),
            "erp_classification": source.get("ERP or Non-ERP") or "Decision Pending",
            "comments_questions": source.get("Comments / Questions"),
            "phase": _phase(step_no),
            "module_area": MODULE_BY_STEP.get(step_no, title),
            "priority": _priority(step_no),
            "coverage_status": coverage,
            "scope_status": "Documented",
            "implementation_status": IMPLEMENTATION_BY_STATUS.get(coverage, "Backlog"),
        })
    rows.extend(EXTRA_REQUIREMENTS)
    return rows
