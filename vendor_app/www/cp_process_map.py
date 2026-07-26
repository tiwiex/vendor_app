from __future__ import annotations

from collections import Counter

import frappe
from markupsafe import Markup, escape


LANES = [
    ("Requester / Department", "requester"),
    ("Requisition Approver", "approver"),
    ("C&P Officer", "cp"),
    ("Supplier", "supplier"),
    ("Opening Committee", "committee"),
    ("Evaluation / Management", "evaluation"),
    ("Legal / Contract Admin", "legal"),
]

COLUMNS = [
    ("01", "Need & Requisition"),
    ("02", "Requisition Approval"),
    ("03", "RFQ Preparation"),
    ("04", "Supplier Submission"),
    ("05", "Technical Opening"),
    ("06", "Evaluation & Commercial"),
    ("07", "Award Approval"),
    ("08", "Contract / Post-Award"),
]

NODE_CELLS = {
    ("requester", 1): [("Identify need", "Create Material Request", "Done", ["CP-001"])],
    ("requester", 2): [("Respond if returned", "Update requisition and resubmit", "In Progress", ["CP-002", "CP-003"])],
    ("approver", 2): [("Approve requisition", "ToDo + email, approve or return with reason", "In Progress", ["CP-002", "CP-003"])],
    ("cp", 3): [("Create RFQ", "RFQ title, suppliers, committee, closing date/time", "Done", ["CP-004", "CP-X02"])],
    ("cp", 4): [("Invite suppliers", "Send RFQ emails and manage portal users", "Done", ["CP-X04", "CP-X01"])],
    ("supplier", 4): [("Submit quotation", "Portal login, technical docs, commercial quote", "Done", ["CP-007", "CP-008", "CP-X01"])],
    ("committee", 5): [("Open technical bid", "Committee ToDos; commercial values remain hidden", "In Progress", ["CP-005", "CP-009", "CP-X05", "CP-X08"])],
    ("evaluation", 6): [
        ("Technical evaluation", "Templates, scoring, evaluator access", "Backlog", ["CP-006", "CP-010", "CP-011", "CP-012", "CP-013"]),
        ("Commercial comparison", "Open commercial bids and compare supplier quote lines", "In Progress", ["CP-014", "CP-015", "CP-016", "CP-X06"]),
    ],
    ("evaluation", 7): [("Award recommendation", "CRC/management review, negotiation, final approval", "Backlog", ["CP-017", "CP-018", "CP-019", "CP-020"])],
    ("legal", 8): [("Contract / PO", "Generate PO or contract, legal review, concurrence, signature, distribution", "Backlog", ["CP-021", "CP-022", "CP-023", "CP-024", "CP-025", "CP-026"])],
}


def get_context(context):
    context.no_cache = 1
    rows = _get_requirement_rows()
    context.rows = rows
    context.metrics = _metrics(rows)
    context.stage_headers = Markup(_stage_headers())
    context.map_rows = Markup(_map_rows(rows))
    context.scope_notes = Markup(_scope_notes(rows))
    context.traceability_rows = Markup(_traceability_rows(rows))
    return context


def _get_requirement_rows():
    if frappe.db.exists("DocType", "Vendor Requirement"):
        rows = frappe.get_all(
            "Vendor Requirement",
            fields=[
                "requirement_id",
                "requirement_title",
                "phase",
                "module_area",
                "implementation_status",
                "scope_status",
                "target_solution",
                "comments_questions",
                "business_requirement",
                "step_no",
            ],
            order_by="step_no asc, requirement_id asc",
            limit_page_length=500,
        )
        if rows:
            return [dict(row) for row in rows]
    from vendor_app.requirements_source import get_vendor_requirement_rows

    return get_vendor_requirement_rows()


def _metrics(rows):
    counts = Counter(row.get("implementation_status") or "Backlog" for row in rows)
    return {
        "total": len(rows),
        "done": counts.get("Done", 0),
        "in_progress": counts.get("In Progress", 0),
        "backlog": counts.get("Backlog", 0),
    }


def _slug(value):
    return "".join(char.lower() if char.isalnum() else "-" for char in str(value or "")).strip("-")


def _badge(value):
    return f'<span class="badge {_slug(value)}">{escape(value or "")}</span>'


def _stage_headers():
    return "".join(
        f'<div class="stage"><span>{escape(no)}</span><strong>{escape(title)}</strong></div>'
        for no, title in COLUMNS
    )


def _req_chips(ids, known):
    chips = []
    for req_id in ids:
        if req_id not in known:
            continue
        chips.append(f'<a class="req-chip" href="#req-{escape(req_id)}">{escape(req_id)}</a>')
    return "".join(chips)


def _node(title, description, status, requirement_ids, known):
    return f"""
        <article class="node {_slug(status)}">
            <div><strong>{escape(title)}</strong>{_badge(status)}</div>
            <p>{escape(description)}</p>
            <footer>{_req_chips(requirement_ids, known)}</footer>
        </article>
    """


def _map_rows(rows):
    known = {row.get("requirement_id") for row in rows}
    html = []
    for lane_name, lane_key in LANES:
        html.append(f'<div class="lane-label"><strong>{escape(lane_name)}</strong></div>')
        for col in range(1, 9):
            nodes = "".join(_node(*item, known) for item in NODE_CELLS.get((lane_key, col), []))
            html.append(f'<div class="lane-cell col-{col}">{nodes}</div>')
    return "".join(html)


def _scope_notes(rows):
    extras = [row for row in rows if row.get("scope_status") != "Documented"]
    if not extras:
        return '<li><strong>No additional scope notes recorded.</strong></li>'
    return "".join(
        f'<li><strong>{escape(row.get("requirement_id"))} {escape(row.get("requirement_title"))}</strong>'
        f'<span>{escape(row.get("comments_questions") or row.get("business_requirement") or "")}</span></li>'
        for row in extras
    )


def _traceability_rows(rows):
    def sort_key(row):
        try:
            return int(row.get("step_no") or 0)
        except Exception:
            return 0

    return "".join(
        f'<tr id="req-{escape(row.get("requirement_id"))}">'
        f'<td>{escape(row.get("requirement_id"))}</td>'
        f'<td>{escape(row.get("requirement_title"))}</td>'
        f'<td>{escape(row.get("phase"))}</td>'
        f'<td>{escape(row.get("module_area"))}</td>'
        f'<td>{_badge(row.get("implementation_status"))}</td>'
        f'<td>{escape(row.get("target_solution"))}</td>'
        f'</tr>'
        for row in sorted(rows, key=sort_key)
    )
