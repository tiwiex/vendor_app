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
