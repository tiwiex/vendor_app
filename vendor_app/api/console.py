import glob
import json
import os
import re
from collections import Counter

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, now_datetime, validate_email_address, get_url_to_form, escape_html

from vendor_app.api.sourcing import consolidate_rfq_items, get_rfq_qty_by_mr_item, make_request_for_quotation
from vendor_app.utils.cp_action_log import get_recent_action_logs, log_cp_action
from vendor_app.utils.requisition_amend import amend_returned_requisition, resolve_open_requisition_name


ADMIN_ROLES = {"System Manager", "Purchase Manager", "C&P Admin"}
STORY_STATES = ("Proposed", "Ready", "In progress", "In review", "Done", "Blocked")
FINAL_APPROVAL_TODO_PREFIX = "Complete final technical approval for evaluation"
VENDOR_CONSOLE_ROLES = {
    "C&P Admin",
    "C&P Requisition",
    "C&P Approver",
    "C&P Officer",
    "C&P Evaluator",
    "C&P Committee",
    "C&P Unsealer",
    "C&P Switcher",
    "C&P Registration Approver",
    "Vendor C&P Officer",
    "Vendor Evaluator",
    "Vendor Bid Opening Committee",
    "Vendor Bid Unsealer",
    "Vendor User Switcher",
    "Requisition Approver",
    "Vendor Registration Approver",
}
DEFAULT_CONSOLE_PERMISSIONS = [
    {
        "view_key": "dashboard",
        "label": "Dashboard",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Requisition, C&P Approver, C&P Evaluator, C&P Committee, C&P Unsealer, C&P Switcher, Vendor C&P Officer, Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Vendor User Switcher, Purchase Manager, System Manager",
    },
    {
        "view_key": "rfqs",
        "label": "RFQs",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Committee, C&P Unsealer, Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "create_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "allow_create": 1,
    },
    {
        "view_key": "requisitions",
        "label": "Requisition",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Requisition, C&P Approver, Vendor C&P Officer, Requisition Approver, Purchase Manager, System Manager",
        "create_roles": "C&P Admin, C&P Officer, C&P Requisition, Vendor C&P Officer, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, C&P Requisition, C&P Approver, Vendor C&P Officer, Requisition Approver, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, C&P Approver, Requisition Approver, Purchase Manager, System Manager",
        "allow_create": 1,
    },
    {
        "view_key": "supplier-quotations",
        "label": "Supplier Quotations",
        "allowed_roles": "C&P Admin, C&P Evaluator, C&P Committee, C&P Unsealer, Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
    },
    {
        "view_key": "purchase-orders",
        "label": "Purchase Orders",
        "allowed_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "create_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "allow_create": 1,
    },

    {
        "view_key": "vendor-registrations",
        "label": "Vendor Registrations",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Registration Approver, Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, C&P Registration Approver, Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, C&P Registration Approver, Vendor Registration Approver, Purchase Manager, System Manager",
        "allow_manage": 1,
    },
    {
        "view_key": "suppliers",
        "label": "Suppliers",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Evaluator, C&P Registration Approver, Vendor C&P Officer, Vendor Evaluator, Vendor Registration Approver, Purchase Manager, System Manager",
        "create_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, C&P Registration Approver, Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, C&P Officer, C&P Registration Approver, Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
        "allow_create": 1,
        "allow_manage": 1,
    },
    {
        "view_key": "committee",
        "label": "Committees",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Committee, C&P Unsealer, Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, C&P Officer, C&P Registration Approver, Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
        "open_bid_roles": "C&P Committee, C&P Unsealer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "allow_manage": 1,
        "allow_open_bid": 1,
    },
    {
        "view_key": "todos",
        "label": "Opening Tasks",
        "allowed_roles": "C&P Admin, C&P Committee, C&P Unsealer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "open_bid_roles": "C&P Committee, C&P Unsealer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "allow_open_bid": 1,
    },
    {
        "view_key": "settings",
        "label": "RFQ Settings",
        "allowed_roles": "C&P Admin, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, Purchase Manager, System Manager",
        "switch_user_roles": "C&P Admin, C&P Switcher, Vendor User Switcher, Purchase Manager, System Manager",
        "allow_manage": 1,
        "allow_switch_user": 1,
    },
    {
        "view_key": "requirements",
        "label": "Requirements",
        "allowed_roles": "C&P Admin, C&P Officer, C&P Evaluator, C&P Committee, Vendor C&P Officer, Vendor Evaluator, Vendor Bid Opening Committee, Purchase Manager, System Manager",
        "edit_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "manage_roles": "C&P Admin, C&P Officer, Vendor C&P Officer, Purchase Manager, System Manager",
        "allow_manage": 1,
    },
    {
        "view_key": "action-log",
        "label": "Action Log",
        "allowed_roles": "C&P Admin, Purchase Manager, System Manager",
    },
]


@frappe.whitelist()
def send_rfq_supplier_emails(rfq_name, force=False):
    """Send RFQ emails to managed Supplier portal users only.

    ERPNext's standard RFQ sender creates Website Users and appends the supplier-row
    email to Supplier.portal_users. This app treats portal access as explicit C&P
    console setup, so RFQ contact emails are delivery metadata only and are never
    converted into login accounts by the email send action.
    """
    from erpnext.buying.doctype.request_for_quotation.request_for_quotation import check_portal_enabled

    check_portal_enabled("Request for Quotation")
    rfq = frappe.get_doc("Request for Quotation", rfq_name)
    if rfq.docstatus != 1:
        frappe.throw(_("RFQ must be submitted before supplier emails can be sent."))

    force = cint(force)
    use_fallback_email = not rfq.get("email_template")
    should_ignore_sent_flag = force or use_fallback_email
    expected_suppliers = [
        row.supplier
        for row in rfq.suppliers
        if row.supplier and row.send_email and (should_ignore_sent_flag or not row.email_sent)
    ]
    recipient_map = _get_rfq_supplier_portal_recipients(rfq)
    _validate_rfq_supplier_recipient_map(expected_suppliers, recipient_map)

    link = rfq.get_link()
    sent_suppliers = []
    for rfq_supplier in rfq.suppliers:
        if not rfq_supplier.send_email or (rfq_supplier.email_sent and not should_ignore_sent_flag):
            continue
        recipients = recipient_map.get(rfq_supplier.supplier) or []
        if not recipients:
            continue

        if use_fallback_email:
            _send_fallback_rfq_supplier_email(rfq, rfq_supplier, recipients, link)
        else:
            mail_row = frappe._dict(rfq_supplier.as_dict())
            mail_row.email_id = recipients
            rfq.validate_email_id(mail_row)
            rfq.update_supplier_part_no(rfq_supplier.supplier)
            rfq.supplier_rfq_mail(mail_row, "", link)
        rfq_supplier.email_sent = 1
        rfq_supplier.save(ignore_permissions=True)
        sent_suppliers.append(rfq_supplier.supplier)

    _create_rfq_opening_tasks_if_needed(rfq)
    return {"rfq": rfq.name, "sent_suppliers": sent_suppliers}


def _get_rfq_supplier_portal_recipients(rfq):
    suppliers = [row.supplier for row in rfq.suppliers if row.supplier and row.send_email]
    if not suppliers:
        return {}

    rows = frappe.db.sql(
        """
        SELECT pu.parent AS supplier, pu.user
        FROM `tabPortal User` pu
        INNER JOIN `tabUser` u ON u.name = pu.user
        WHERE pu.parenttype = 'Supplier'
          AND pu.parent IN %(suppliers)s
          AND COALESCE(pu.user, '') != ''
          AND u.enabled = 1
        ORDER BY pu.parent, pu.idx, pu.user
        """,
        {"suppliers": tuple(set(suppliers))},
        as_dict=1,
    )

    recipient_map = {}
    for row in rows:
        recipient_map.setdefault(row.supplier, []).append(row.user)
    return recipient_map


def _validate_rfq_supplier_recipient_map(expected_suppliers, recipient_map):
    missing = [supplier for supplier in expected_suppliers if not recipient_map.get(supplier)]
    by_user = {}

    for supplier, users in recipient_map.items():
        for user in users:
            by_user.setdefault(user.lower(), {"user": user, "suppliers": set()})["suppliers"].add(supplier)

    duplicate_users = {
        details["user"]: sorted(details["suppliers"])
        for details in by_user.values()
        if len(details["suppliers"]) > 1
    }

    if missing:
        frappe.throw(
            _("Cannot send RFQ emails because these suppliers do not have an enabled portal user: {0}").format(
                ", ".join(sorted(missing))
            )
        )

    if duplicate_users:
        messages = ["{0}: {1}".format(user, ", ".join(suppliers)) for user, suppliers in sorted(duplicate_users.items())]
        frappe.throw(_("A supplier portal user cannot be shared across RFQ suppliers: {0}").format("; ".join(messages)))


def handle_rfq_submit(doc, method=None):
    send_rfq_supplier_emails(doc.name, force=not doc.get("email_template"))


def _send_fallback_rfq_supplier_email(rfq, rfq_supplier, recipients, link):
    title = rfq.get("rfq_title") or rfq.get("title") or rfq.name
    frappe.sendmail(
        recipients=recipients,
        subject=_("Request for Quotation {0}: {1}").format(rfq.name, title),
        message=_get_fallback_rfq_supplier_email_message(rfq, rfq_supplier, link),
        reference_doctype=rfq.doctype,
        reference_name=rfq.name,
        now=False,
    )


def _get_fallback_rfq_supplier_email_message(rfq, rfq_supplier, link):
    title = rfq.get("rfq_title") or rfq.get("title") or rfq.name
    closing = " ".join(
        part
        for part in [str(rfq.get("closing_date") or "").strip(), str(rfq.get("closing_time") or "").strip()]
        if part
    ) or "-"
    detail_rows = _get_email_detail_rows(
        [
            (_("RFQ"), escape_html(rfq.name)),
            (_("Title"), escape_html(title)),
            (_("Company"), escape_html(rfq.get("company") or "")),
            (_("Currency"), escape_html(rfq.get("currency") or "")),
            (_("Closing"), escape_html(closing)),
            (_("Supplier"), escape_html(rfq_supplier.supplier_name or rfq_supplier.supplier or "")),
        ]
    )
    return """
        <p>{greeting}</p>
        <p>{intro}</p>

        <p>
            <a href="{link}" style="background:#0f62fe;border-radius:4px;color:#fff;display:inline-block;font-weight:600;padding:10px 14px;text-decoration:none;">
                {open_rfq}
            </a>
        </p>

        <table style="border-collapse:collapse;margin:16px 0;width:100%;">
            <tbody>{detail_rows}</tbody>
        </table>

        <p style="font-weight:600;margin:16px 0 8px;">{instructions_heading}</p>
        <ol style="margin-top:0;padding-left:20px;">
            <li>{instruction_open}</li>
            <li>{instruction_review}</li>
            <li>{instruction_submit}</li>
            <li>{instruction_deadline}</li>
        </ol>
    """.format(
        greeting=_("Hello,"),
        intro=_("You have been invited to submit a quotation for this Request for Quotation."),
        link=escape_html(link),
        open_rfq=_("Open RFQ"),
        detail_rows=detail_rows,
        instructions_heading=_("Supplier instructions"),
        instruction_open=_("Open the RFQ link and sign in with your supplier portal account."),
        instruction_review=_("Review the RFQ details, requested items, requirements, and any attached documents."),
        instruction_submit=_("Save a draft if needed, then submit your technical and commercial bid before the RFQ closes."),
        instruction_deadline=_("Late submissions cannot be accepted after the closing date and time."),
    )


def _get_email_detail_rows(rows):
    cell_label_style = "border:1px solid #d9e2ec;background:#f6f8fa;font-weight:600;padding:8px;width:220px;"
    cell_value_style = "border:1px solid #d9e2ec;padding:8px;"
    return "".join(
        '<tr><td style="{0}">{1}</td><td style="{2}">{3}</td></tr>'.format(
            cell_label_style,
            escape_html(label),
            cell_value_style,
            value or "-",
        )
        for label, value in rows
    )


def _create_rfq_opening_tasks_if_needed(rfq):
    try:
        from vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation import (
            create_quote_or_bid_opening,
            skip_supplier_quotation_opening_by_committee,
        )
    except Exception:
        return

    if skip_supplier_quotation_opening_by_committee(rfq.name):
        return

    create_quote_or_bid_opening(rfq)


@frappe.whitelist()
def get_console_data(company=None):
    if not _has_console_access():
        frappe.throw(_("You do not have permission to access the C&P Console."))

    rfqs = _safe_console_section("recent_rfqs", _get_recent_rfqs, company, fallback=[])
    requisitions = _safe_console_section("recent_requisitions", _get_recent_requisitions, company, fallback=[])
    supplier_quotations = _safe_console_section(
        "recent_supplier_quotations", _get_recent_supplier_quotations, company, fallback=[]
    )
    purchase_orders = _safe_console_section("recent_purchase_orders", _get_recent_purchase_orders, company, fallback=[])
    vendor_registrations = _safe_console_section(
        "recent_vendor_registrations", _get_recent_vendor_registrations, fallback=[]
    )
    my_tasks = _safe_console_section("my_opening_tasks", _get_opening_tasks, only_current_user=True, fallback=[])
    committee_tasks = _safe_console_section(
        "committee_opening_tasks", _get_opening_tasks, only_current_user=False, fallback=[]
    )

    permissions = _get_view_permissions()
    action_logs = []
    if _can_view_area("action-log", permissions):
        action_logs = _safe_console_section("action_logs", get_recent_action_logs, company, fallback=[])

    supplier_payload = {"rows": [], "count": 0}
    if _can_view_area("suppliers", permissions):
        supplier_payload = _safe_console_section(
            "recent_suppliers", get_suppliers, limit_start=0, limit=50, fallback={"rows": [], "count": 0}
        )
    summary = _safe_console_section(
        "summary",
        _get_summary,
        company,
        rfqs,
        requisitions,
        supplier_quotations,
        purchase_orders,
        vendor_registrations,
        fallback={},
    )

    return {
        "can_switch_user": _can_switch_user(permissions),
        "can_manage_setup": _can_manage_setup(permissions),
        "can_create_rfq": _can_create_rfq(permissions),
        "can_create_requisition": _can_create_requisition(permissions),
        "can_approve_requisition": _can_approve_requisition(permissions),
        "can_create_purchase_order": _can_create_purchase_order(permissions),
        "can_approve_vendor_registration": _can_approve_vendor_registration(permissions),
        "view_permissions": permissions,
        "summary": summary,
        "recent_rfqs": rfqs,
        "recent_requisitions": requisitions,
        "recent_supplier_quotations": supplier_quotations,
        "recent_purchase_orders": purchase_orders,
        "recent_vendor_registrations": vendor_registrations,
        "recent_suppliers": supplier_payload.get("rows", []),
        "supplier_pagination": supplier_payload,
        "committees": _get_committees(),
        "my_opening_tasks": my_tasks,
        "committee_tasks": committee_tasks,
        "action_logs": action_logs,
    }


def _safe_console_section(section_name, fn, *args, fallback=None, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "CP Console section failed: {0}".format(section_name))
        return fallback


@frappe.whitelist()
def approve_requisition(name):
    _require_requisition_approver()
    doc = frappe.get_doc("Material Request", name)
    doc.check_permission("read")
    _ensure_requisition_fields()
    if doc.docstatus != 1:
        frappe.throw(_("Only submitted Material Requests can be approved."))
    state = _effective_requisition_state(doc)
    if state == "Approved":
        return {"status": "Approved", "message": _("Requisition is already approved.")}
    if state == "Returned":
        frappe.throw(_("Returned requisitions must be corrected and resubmitted before approval."))
    doc.db_set("custom_requisition_approval_state", "Approved", update_modified=True)
    doc.db_set("custom_requisition_approved_by", frappe.session.user, update_modified=False)
    doc.db_set("custom_requisition_approved_on", now_datetime(), update_modified=False)
    doc.add_comment("Comment", _("Requisition approved by {0}.").format(frappe.session.user))
    log_cp_action(
        "Approved",
        "Material Request",
        doc.name,
        details=_("Requisition approved by {0}.").format(frappe.session.user),
        company=doc.get("company"),
    )
    _close_requisition_approval_todos(doc.name)
    _notify_cp_officers_requisition_approved(doc)
    return {"status": "Approved", "message": _("Requisition approved. C&P can now create the RFQ.")}


@frappe.whitelist()
def return_requisition(name, reason=None):
    _require_requisition_approver()
    reason = (reason or "").strip()
    if not reason:
        frappe.throw(_("Enter a return reason."))
    doc = frappe.get_doc("Material Request", name)
    doc.check_permission("read")
    _ensure_requisition_fields()
    if doc.docstatus != 1:
        frappe.throw(_("Only submitted Material Requests can be returned."))
    doc.db_set("custom_requisition_approval_state", "Returned", update_modified=True)
    doc.db_set("custom_requisition_approved_by", frappe.session.user, update_modified=False)
    doc.db_set("custom_requisition_approved_on", now_datetime(), update_modified=False)
    doc.db_set("custom_requisition_return_reason", reason, update_modified=False)
    doc.add_comment("Comment", _("Requisition returned by {0}: {1}").format(frappe.session.user, reason))
    log_cp_action(
        "Returned",
        "Material Request",
        doc.name,
        details=_("Requisition returned by {0}: {1}").format(frappe.session.user, reason),
        company=doc.get("company"),
    )
    _close_requisition_approval_todos(doc.name)
    doc.reload()
    amended = amend_returned_requisition(doc)
    _notify_requisition_owner_returned(amended, reason)
    return {
        "status": "Returned",
        "amended_name": amended.name,
        "message": _("Requisition returned. The requester can edit {0} and submit it again.").format(amended.name),
    }


@frappe.whitelist()
def get_open_requisition_name(name):
    if not name or not frappe.db.exists("Material Request", name):
        frappe.throw(_("Select a valid Material Request."))
    doc = frappe.get_doc("Material Request", name)
    doc.check_permission("read")
    open_name = resolve_open_requisition_name(name)
    if open_name != name and frappe.db.exists("Material Request", open_name):
        frappe.get_doc("Material Request", open_name).check_permission("read")
    return open_name


@frappe.whitelist()
def get_vendor_registration_detail(name):
    if not _can_view_area("vendor-registrations"):
        frappe.throw(_("You do not have permission to view vendor registrations."), frappe.PermissionError)
    if not name or not frappe.db.exists("Vendor Registration", name):
        frappe.throw(_("Select a valid Vendor Registration."))
    doc = frappe.get_doc("Vendor Registration", name)
    doc.check_permission("read")
    return _vendor_registration_detail(doc)


@frappe.whitelist()
def accept_vendor_registration_requirements(name):
    if not _can_approve_vendor_registration():
        frappe.throw(_("You do not have permission to review vendor registrations."), frappe.PermissionError)
    from vendor_app.vendor_app.doctype.vendor_registration.vendor_registration import accept_attached_requirements

    return accept_attached_requirements(name)


@frappe.whitelist()
def approve_vendor_registration(name):
    if not _can_approve_vendor_registration():
        frappe.throw(_("You do not have permission to approve vendor registrations."), frappe.PermissionError)
    from vendor_app.vendor_app.doctype.vendor_registration.vendor_registration import approve_registration

    return approve_registration(name)


@frappe.whitelist()
def reject_vendor_registration(name, reason=None):
    if not _can_approve_vendor_registration():
        frappe.throw(_("You do not have permission to reject vendor registrations."), frappe.PermissionError)
    from vendor_app.vendor_app.doctype.vendor_registration.vendor_registration import reject_registration

    return reject_registration(name, reason=reason)


@frappe.whitelist()
def get_switchable_users(search=None, limit=30, only_switch_users=0):
    if not _can_switch_user():
        frappe.throw(_("You do not have permission to switch users."), frappe.PermissionError)

    limit = max(min(int(limit or 30), 100), 1)
    only_switch_users = bool(int(only_switch_users or 0))
    conditions = ["u.enabled = 1", "u.name NOT IN ('Guest', 'Administrator')"]
    values = {}
    joins = ""

    if search:
        values["search"] = f"%{search}%"
        conditions.append("(u.name LIKE %(search)s OR u.full_name LIKE %(search)s)")

    if only_switch_users:
        joins = """
            INNER JOIN `tabHas Role` hr
                ON hr.parenttype = 'User'
               AND hr.parent = u.name
               AND hr.role = 'Vendor User Switcher' 
        """

    values["limit"] = limit
    return frappe.db.sql(
        f"""
        SELECT DISTINCT u.name, u.full_name, u.user_type
        FROM `tabUser` u
        {joins}
        WHERE {' AND '.join(conditions)}
        ORDER BY u.user_type ASC, u.full_name ASC, u.name ASC
        LIMIT %(limit)s
        """,
        values,
        as_dict=True,
    )


@frappe.whitelist()
def get_suppliers(search=None, limit_start=0, limit=50, only_switch_users=0):
    if not _can_view_area("suppliers"):
        frappe.throw(_("You do not have permission to view suppliers."), frappe.PermissionError)
    limit_start = max(int(limit_start or 0), 0)
    limit = max(min(int(limit or 50), 100), 1)
    only_switch_users = bool(int(only_switch_users or 0))
    rows = _get_recent_suppliers(search=search, limit_start=limit_start, limit=limit + 1, only_switch_users=only_switch_users)
    has_more = len(rows) > limit
    rows = rows[:limit]
    return {
        "rows": rows,
        "limit": limit,
        "limit_start": limit_start,
        "next_start": limit_start + len(rows),
        "has_more": has_more,
        "search": search or "",
    }


@frappe.whitelist()
def get_rfqs(search=None, limit_start=0, limit=50, summary_filter=None, company=None):
    if not _can_view_area("rfqs"):
        frappe.throw(_("You do not have permission to view RFQs."), frappe.PermissionError)
    limit_start = max(int(limit_start or 0), 0)
    limit = max(min(int(limit or 50), 100), 1)
    return _get_rfqs_payload(
        company=company,
        search=search,
        limit_start=limit_start,
        limit=limit,
        summary_filter=summary_filter,
    )


@frappe.whitelist()
def get_requisition_items(name):
    if not _can_view_area("requisitions"):
        frappe.throw(_("You do not have permission to view requisitions."), frappe.PermissionError)
    if not name or not frappe.db.exists("Material Request", name):
        frappe.throw(_("Select a valid Material Request."))

    doc = frappe.get_doc("Material Request", name)
    doc.check_permission("read")
    requester = _get_requester_profile(doc.owner)
    items = frappe.get_all(
        "Material Request Item",
        filters={"parent": name},
        fields=["name", "idx", "item_code", "item_name", "description", "qty", "ordered_qty", "received_qty", "uom", "schedule_date"],
        order_by="idx asc",
    )
    rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in items])
    submitted_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in items], docstatus=1)
    draft_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in items], docstatus=0)
    po_qty = _get_po_qty_by_mr_item([row.name for row in items])
    rows = []
    requested_total = 0
    remaining_total = 0
    sourced_lines = 0
    item_statuses = []
    for row in items:
        requested_qty = row.qty or 0
        row_rfq_qty = rfq_qty.get(row.name, 0)
        row_submitted_rfq_qty = submitted_rfq_qty.get(row.name, 0)
        row_draft_rfq_qty = draft_rfq_qty.get(row.name, 0)
        row_po_qty = po_qty.get(row.name, 0)
        remaining_qty = max(requested_qty - max(row_rfq_qty, row_po_qty, row.ordered_qty or 0), 0)
        sourcing_status = _requisition_item_sourcing_status(
            requested_qty,
            row_submitted_rfq_qty,
            row_draft_rfq_qty,
            row_rfq_qty,
            row_po_qty,
            row.ordered_qty or 0,
        )
        requested_total += requested_qty
        remaining_total += remaining_qty
        if remaining_qty < requested_qty:
            sourced_lines += 1
        item_statuses.append(sourcing_status)
        rows.append(
            {
                "name": row.name,
                "idx": row.idx,
                "item_code": row.item_code,
                "item_name": row.item_name,
                "description": row.description,
                "qty": requested_qty,
                "uom": row.uom,
                "schedule_date": row.schedule_date,
                "rfq_qty": row_rfq_qty,
                "submitted_rfq_qty": row_submitted_rfq_qty,
                "draft_rfq_qty": row_draft_rfq_qty,
                "po_qty": row_po_qty,
                "ordered_qty": row.ordered_qty or 0,
                "received_qty": row.received_qty or 0,
                "remaining_qty": remaining_qty,
                "sourcing_status": sourcing_status,
            }
        )

    sourced_total = max(requested_total - remaining_total, 0)
    rfqs = _get_rfqs_for_material_request(doc.name)
    return {
        "name": doc.name,
        "status": doc.status,
        "approval_state": _effective_requisition_state(doc),
        "transaction_date": doc.transaction_date,
        "schedule_date": doc.schedule_date,
        "material_request_type": doc.material_request_type,
        "requester": requester.get("label"),
        "requester_email": requester.get("email"),
        "requester_department": requester.get("department"),
        "sourcing_status": _requisition_overall_sourcing_status(requested_total, remaining_total, item_statuses),
        "sourced_lines": sourced_lines,
        "open_lines": len(rows) - sourced_lines,
        "sourced_qty": sourced_total,
        "remaining_qty": remaining_total,
        "rfqs": rfqs,
        "items": rows,
    }


def _get_rfqs_for_material_request(material_request):
    if not material_request:
        return []
    return frappe.db.sql(
        """
        SELECT DISTINCT
            rfq.name,
            rfq.rfq_title,
            rfq.status,
            rfq.docstatus,
            rfq.modified
        FROM `tabRequest for Quotation Item` rqi
        INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = rqi.parent
        WHERE rqi.material_request = %(material_request)s
          AND rfq.docstatus < 2
          AND coalesce(rfq.status, '') != 'Cancelled'
        ORDER BY rfq.modified DESC
        """,
        {"material_request": material_request},
        as_dict=True,
    )


@frappe.whitelist()
def get_requisition_item_pool(company=None, search=None, limit_start=0, limit=100, include_fully_sourced=0):
    if not _can_view_area("requisitions"):
        frappe.throw(_("You do not have permission to view requisitions."), frappe.PermissionError)

    limit_start = max(cint(limit_start), 0)
    limit = max(min(cint(limit) or 100, 200), 1)
    include_fully_sourced = cint(include_fully_sourced)
    conditions = [
        "mr.docstatus = 1",
        "mr.status != 'Stopped'",
        "mr.material_request_type = 'Purchase'",
        "mr.per_ordered < 99.99",
    ]
    values = {"limit_start": limit_start, "limit": limit + 1}
    if company and frappe.db.has_column("Material Request", "company"):
        conditions.append("mr.company = %(company)s")
        values["company"] = company
    has_approval_column = frappe.db.has_column("Material Request", "custom_requisition_approval_state")
    approval_select = "mr.custom_requisition_approval_state" if has_approval_column else "NULL as custom_requisition_approval_state"
    if has_approval_column:
        conditions.append("coalesce(mr.custom_requisition_approval_state, '') in ('', 'Approved')")
    if search:
        conditions.append(
            "(mr.name like %(search)s or mri.item_code like %(search)s or mri.item_name like %(search)s or mri.description like %(search)s)"
        )
        values["search"] = f"%{search}%"

    rows = frappe.db.sql(
        f"""
        SELECT
            mri.name,
            mri.parent as material_request,
            mri.idx,
            mri.item_code,
            mri.item_name,
            mri.description,
            mri.qty,
            mri.ordered_qty,
            mri.received_qty,
            mri.uom,
            mri.schedule_date,
            mr.company,
            mr.status as requisition_status,
            mr.transaction_date,
            mr.owner,
            {approval_select}
        FROM `tabMaterial Request Item` mri
        INNER JOIN `tabMaterial Request` mr ON mr.name = mri.parent
        WHERE {" AND ".join(conditions)}
        ORDER BY mr.transaction_date desc, mr.modified desc, mri.idx asc
        LIMIT %(limit)s OFFSET %(limit_start)s
        """,
        values,
        as_dict=True,
    )
    rows = [row for row in rows if frappe.has_permission("Material Request", "read", row.material_request)]
    enriched = _enrich_requisition_item_rows(rows)
    if not include_fully_sourced:
        enriched = [row for row in enriched if row["remaining_qty"] > 0]
    has_more = len(enriched) > limit
    enriched = enriched[:limit]
    return {
        "rows": enriched,
        "limit": limit,
        "limit_start": limit_start,
        "next_start": limit_start + len(enriched),
        "has_more": has_more,
        "search": search or "",
    }


@frappe.whitelist()
def generate_rfq_from_requisition(name, preview=0):
    if not _can_create_rfq():
        frappe.throw(_("You do not have permission to create Request for Quotation."), frappe.PermissionError)
    if not name or not frappe.db.exists("Material Request", name):
        frappe.throw(_("Select a valid Material Request."))

    mr = frappe.get_doc("Material Request", name)
    mr.check_permission("read")
    if mr.docstatus != 1:
        frappe.throw(_("Only submitted Material Requests can be converted to RFQ."))
    if mr.material_request_type != "Purchase":
        frappe.throw(_("Only Purchase Material Requests can be converted to RFQ."))

    rfq = make_request_for_quotation(name)
    if not rfq.get("items"):
        frappe.throw(_("No remaining requisition items are available for RFQ."))

    if cint(preview):
        return _rfq_generation_response(rfq, preview=True)

    _insert_incomplete_rfq_draft(rfq)
    frappe.db.commit()
    return _rfq_generation_response(rfq, preview=False)


@frappe.whitelist()
def generate_rfq_from_requisition_items(items, preview=0):
    if not _can_create_rfq():
        frappe.throw(_("You do not have permission to create Request for Quotation."), frappe.PermissionError)

    if isinstance(items, str):
        items = frappe.parse_json(items)
    item_names = [item for item in (items or []) if item]
    if not item_names:
        frappe.throw(_("Select at least one requisition item."))

    rfq = _make_rfq_from_requisition_items(item_names)
    if not rfq.get("items"):
        frappe.throw(_("No remaining selected requisition items are available for RFQ."))
    if cint(preview):
        return _rfq_generation_response(rfq, preview=True)

    _insert_incomplete_rfq_draft(rfq)
    frappe.db.commit()
    return _rfq_generation_response(rfq, preview=False)


@frappe.whitelist()
def switch_console_user(user, reason=None):
    if not _can_switch_user():
        frappe.throw(_("You do not have permission to switch users."), frappe.PermissionError)
    if not user or user in ("Guest", "Administrator"):
        frappe.throw(_("Select a valid enabled user."))
    if not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("User {0} is not an enabled user.").format(user))

    reason = reason or _("C&P Console access testing")
    frappe.get_doc(
        {
            "doctype": "Activity Log",
            "subject": _("User {0} switched to {1} from C&P Console").format(frappe.session.user, user),
            "operation": "Impersonate",
            "user": frappe.session.user,
            "status": "Success",
            "reference_doctype": "User",
            "reference_name": user,
            "content": reason,
        }
    ).insert(ignore_permissions=True)
    log_cp_action(
        "User Switched",
        "User",
        user,
        details=_("User {0} switched to {1} from C&P Console").format(frappe.session.user, user),
        user=frappe.session.user,
    )
    frappe.local.login_manager.impersonate(user)
    return {"status": "success", "user": user, "message": _("Switched to {0}").format(user)}


@frappe.whitelist()
def create_committee(committee_name, minimum_no_of_members_needed_to_open=2, is_technical_bid_final_approval_committee=0):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    committee_name = (committee_name or "").strip()
    if not committee_name:
        frappe.throw(_("Enter a committee name."))
    if frappe.db.exists("Committee", committee_name):
        frappe.throw(_("Committee {0} already exists.").format(committee_name))

    doc = frappe.new_doc("Committee")
    doc.committee_name = committee_name
    doc.minimum_no_of_members_needed_to_open = int(minimum_no_of_members_needed_to_open or 2)
    doc.opening_minutes = 1
    doc.committee_register = 1
    doc.evaluation_minutes = 1
    if frappe.db.has_column("Committee", "is_technical_bid_final_approval_committee"):
        doc.is_technical_bid_final_approval_committee = int(is_technical_bid_final_approval_committee or 0)
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"committee": doc.name}


@frappe.whitelist()
def get_committee_setup(committee):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))

    doc = frappe.get_doc("Committee", committee)
    return {
        "committee": doc.name,
        "minimum_no_of_members_needed_to_open": doc.minimum_no_of_members_needed_to_open,
        "is_technical_bid_final_approval_committee": int(getattr(doc, "is_technical_bid_final_approval_committee", 0) or 0),
        "members": [
            {"user_signature": row.user_id, "user": row.user_id, "full_name": row.full_name, "signature": row.signature}
            for row in (doc.get("committee_members") or [])
        ],
    }


@frappe.whitelist()
def add_committee_member(committee, user):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))
    if not user or not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("Select a valid enabled User."))

    user_signature = _ensure_user_signature(user)
    doc = frappe.get_doc("Committee", committee)
    if any(row.user_id == user_signature for row in (doc.get("committee_members") or [])):
        return get_committee_setup(committee)

    doc.append("committee_members", {"user_id": user_signature})
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_committee_setup(committee)


@frappe.whitelist()
def remove_committee_member(committee, user_signature):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))

    doc = frappe.get_doc("Committee", committee)
    doc.set("committee_members", [row for row in (doc.get("committee_members") or []) if row.user_id != user_signature])
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_committee_setup(committee)


@frappe.whitelist()
def update_committee_flags(committee, is_technical_bid_final_approval_committee=0):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))
    if not frappe.db.has_column("Committee", "is_technical_bid_final_approval_committee"):
        frappe.throw(_("Technical final approval committee field has not been installed. Run migrations first."))

    frappe.db.set_value(
        "Committee",
        committee,
        "is_technical_bid_final_approval_committee",
        int(is_technical_bid_final_approval_committee or 0),
    )
    frappe.db.commit()
    return get_committee_setup(committee)


@frappe.whitelist()
def get_supplier_portal_setup(supplier):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    doc = frappe.get_doc("Supplier", supplier)
    return {
        "supplier": doc.name,
        "supplier_name": doc.supplier_name,
        "portal_users": [{"user": row.user} for row in (doc.get("portal_users") or []) if row.user],
    }


@frappe.whitelist()
def add_supplier_portal_user(supplier, user=None, email=None, full_name=None):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    user = user or _create_supplier_portal_user(email, full_name)
    if not user or not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("Select or create a valid enabled User."))

    other_suppliers = frappe.db.sql_list(
        """
        SELECT DISTINCT parent
        FROM `tabPortal User`
        WHERE parenttype = 'Supplier'
          AND user = %s
          AND parent != %s
        ORDER BY parent
        """,
        (user, supplier),
    )
    if other_suppliers:
        frappe.throw(_("Portal user {0} is already linked to Supplier(s): {1}").format(frappe.bold(user), ", ".join(other_suppliers)))

    doc = frappe.get_doc("Supplier", supplier)
    if not any(row.user == user for row in (doc.get("portal_users") or [])):
        doc.append("portal_users", {"user": user})
        doc.save(ignore_permissions=True)
        _ensure_user_role(user, "Supplier")
        frappe.db.commit()
    return get_supplier_portal_setup(supplier)


@frappe.whitelist()
def remove_supplier_portal_user(supplier, user):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    doc = frappe.get_doc("Supplier", supplier)
    doc.set("portal_users", [row for row in (doc.get("portal_users") or []) if row.user != user])
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_supplier_portal_setup(supplier)



REQUIREMENT_FIELDS = [
    "name",
    "requirement_id",
    "requirement_title",
    "implementation_status",
    "coverage_status",
    "scope_status",
    "priority",
    "phase",
    "module_area",
    "source_document",
    "step_no",
    "process_step",
    "process_owner",
    "erp_classification",
    "current_method",
    "target_solution",
    "business_requirement",
    "acceptance_criteria",
    "comments_questions",
    "implementation_notes",
    "decision_notes",
    "related_doctype",
    "related_feature",
    "creation",
    "modified",
]

REQUIREMENT_FILTER_FIELDS = (
    "implementation_status",
    "coverage_status",
    "scope_status",
    "phase",
    "module_area",
    "priority",
    "erp_classification",
)


@frappe.whitelist()
def get_vendor_requirements(filters=None, search=None, limit=500):
    if not _can_view_area("requirements") or not frappe.has_permission("Vendor Requirement", "read"):
        frappe.throw(_("You do not have permission to view C&P requirements."), frappe.PermissionError)

    limit = max(min(int(limit or 500), 1000), 1)
    filter_list = _vendor_requirement_filter_list(filters)
    or_filters = _vendor_requirement_search_filters(search)
    rows = frappe.get_list(
        "Vendor Requirement",
        filters=filter_list,
        or_filters=or_filters,
        fields=REQUIREMENT_FIELDS,
        order_by="step_no asc, requirement_id asc",
        limit_page_length=limit,
    )
    all_rows = frappe.get_list(
        "Vendor Requirement",
        filters=filter_list,
        or_filters=or_filters,
        fields=["name", "implementation_status", "coverage_status", "scope_status", "phase", "module_area"],
        limit_page_length=0,
    )
    return {
        "rows": rows,
        "summary": _vendor_requirement_summary(all_rows),
        "options": _vendor_requirement_options(),
        "can_write": bool(_can_manage_view("requirements") and frappe.has_permission("Vendor Requirement", "write")),
        "can_create": bool(_can_manage_view("requirements") and frappe.has_permission("Vendor Requirement", "create")),
        "search": search or "",
        "limit": limit,
    }


@frappe.whitelist()
def get_vendor_requirement_detail(name):
    if not _can_view_area("requirements") or not frappe.has_permission("Vendor Requirement", "read", name):
        frappe.throw(_("You do not have permission to view this requirement."), frappe.PermissionError)
    if not name or not frappe.db.exists("Vendor Requirement", name):
        frappe.throw(_("Select a valid Vendor Requirement."))
    return frappe.get_doc("Vendor Requirement", name).as_dict()


@frappe.whitelist()
def update_vendor_requirement(name, implementation_status=None, coverage_status=None, scope_status=None, decision_notes=None, implementation_notes=None):
    if not _can_manage_view("requirements"):
        frappe.throw(_("You do not have permission to update C&P requirements."), frappe.PermissionError)
    if not name or not frappe.db.exists("Vendor Requirement", name):
        frappe.throw(_("Select a valid Vendor Requirement."))

    doc = frappe.get_doc("Vendor Requirement", name)
    doc.check_permission("write")
    updates = {
        "implementation_status": implementation_status,
        "coverage_status": coverage_status,
        "scope_status": scope_status,
        "decision_notes": decision_notes,
        "implementation_notes": implementation_notes,
    }
    for fieldname, value in updates.items():
        if value is None:
            continue
        if fieldname in {"implementation_status", "coverage_status", "scope_status"}:
            _validate_select_option("Vendor Requirement", fieldname, value)
        doc.set(fieldname, value)
    doc.save()
    frappe.db.commit()
    return {"ok": True, "row": {field: doc.get(field) for field in REQUIREMENT_FIELDS}}


@frappe.whitelist()
def sync_vendor_requirements_from_source():
    if not _can_manage_view("requirements"):
        frappe.throw(_("You do not have permission to sync C&P requirements."), frappe.PermissionError)
    if not frappe.has_permission("Vendor Requirement", "create") and not frappe.has_permission("Vendor Requirement", "write"):
        frappe.throw(_("You do not have permission to update Vendor Requirement records."), frappe.PermissionError)
    from vendor_app.patches.sync_vendor_requirements import sync_vendor_requirements

    return sync_vendor_requirements()


def _normalize_docs_vendor_path(path):
    clean = (path or "").strip().replace("\\", "/")
    clean = clean.lstrip("/")
    clean = os.path.normpath(clean).replace("\\", "/")
    if clean.startswith("../") or clean == "..":
        frappe.throw(_("Invalid documentation path."), frappe.PermissionError)
    return clean


def _read_docs_vendor_file(path):
    relative = _normalize_docs_vendor_path(path)
    if not relative.startswith("docs-vendor/"):
        frappe.throw(_("Only docs-vendor files can be opened."), frappe.PermissionError)
    absolute = os.path.abspath(os.path.join(frappe.get_app_path("vendor_app"), relative))
    docs_root = os.path.abspath(os.path.join(frappe.get_app_path("vendor_app"), "docs-vendor"))
    if not absolute.startswith(docs_root + os.sep):
        frappe.throw(_("The requested documentation file is outside docs-vendor."), frappe.PermissionError)
    if not os.path.isfile(absolute):
        frappe.throw(_("Documentation file not found: {0}").format(relative))
    return relative, absolute


def _read_docs_vendor_markdown(path):
    _, absolute = _read_docs_vendor_file(path)
    with open(absolute, "r", encoding="utf-8") as handle:
        return handle.read()


def _docs_vendor_relative(path):
    return os.path.relpath(path, frappe.get_app_path("vendor_app")).replace("\\", "/")


def _enrich_docs_vendor_markdown_html(html):
    return html or ""


def _docs_vendor_heading(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if line.startswith("# "):
                    return re.sub(r"^#\s+", "", line).strip()
    except OSError:
        return os.path.basename(path).replace(".md", "")
    return os.path.basename(path).replace(".md", "")


def _docs_vendor_build_log_meta(path):
    meta = {
        "title": _docs_vendor_heading(path),
        "story": "",
        "epic": "",
        "status": "",
        "date": "",
    }
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line:
                    continue
                lower = line.lower()
                if lower.startswith("- story:"):
                    meta["story"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
                elif lower.startswith("- epic:"):
                    meta["epic"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
                elif lower.startswith("- status:"):
                    meta["status"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
                elif lower.startswith("- date:"):
                    meta["date"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
    except OSError:
        pass
    if not meta["date"]:
        match = re.match(r"^(\d{4}-\d{2}-\d{2})-", os.path.basename(path))
        if match:
            meta["date"] = match.group(1)
    return meta


def _docs_vendor_story_meta(path):
    meta = {
        "title": _docs_vendor_heading(path),
        "story": "",
        "epic": "",
        "state": "",
    }
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line:
                    continue
                lower = line.lower()
                if lower.startswith("- story id:"):
                    meta["story"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
                elif lower.startswith("- epic:"):
                    meta["epic"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
                elif lower.startswith("- state:"):
                    meta["state"] = re.sub(r"[`]", "", line.split(":", 1)[1]).strip()
    except OSError:
        pass
    return meta


def _can_edit_requirement_docs(permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    permission = permissions.get("requirements") or {}
    return bool(permission.get("allow_edit") or permission.get("allow_manage"))


@frappe.whitelist()
def get_vendor_docs_markdown(path):
    if not _can_view_area("requirements"):
        frappe.throw(_("You do not have permission to view development documentation."), frappe.PermissionError)
    content = _read_docs_vendor_markdown(path)
    from frappe.utils import md_to_html

    normalized_path, absolute = _read_docs_vendor_file(path)
    is_story = normalized_path.startswith("docs-vendor/backlog/stories/")
    story_meta = _docs_vendor_story_meta(absolute) if is_story else {}
    return {
        "path": normalized_path,
        "title": _docs_vendor_heading(absolute),
        "html": _enrich_docs_vendor_markdown_html(md_to_html(content or "") or ""),
        "raw": content,
        "is_story": is_story,
        "story_meta": story_meta,
        "story_state_options": list(STORY_STATES) if is_story else [],
        "can_edit_story_state": bool(is_story and _can_edit_requirement_docs()),
    }


@frappe.whitelist()
def update_vendor_story_state(path, state):
    if not _can_edit_requirement_docs():
        frappe.throw(_("You do not have permission to update story state."), frappe.PermissionError)

    state = (state or "").strip()
    if state not in STORY_STATES:
        frappe.throw(_("Invalid story state: {0}").format(state))

    normalized_path, absolute = _read_docs_vendor_file(path)
    if not normalized_path.startswith("docs-vendor/backlog/stories/"):
        frappe.throw(_("Only story files can be updated through this action."), frappe.PermissionError)

    with open(absolute, "r", encoding="utf-8") as handle:
        content = handle.read()

    pattern = re.compile(r"^(\- State:\s*)(.+)$", re.MULTILINE)
    if not pattern.search(content):
        frappe.throw(_("Story state line was not found in {0}.").format(normalized_path))

    updated = pattern.sub(r"\g<1>{0}".format(state), content, count=1)
    with open(absolute, "w", encoding="utf-8") as handle:
        handle.write(updated)

    return {"path": normalized_path, "state": state}


@frappe.whitelist()
def get_vendor_development_tools():
    if not _can_view_area("requirements"):
        frappe.throw(_("You do not have permission to view development documentation."), frappe.PermissionError)
    app_path = frappe.get_app_path("vendor_app")
    docs_root = os.path.join(app_path, "docs-vendor")
    key_docs = [
        {
            "title": _("Product Requirements Document"),
            "path": "docs-vendor/PRD.md",
            "summary": _("Product scope, operating model, personas, and roadmap baseline for the vendor platform."),
        },
        {
            "title": _("Development Process"),
            "path": "docs-vendor/DEVELOPMENT_PROCESS.md",
            "summary": _("Delivery workflow, branching expectations, build logs, and release rhythm."),
        },
        {
            "title": _("Backlog Overview"),
            "path": "docs-vendor/backlog/README.md",
            "summary": _("Epic roadmap, story structure, and traceability model for vendor-app delivery."),
        },
        {
            "title": _("Build Log Index"),
            "path": "docs-vendor/build-logs/index.md",
            "summary": _("Chronological record of delivered changes, verification notes, and implementation evidence."),
        },
        {
            "title": _("Vendor Docs Overview"),
            "path": "docs-vendor/README.md",
            "summary": _("Entry point to the vendor-app documentation set and governance references."),
        },
    ]
    build_log_paths = [
        path
        for path in sorted(glob.glob(os.path.join(docs_root, "build-logs", "*.md")), reverse=True)
        if os.path.basename(path) not in {"README.md", "TEMPLATE.md", "index.md"}
    ]
    build_logs = []
    for path in build_log_paths:
        meta = _docs_vendor_build_log_meta(path)
        build_logs.append({
            "path": _docs_vendor_relative(path),
            "title": meta["title"],
            "story": meta["story"],
            "epic": meta["epic"],
            "status": meta["status"],
            "date": meta["date"],
        })
    epic_paths = sorted(glob.glob(os.path.join(docs_root, "backlog", "epics", "*.md")))
    story_paths = sorted(glob.glob(os.path.join(docs_root, "backlog", "stories", "*.md")))
    epics = [
        {
            "path": _docs_vendor_relative(path),
            "title": _docs_vendor_heading(path),
        }
        for path in epic_paths
    ]
    stories = []
    for path in story_paths:
        meta = _docs_vendor_story_meta(path)
        stories.append({
            "path": _docs_vendor_relative(path),
            "title": meta["title"],
            "story": meta["story"],
            "epic": meta["epic"],
            "state": meta["state"] or "Proposed",
        })
    story_state_counts = Counter((story.get("state") or "Proposed") for story in stories)
    return {
        "summary": {
            "key_docs": len(key_docs),
            "build_logs": len(build_logs),
            "epics": len(epics),
            "stories": len(stories),
            "stories_done": story_state_counts.get("Done", 0),
            "stories_in_progress": story_state_counts.get("In progress", 0),
            "stories_proposed": story_state_counts.get("Proposed", 0),
        },
        "key_docs": key_docs,
        "recent_build_logs": build_logs[:12],
        "epics": epics,
        "stories": stories,
    }


def _parse_json_dict(value):
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _vendor_requirement_filter_list(filters=None):
    parsed = _parse_json_dict(filters)
    filter_list = []
    for fieldname in REQUIREMENT_FILTER_FIELDS:
        value = parsed.get(fieldname)
        if value:
            filter_list.append(["Vendor Requirement", fieldname, "=", value])
    return filter_list


def _vendor_requirement_search_filters(search=None):
    search = (search or "").strip()
    if not search:
        return None
    term = f"%{search}%"
    return [
        ["Vendor Requirement", "requirement_id", "like", term],
        ["Vendor Requirement", "requirement_title", "like", term],
        ["Vendor Requirement", "module_area", "like", term],
        ["Vendor Requirement", "business_requirement", "like", term],
        ["Vendor Requirement", "comments_questions", "like", term],
    ]


def _vendor_requirement_summary(rows):
    rows = rows or []
    return {
        "total": len(rows),
        "by_implementation_status": dict(Counter(row.get("implementation_status") or "Not Set" for row in rows)),
        "by_coverage_status": dict(Counter(row.get("coverage_status") or "Not Set" for row in rows)),
        "by_scope_status": dict(Counter(row.get("scope_status") or "Not Set" for row in rows)),
        "by_phase": dict(Counter(row.get("phase") or "Not Set" for row in rows)),
        "by_module_area": dict(Counter(row.get("module_area") or "Not Set" for row in rows)),
    }


def _vendor_requirement_options():
    meta = frappe.get_meta("Vendor Requirement")
    options = {}
    for fieldname in REQUIREMENT_FILTER_FIELDS:
        df = meta.get_field(fieldname)
        if df and df.fieldtype == "Select":
            options[fieldname] = [item.strip() for item in (df.options or "").split("\n") if item.strip()]
        else:
            options[fieldname] = frappe.db.sql_list(
                f"""
                SELECT DISTINCT `{fieldname}`
                FROM `tabVendor Requirement`
                WHERE IFNULL(`{fieldname}`, '') != ''
                ORDER BY `{fieldname}`
                """
            )
    return options


def _validate_select_option(doctype, fieldname, value):
    df = frappe.get_meta(doctype).get_field(fieldname)
    valid = [item.strip() for item in (df.options or "").split("\n") if item.strip()]
    if value and value not in valid:
        frappe.throw(_("{0} is not a valid value for {1}.").format(frappe.bold(value), frappe.bold(df.label or fieldname)))


def _ensure_user_signature(user):
    if frappe.db.exists("User Signature", user):
        return user

    signature = frappe.new_doc("User Signature")
    signature.user = user
    signature.insert(ignore_permissions=True)
    return signature.name


def _create_supplier_portal_user(email, full_name=None):
    email = (email or "").strip().lower()
    if not email:
        frappe.throw(_("Enter an email address or select an existing User."))
    validate_email_address(email, True)
    if frappe.db.exists("User", email):
        return email

    full_name = (full_name or email.split("@", 1)[0]).strip()
    first_name = full_name.split(" ", 1)[0] or email
    user_doc = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": first_name,
            "full_name": full_name,
            "enabled": 1,
            "user_type": "Website User",
            "send_welcome_email": 1,
        }
    )
    user_doc.insert(ignore_permissions=True)
    _ensure_user_role(user_doc.name, "Supplier")
    return user_doc.name


def _ensure_user_role(user, role):
    user_doc = frappe.get_doc("User", user)
    if role not in {row.role for row in (user_doc.get("roles") or [])}:
        user_doc.append("roles", {"role": role})
        user_doc.save(ignore_permissions=True)


def _get_requester_profile(user):
    profile = {
        "user": user,
        "label": user,
        "email": user,
        "department": None,
    }
    if not user:
        return profile

    user_row = frappe.db.get_value("User", user, ["full_name", "email"], as_dict=True) or {}
    profile["label"] = user_row.get("full_name") or user
    profile["email"] = user_row.get("email") or user

    if frappe.db.exists("DocType", "Employee") and frappe.db.has_column("Employee", "user_id"):
        employee_fields = ["name", "employee_name"]
        if frappe.db.has_column("Employee", "department"):
            employee_fields.append("department")
        employee = frappe.db.get_value("Employee", {"user_id": user}, employee_fields, as_dict=True) or {}
        if employee.get("employee_name"):
            profile["label"] = employee.employee_name
        if employee.get("department"):
            profile["department"] = employee.department

    return profile


def _can_manage_setup(permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    return any(
        permission.get("can_view") and permission.get("allow_manage")
        for permission in permissions.values()
    )


def _can_manage_view(view_key, permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    permission = permissions.get(view_key) or {}
    return bool(permission.get("can_view") and permission.get("allow_manage"))


def _can_switch_user(permissions=None):
    if _is_admin():
        return True
    if not _vendor_setting_enabled("enable_console_user_switching", True):
        return False
    roles = set(frappe.get_roles())
    if {"C&P Switcher", "Vendor User Switcher"}.intersection(roles):
        return True
    permissions = permissions or _get_view_permissions()
    return any(
        permission.get("can_view") and permission.get("allow_switch_user")
        for permission in permissions.values()
    )


def _can_create_rfq(permissions=None):
    permissions = permissions or _get_view_permissions()
    rfq_permission = permissions.get("rfqs", {})
    return bool(rfq_permission.get("can_view") and rfq_permission.get("allow_create") and frappe.has_permission("Request for Quotation", "create"))


def _can_create_requisition(permissions=None):
    permissions = permissions or _get_view_permissions()
    requisition_permission = permissions.get("requisitions", {})
    return bool(requisition_permission.get("can_view") and requisition_permission.get("allow_create") and frappe.has_permission("Material Request", "create"))


def _can_approve_requisition(permissions=None):
    permissions = permissions or _get_view_permissions()
    requisition_permission = permissions.get("requisitions", {})
    return bool(requisition_permission.get("can_view") and requisition_permission.get("allow_manage"))


def _can_approve_vendor_registration(permissions=None):
    permissions = permissions or _get_view_permissions()
    registration_permission = permissions.get("vendor-registrations", {})
    return bool(registration_permission.get("can_view") and registration_permission.get("allow_manage"))


def _can_create_purchase_order(permissions=None):
    permissions = permissions or _get_view_permissions()
    purchase_order_permission = permissions.get("purchase-orders", {})
    return bool(purchase_order_permission.get("can_view") and purchase_order_permission.get("allow_create") and frappe.has_permission("Purchase Order", "create"))


def _can_view_area(view_key, permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    permission = permissions.get(view_key) or {}
    return bool(permission.get("can_view"))


def _has_console_access():
    if _is_admin():
        return True
    if not _vendor_setting_enabled("enable_console_permissions", True):
        roles = set(frappe.get_roles())
        return bool(_console_access_roles().intersection(roles))
    return any(permission.get("can_view") for permission in _get_view_permissions().values())


def _has_any_role(roles):
    return bool(set(roles or []).intersection(set(frappe.get_roles())))


def _is_admin():
    return frappe.session.user == "Administrator" or bool(ADMIN_ROLES.intersection(set(frappe.get_roles())))


def _vendor_setting_enabled(fieldname, default=True):
    if not frappe.db.exists("DocType", "Vendor Settings"):
        return default
    try:
        if not frappe.get_meta("Vendor Settings").has_field(fieldname):
            return default
    except Exception:
        return default
    value = frappe.db.get_single_value("Vendor Settings", fieldname)
    if value is None:
        return default
    return bool(cint(value))


def _get_view_permissions():
    roles = set(frappe.get_roles())
    if _is_admin():
        return {row["view_key"]: _permission_payload(row, True) for row in _get_console_permission_rows()}
    if not _vendor_setting_enabled("enable_console_permissions", True):
        return {row["view_key"]: _permission_payload(row, bool(_split_roles(row.get("allowed_roles")).intersection(roles))) for row in _get_console_permission_rows()}
    return {
        row["view_key"]: _permission_payload(row, bool(_split_roles(row.get("allowed_roles")).intersection(roles)) and not cint(row.get("hidden")))
        for row in _get_console_permission_rows()
    }


def _permission_payload(row, can_view):
    roles = set(frappe.get_roles())
    return {
        "label": row.get("label"),
        "can_view": bool(can_view),
        "hidden": bool(cint(row.get("hidden"))),
        "allow_create": _action_allowed(row, "create_roles", "allow_create", roles),
        "allow_edit": _action_allowed(row, "edit_roles", None, roles),
        "allow_manage": _action_allowed(row, "manage_roles", "allow_manage", roles),
        "allow_switch_user": _action_allowed(row, "switch_user_roles", "allow_switch_user", roles),
        "allow_open_bid": _action_allowed(row, "open_bid_roles", "allow_open_bid", roles),
    }


def _action_allowed(row, role_field, legacy_flag, roles):
    configured_roles = _split_roles(row.get(role_field))
    if configured_roles:
        return bool(configured_roles.intersection(roles))
    return bool(legacy_flag and cint(row.get(legacy_flag)))


def _get_console_permission_rows():
    rows = []
    if frappe.db.exists("DocType", "Vendor Settings"):
        try:
            if frappe.get_meta("Vendor Settings").has_field("console_permissions"):
                settings = frappe.get_single("Vendor Settings")
                rows = [row.as_dict() for row in (settings.get("console_permissions") or []) if row.view_key]
        except Exception:
            rows = []
    by_key = {row.get("view_key"): row for row in rows if row.get("view_key")}
    for default in DEFAULT_CONSOLE_PERMISSIONS:
        current = by_key.get(default["view_key"])
        if not current:
            by_key[default["view_key"]] = default.copy()
            continue
        for fieldname, value in default.items():
            if not current.get(fieldname):
                current[fieldname] = value
    return [by_key[row["view_key"]] for row in DEFAULT_CONSOLE_PERMISSIONS if row["view_key"] in by_key]


def _split_roles(value):
    if not value:
        return set()
    return {role.strip() for role in str(value).replace("\n", ",").split(",") if role.strip()}


def _console_access_roles():
    roles = {"System Manager", "Purchase Manager", "Purchase User", "Ingentia User Switcher"}
    roles.update(VENDOR_CONSOLE_ROLES)
    for row in _get_console_permission_rows():
        roles.update(_split_roles(row.get("allowed_roles")))
    return roles


def _get_recent_rfqs(company=None):
    return _get_rfqs_rows(company=company, limit=20)


def _get_rfqs_payload(company=None, search=None, limit_start=0, limit=50, summary_filter=None):
    rows = _get_rfqs_rows(company=company)
    if search:
        rows = [row for row in rows if _rfq_matches_search(row, search)]
    summary_counts = _get_rfq_summary_counts(rows)
    filtered_rows = _filter_rfqs_by_summary(rows, summary_filter)
    page = filtered_rows[limit_start : limit_start + limit + 1]
    has_more = len(page) > limit
    page = page[:limit]
    return {
        "rows": page,
        "limit": limit,
        "limit_start": limit_start,
        "next_start": limit_start + len(page),
        "has_more": has_more,
        "search": search or "",
        "summary_filter": summary_filter or "all",
        "summary_counts": summary_counts,
        "total_count": len(rows),
        "filtered_count": len(filtered_rows),
    }


def _get_rfqs_rows(company=None, limit=None):
    fields = ["name", "company", "status", "docstatus", "closing_date", "closing_time", "committee", "modified"]
    if frappe.db.has_column("Request for Quotation", "rfq_title"):
        fields.append("rfq_title")
    elif frappe.db.has_column("Request for Quotation", "title"):
        fields.append("title")

    filters = {}
    if company and frappe.db.has_column("Request for Quotation", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Request for Quotation",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=limit,
    )
    rows = [row for row in rows if frappe.has_permission("Request for Quotation", "read", row.name)]
    return _enrich_rfq_rows(rows)


def _enrich_rfq_rows(rows):
    if not rows:
        return []
    status_map = _get_bid_statuses([row.name for row in rows])
    supplier_counts = _get_supplier_counts([row.name for row in rows])
    opening_task_map = _get_current_user_rfq_opening_task_map([row.name for row in rows])
    try:
        evaluation_map = _get_technical_evaluations_by_rfq([row.name for row in rows])
    except Exception:
        frappe.log_error(frappe.get_traceback(), "CP Console technical evaluation summary failed")
        evaluation_map = {}

    for row in rows:
        status = status_map.get(row.name) or {}
        evaluation = evaluation_map.get(row.name) or {}
        row["title"] = row.get("rfq_title") or row.get("title") or row.name
        row["bid_status_label"] = status.get("label") or row.get("status") or _("Unknown")
        row["bid_status_color"] = status.get("color") or "gray"
        row["supplier_count"] = supplier_counts.get(row.name, 0)
        row["my_opening_todo"] = (opening_task_map.get(row.name) or {}).get("todo_name")
        row["my_opening_stage"] = (opening_task_map.get(row.name) or {}).get("opening_stage")
        row["my_technical_evaluation"] = evaluation.get("my_evaluation")
        row["my_final_approval_evaluation"] = evaluation.get("my_final_approval_evaluation")
        row["can_send_technical_final_approval"] = evaluation.get("can_send_final_approval") or 0
        row["can_open_commercial_bid"] = evaluation.get("can_open_commercial_bid") or 0
        row["technical_evaluator_names"] = evaluation.get("evaluator_names") or []
        row["technical_evaluation_count"] = evaluation.get("count") or 0
        row["technical_evaluation_states"] = evaluation.get("states") or []
        if "Pending Final Approval" in row["technical_evaluation_states"]:
            row["bid_status_label"] = _("Technical Final Approval Pending")
            row["bid_status_color"] = "orange"
        elif row["bid_status_label"].startswith("Commercial Opened") and row["technical_evaluation_states"] and row["technical_evaluation_states"] != ["Approved"]:
            row["bid_status_label"] = _("Technical Final Approval Pending")
            row["bid_status_color"] = "orange"
        elif row["bid_status_label"].startswith("Technical Opened") and row["technical_evaluation_states"] == ["Approved"]:
            row["bid_status_label"] = _("{0} • Evaluation Approved").format(row["bid_status_label"])
            row["bid_status_color"] = "green"
    return rows


def _rfq_matches_search(row, search):
    needle = (search or "").strip().lower()
    if not needle:
        return True
    haystack = " ".join(str(value or "").lower() for value in row.values())
    return needle in haystack


def _rfq_has_evaluation_approved(row):
    states = row.get("technical_evaluation_states") or []
    return len(states) == 1 and states[0] == "Approved"


def _filter_rfqs_by_summary(rows, summary_filter=None):
    summary_filter = (summary_filter or "all").strip()
    if summary_filter == "awaiting_quotes":
        return [row for row in rows if (row.get("bid_status_label") or "").startswith("Awaiting Quotes")]
    if summary_filter == "technical_opened":
        return [row for row in rows if (row.get("bid_status_label") or "").startswith("Technical Opened")]
    if summary_filter == "evaluation_approved":
        return [row for row in rows if _rfq_has_evaluation_approved(row)]
    if summary_filter == "commercial_opened":
        return [row for row in rows if (row.get("bid_status_label") or "").startswith("Commercial Opened")]
    if summary_filter == "approval_pending":
        return [row for row in rows if "Pending Final Approval" in (row.get("technical_evaluation_states") or [])]
    return rows


def _get_rfq_summary_counts(rows):
    return {
        "all": len(rows),
        "awaiting_quotes": len([row for row in rows if (row.get("bid_status_label") or "").startswith("Awaiting Quotes")]),
        "technical_opened": len([row for row in rows if (row.get("bid_status_label") or "").startswith("Technical Opened")]),
        "evaluation_approved": len([row for row in rows if _rfq_has_evaluation_approved(row)]),
        "commercial_opened": len([row for row in rows if (row.get("bid_status_label") or "").startswith("Commercial Opened")]),
        "approval_pending": len([row for row in rows if "Pending Final Approval" in (row.get("technical_evaluation_states") or [])]),
    }



def _get_recent_requisitions(company=None):
    fields = ["name", "status", "docstatus", "company", "transaction_date", "schedule_date", "material_request_type", "owner", "modified"]
    if frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
        fields.extend(["custom_requisition_approval_state", "custom_requisition_approved_by", "custom_requisition_approved_on", "custom_requisition_return_reason"])
    if frappe.db.has_column("Material Request", "amended_from"):
        fields.append("amended_from")
    filters = {}
    if company and frappe.db.has_column("Material Request", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Material Request",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=30,
    )
    rows = [row for row in rows if frappe.has_permission("Material Request", "read", row.name)]
    rows = [
        row
        for row in rows
        if not (
            row.get("docstatus") == 2
            and frappe.db.exists("Material Request", {"amended_from": row.name})
        )
    ]
    for row in rows:
        row["title"] = row.name
        row["approval_state"] = _effective_requisition_state(row)
        row["approval_color"] = _requisition_approval_color(row.get("approval_state"))
        row["status_color"] = _document_status_color(row.get("status"), row.get("docstatus"))
    return rows


def _rfq_generation_response(rfq, preview=False):
    return {
        "name": None if preview else rfq.name,
        "preview": bool(preview),
        "requires_completion": not bool(preview),
        "items": [
            {
                "item_code": row.item_code,
                "qty": row.qty,
                "uom": row.uom,
                "material_request": row.material_request,
                "material_request_item": row.material_request_item,
            }
            for row in rfq.get("items")
        ],
    }


def _insert_incomplete_rfq_draft(rfq):
    """Save mapped RFQs as editable drafts; buyers complete required bid fields before submit."""
    rfq.flags.ignore_mandatory = True
    rfq.insert(ignore_mandatory=True)


def _enrich_requisition_item_rows(rows):
    rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows])
    submitted_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows], docstatus=1)
    draft_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows], docstatus=0)
    po_qty = _get_po_qty_by_mr_item([row.name for row in rows])
    request_statuses = _get_material_request_sourcing_statuses([row.material_request for row in rows])
    enriched = []
    for row in rows:
        requested_qty = row.qty or 0
        row_rfq_qty = rfq_qty.get(row.name, 0)
        row_submitted_rfq_qty = submitted_rfq_qty.get(row.name, 0)
        row_draft_rfq_qty = draft_rfq_qty.get(row.name, 0)
        row_po_qty = po_qty.get(row.name, 0)
        remaining_qty = max(requested_qty - max(row_rfq_qty, row_po_qty, row.ordered_qty or 0), 0)
        row.update(
            {
                "approval_state": _effective_requisition_state(row),
                "rfq_qty": row_rfq_qty,
                "submitted_rfq_qty": row_submitted_rfq_qty,
                "draft_rfq_qty": row_draft_rfq_qty,
                "po_qty": row_po_qty,
                "ordered_qty": row.ordered_qty or 0,
                "received_qty": row.received_qty or 0,
                "remaining_qty": remaining_qty,
                "sourcing_status": _requisition_item_sourcing_status(
                    requested_qty,
                    row_submitted_rfq_qty,
                    row_draft_rfq_qty,
                    row_rfq_qty,
                    row_po_qty,
                    row.ordered_qty or 0,
                ),
                "requisition_sourcing_status": request_statuses.get(row.material_request),
            }
        )
        enriched.append(row)
    return enriched


def _make_rfq_from_requisition_items(item_names):
    item_names = list(dict.fromkeys(item_names))
    rows = frappe.get_all(
        "Material Request Item",
        filters={"name": ["in", item_names]},
        fields=["name", "parent"],
        order_by="parent asc, idx asc",
    )
    if not rows:
        frappe.throw(_("Selected requisition items were not found."))

    selected = {row.name for row in rows}
    by_mr = {}
    for row in rows:
        by_mr.setdefault(row.parent, []).append(row.name)

    rfq = None
    for mr_name, selected_items in by_mr.items():
        mr = frappe.get_doc("Material Request", mr_name)
        mr.check_permission("read")
        if mr.docstatus != 1 or mr.material_request_type != "Purchase":
            continue
        mapped = make_request_for_quotation(mr_name)
        filtered_items = [row for row in mapped.get("items") if row.material_request_item in selected]
        if not filtered_items:
            continue
        if rfq is None:
            rfq = mapped
            rfq.set("items", filtered_items)
        else:
            for row in filtered_items:
                rfq.append("items", _rfq_item_payload(row))

    if rfq is None:
        frappe.throw(_("No remaining selected requisition items are available for RFQ."))
    consolidate_rfq_items(rfq)
    return rfq


def _rfq_item_payload(row):
    fields = [
        "item_code",
        "item_name",
        "schedule_date",
        "description",
        "item_group",
        "qty",
        "stock_uom",
        "uom",
        "conversion_factor",
        "stock_qty",
        "warehouse",
        "material_request",
        "material_request_item",
        "project_name",
        "page_break",
    ]
    return {field: row.get(field) for field in fields if row.get(field) is not None}


def _get_rfq_qty_by_mr_item(material_request_items, docstatus=None):
    return get_rfq_qty_by_mr_item(material_request_items, docstatus=docstatus)


def _get_po_qty_by_mr_item(material_request_items):
    material_request_items = [item for item in material_request_items if item]
    if not material_request_items:
        return {}
    rows = frappe.db.sql(
        """
        SELECT poi.material_request_item, sum(coalesce(poi.qty, 0)) as qty
        FROM `tabPurchase Order Item` poi
        INNER JOIN `tabPurchase Order` po ON po.name = poi.parent
        WHERE poi.material_request_item in %(items)s
            AND po.docstatus < 2
            AND coalesce(po.status, '') != 'Cancelled'
        GROUP BY poi.material_request_item
        """,
        {"items": tuple(material_request_items)},
        as_dict=True,
    )
    return {row.material_request_item: row.qty or 0 for row in rows}


def _get_material_request_sourcing_statuses(material_requests):
    material_requests = list(dict.fromkeys([item for item in material_requests if item]))
    if not material_requests:
        return {}

    rows = frappe.get_all(
        "Material Request Item",
        filters={"parent": ["in", material_requests]},
        fields=["name", "parent", "qty", "ordered_qty"],
    )
    if not rows:
        return {}

    rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows])
    submitted_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows], docstatus=1)
    draft_rfq_qty = _get_rfq_qty_by_mr_item([row.name for row in rows], docstatus=0)
    po_qty = _get_po_qty_by_mr_item([row.name for row in rows])
    totals = {}
    for row in rows:
        requested_qty = row.qty or 0
        sourced_qty = max(rfq_qty.get(row.name, 0), po_qty.get(row.name, 0), row.ordered_qty or 0)
        status = _requisition_item_sourcing_status(
            requested_qty,
            submitted_rfq_qty.get(row.name, 0),
            draft_rfq_qty.get(row.name, 0),
            rfq_qty.get(row.name, 0),
            po_qty.get(row.name, 0),
            row.ordered_qty or 0,
        )
        bucket = totals.setdefault(row.parent, {"requested": 0, "remaining": 0, "statuses": []})
        bucket["requested"] += requested_qty
        bucket["remaining"] += max(requested_qty - sourced_qty, 0)
        bucket["statuses"].append(status)

    return {
        material_request: _requisition_overall_sourcing_status(values["requested"], values["remaining"], values["statuses"])
        for material_request, values in totals.items()
    }


def _requisition_item_sourcing_status(requested_qty, submitted_rfq_qty, draft_rfq_qty, total_rfq_qty, po_qty, ordered_qty):
    sourced_qty = max(submitted_rfq_qty or 0, po_qty or 0, ordered_qty or 0)
    reserved_qty = max(total_rfq_qty or 0, po_qty or 0, ordered_qty or 0)
    if not sourced_qty:
        if draft_rfq_qty:
            return "Draft RFQ" if reserved_qty >= (requested_qty or 0) else "Partly Draft RFQ"
        return "Open Balance"
    if sourced_qty >= (requested_qty or 0):
        return "Fully Sourced"
    if draft_rfq_qty:
        return "Partly Draft RFQ"
    return "Partially Sourced"


def _requisition_overall_sourcing_status(requested_qty, remaining_qty, item_statuses=None):
    if not requested_qty:
        return "No Items"
    item_statuses = item_statuses or []
    if item_statuses and all(status == "Draft RFQ" for status in item_statuses):
        return "Draft RFQ"
    if remaining_qty <= 0:
        if item_statuses and any(status in {"Draft RFQ", "Partly Draft RFQ"} for status in item_statuses):
            return "Partly Draft RFQ"
        return "Fully Sourced"
    if remaining_qty < requested_qty:
        if item_statuses and any(status in {"Draft RFQ", "Partly Draft RFQ"} for status in item_statuses):
            return "Partly Draft RFQ"
        return "Partly Sourced"
    return "Not Sourced"


def _get_recent_vendor_registrations(limit=100):
    if not frappe.db.exists("DocType", "Vendor Registration") or not _can_view_area("vendor-registrations"):
        return []
    rows = frappe.get_all(
        "Vendor Registration",
        fields=[
            "name",
            "company_name",
            "primary_contact_name",
            "email",
            "phone",
            "business_category",
            "status",
            "supplier",
            "portal_user",
            "reviewed_by",
            "reviewed_on",
            "modified",
            "creation",
        ],
        order_by="modified desc",
        limit_page_length=limit,
    )
    requirement_map = _get_vendor_registration_requirement_summary([row.name for row in rows])
    for row in rows:
        summary = requirement_map.get(row.name, {})
        row["required_count"] = summary.get("required_count", 0)
        row["accepted_count"] = summary.get("accepted_count", 0)
        row["waived_count"] = summary.get("waived_count", 0)
        row["pending_required_count"] = summary.get("pending_required_count", 0)
        row["attached_count"] = summary.get("attached_count", 0)
        row["status_color"] = _vendor_registration_status_color(row.status)
    return rows


def _get_vendor_registration_requirement_summary(names):
    if not names:
        return {}
    rows = frappe.get_all(
        "Vendor Registration Requirement",
        filters={"parent": ["in", names]},
        fields=["parent", "is_required", "attachment", "review_status"],
    )
    summary = {}
    for row in rows:
        item = summary.setdefault(row.parent, {"required_count": 0, "accepted_count": 0, "waived_count": 0, "pending_required_count": 0, "attached_count": 0})
        if row.is_required:
            item["required_count"] += 1
            if row.review_status not in ("Accepted", "Waived"):
                item["pending_required_count"] += 1
        if row.review_status == "Accepted":
            item["accepted_count"] += 1
        if row.review_status == "Waived":
            item["waived_count"] += 1
        if row.attachment:
            item["attached_count"] += 1
    return summary


def _vendor_registration_detail(doc):
    payload = doc.as_dict()
    payload["status_color"] = _vendor_registration_status_color(doc.status)
    payload["requirements"] = [row.as_dict() for row in (doc.get("requirements") or [])]
    payload["can_approve"] = _can_approve_vendor_registration()
    return payload


def _vendor_registration_status_color(status):
    return {
        "Approved": "green",
        "Pending Review": "orange",
        "Rejected": "red",
        "Draft": "gray",
    }.get(status or "", "gray")


def _get_recent_supplier_quotations(company=None):
    fields = ["name", "supplier", "company", "status", "valid_till", "docstatus", "grand_total", "currency", "modified"]
    if frappe.db.has_column("Supplier Quotation", "submission_status"):
        fields.append("submission_status")

    filters = {}
    if company and frappe.db.has_column("Supplier Quotation", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Supplier Quotation",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=20,
    )
    rows = [row for row in rows if frappe.has_permission("Supplier Quotation", "read", row.name)]
    rfq_map = _get_supplier_quotation_rfq_map([row.name for row in rows])
    evaluation_map = _get_technical_evaluations_by_rfq([rfq for rfq in set(rfq_map.values()) if rfq])
    for row in rows:
        rfq_name = rfq_map.get(row.name)
        evaluation = evaluation_map.get(rfq_name) or {}
        row["request_for_quotation"] = rfq_name
        row["can_show_commercial_bid"] = 1 if not rfq_name else int(evaluation.get("can_open_commercial_bid") or 0)
        row["status_color"] = _quotation_status_color(row.get("submission_status") or row.get("status"))
    return rows


def _get_recent_purchase_orders(company=None):
    fields = [
        "name",
        "supplier",
        "company",
        "status",
        "docstatus",
        "transaction_date",
        "schedule_date",
        "grand_total",
        "currency",
        "per_received",
        "per_billed",
        "modified",
    ]
    filters = {}
    if company and frappe.db.has_column("Purchase Order", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Purchase Order",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=30,
    )
    rows = [row for row in rows if frappe.has_permission("Purchase Order", "read", row.name)]
    for row in rows:
        row["status_color"] = _document_status_color(row.get("status"), row.get("docstatus"))
    return rows


def _get_committees():
    if not frappe.db.exists("DocType", "Committee"):
        return []
    fields = ["name", "committee_name", "minimum_no_of_members_needed_to_open", "disabled", "modified"]
    if frappe.db.has_column("Committee", "is_technical_bid_final_approval_committee"):
        fields.append("is_technical_bid_final_approval_committee")
    rows = frappe.db.get_all(
        "Committee",
        fields=fields,
        order_by="modified desc",
        limit=50,
    )
    member_counts = _get_committee_member_counts([row.name for row in rows])
    for row in rows:
        row["member_count"] = member_counts.get(row.name, 0)
    return rows


def _get_committee_member_counts(committees):
    if not committees:
        return {}
    rows = frappe.db.sql(
        """
        SELECT parent, COUNT(*) AS count
        FROM `tabCommittee Member`
        WHERE parent IN %(committees)s
        GROUP BY parent
        """,
        {"committees": tuple(committees)},
        as_dict=True,
    )
    return {row.parent: row.count for row in rows}


def _get_recent_suppliers(search=None, limit_start=0, limit=50, only_switch_users=False):
    if only_switch_users:
        conditions = [
            "COALESCE(s.disabled, 0) = 0",
            "hr.role = 'Vendor User Switcher' ",
        ]
        params = {
            "limit_start": int(limit_start or 0),
            "limit": int(limit or 50),
        }
        if search:
            params["search"] = f"%{search}%"
            conditions.append("(s.name LIKE %(search)s OR s.supplier_name LIKE %(search)s)")
        rows = frappe.db.sql(
            f"""
            SELECT DISTINCT
                s.name,
                s.supplier_name,
                s.supplier_group,
                s.country,
                s.modified,
                s.supplier_primary_contact,
                s.email_id
            FROM `tabSupplier` s
            INNER JOIN `tabPortal User` pu
                ON pu.parenttype = 'Supplier'
                AND pu.parent = s.name
                AND COALESCE(pu.user, '') != ''
            INNER JOIN `tabHas Role` hr
                ON hr.parenttype = 'User'
                AND hr.parent = pu.user
            WHERE {' AND '.join(conditions)}
            ORDER BY s.modified DESC
            LIMIT %(limit_start)s, %(limit)s
            """,
            params,
            as_dict=True,
        )
    else:
        filters = {}
        or_filters = None
        if search:
            term = f"%{search}%"
            or_filters = {"name": ["like", term], "supplier_name": ["like", term]}
        rows = frappe.db.get_all(
            "Supplier",
            filters=filters,
            or_filters=or_filters,
            fields=["name", "supplier_name", "supplier_group", "country", "modified", "supplier_primary_contact", "email_id"],
            order_by="modified desc",
            limit_start=int(limit_start or 0),
            limit_page_length=int(limit or 50),
        )
    rows = [row for row in rows if frappe.has_permission("Supplier", "read", row.name)]
    supplier_names = [row.name for row in rows]
    portal_map = _get_supplier_portal_users(supplier_names)
    primary_email_map = _get_supplier_primary_emails(rows)
    for row in rows:
        row["portal_users"] = portal_map.get(row.name, [])
        row["portal_user_count"] = len(row["portal_users"])
        row["primary_email"] = primary_email_map.get(row.name)
    return rows


def _get_supplier_primary_emails(suppliers):
    if not suppliers:
        return {}

    contact_names = [row.supplier_primary_contact for row in suppliers if row.get("supplier_primary_contact")]
    contact_email_map = {}
    if contact_names:
        contacts = frappe.db.get_all(
            "Contact",
            filters={"name": ["in", contact_names]},
            fields=["name", "email_id"],
        )
        contact_email_map = {row.name: _first_valid_email(row.email_id) for row in contacts if _first_valid_email(row.email_id)}

    primary_map = {}
    for supplier in suppliers:
        primary_map[supplier.name] = (
            contact_email_map.get(supplier.get("supplier_primary_contact"))
            or _first_valid_email(supplier.get("email_id"))
        )
    return primary_map


def _first_valid_email(value):
    for part in re.split(r"[,;\n\r]+", value or ""):
        email = (part or "").strip().strip(" .").lower()
        if not email:
            continue
        try:
            validate_email_address(email, True)
        except Exception:
            continue
        return email
    return None


def _get_supplier_portal_users(suppliers):
    if not suppliers:
        return {}
    rows = frappe.db.sql(
        """
        SELECT
            pu.parent AS supplier,
            pu.user,
            MAX(CASE
                WHEN hr.role = 'Vendor User Switcher'  THEN 1
                ELSE 0
            END) AS can_switch
        FROM `tabPortal User` pu
        LEFT JOIN `tabHas Role` hr
            ON hr.parenttype = 'User'
            AND hr.parent = pu.user
        WHERE pu.parenttype = 'Supplier'
          AND pu.parent IN %(suppliers)s
          AND IFNULL(pu.user, '') != ''
        GROUP BY pu.parent, pu.user, pu.idx
        ORDER BY pu.idx asc, pu.user asc
        """,
        {"suppliers": tuple(suppliers)},
        as_dict=True,
    )
    portal_map = {}
    for row in rows:
        portal_map.setdefault(row.supplier, []).append({"user": row.user, "can_switch": bool(row.can_switch)})
    return portal_map


def _get_opening_tasks(only_current_user=False):
    filters = {"reference_type": "Request for Quotation"}
    if only_current_user:
        filters["allocated_to"] = frappe.session.user
        filters["status"] = "Open"
    fields = ["name", "status", "date", "allocated_to", "reference_name", "description", "modified"]
    if frappe.db.has_column("ToDo", "due_time"):
        fields.append("due_time")
    rows = frappe.db.get_all(
        "ToDo",
        filters=filters,
        fields=fields,
        order_by="date asc, modified desc",
        limit=30,
    )
    rows = [row for row in rows if row.reference_name and frappe.has_permission("Request for Quotation", "read", row.reference_name)]
    _enrich_opening_tasks(rows)
    return rows


def _get_current_user_rfq_opening_task_map(rfq_names):
    if not rfq_names:
        return {}
    rows = frappe.db.get_all(
        "ToDo",
        filters={
            "reference_type": "Request for Quotation",
            "reference_name": ["in", rfq_names],
            "allocated_to": frappe.session.user,
            "status": "Open",
        },
        fields=["name", "status", "date", "allocated_to", "reference_name", "description", "modified"],
        order_by="date asc, modified desc",
        limit=max(len(rfq_names) * 3, 20),
    )
    rows = [row for row in rows if row.reference_name and frappe.has_permission("Request for Quotation", "read", row.reference_name)]
    _enrich_opening_tasks(rows)
    task_map = {}
    for row in rows:
        if row.get("task_type") != "bid_opening":
            continue
        task_map.setdefault(
            row.reference_name,
            {"todo_name": row.name, "opening_stage": row.get("opening_stage")},
        )
    return task_map


def _enrich_opening_tasks(rows):
    if not rows:
        return
    rfq_names = [row.reference_name for row in rows if row.reference_name]
    rfq_meta = {
        row.name: row
        for row in frappe.db.get_all(
            "Request for Quotation",
            filters={"name": ["in", rfq_names]},
            fields=["name", "closing_date", "closing_time"],
        )
    }
    try:
        from vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation import get_supplier_quotation_opening_stage
    except Exception:
        get_supplier_quotation_opening_stage = None

    for row in rows:
        rfq = rfq_meta.get(row.reference_name) or {}
        row["closing_date"] = rfq.get("closing_date") or row.get("date")
        row["closing_time"] = rfq.get("closing_time") or row.get("due_time")
        row["opening_stage"] = get_supplier_quotation_opening_stage(row.reference_name) if get_supplier_quotation_opening_stage else None
        description = row.get("description") or ""
        if description.startswith(FINAL_APPROVAL_TODO_PREFIX):
            row["task_type"] = "technical_final_approval"
            match = re.search(r"evaluation\s+([A-Z0-9-]+)\s+for\s+RFQ", description)
            row["technical_evaluation"] = match.group(1) if match else None
        else:
            row["task_type"] = "bid_opening"


def _get_summary(company, rfqs, requisitions, supplier_quotations, purchase_orders=None, vendor_registrations=None):
    submitted_rfqs = sum(1 for row in rfqs if row.docstatus == 1)
    due_for_opening = sum(1 for row in rfqs if row.docstatus == 1 and _is_due_for_opening(row))
    pending_requisitions = _get_pending_requisition_count(company)
    pending_requisition_approvals = _get_pending_requisition_approval_count(company)
    purchase_orders = purchase_orders or []
    vendor_registrations = vendor_registrations or []
    return {
        "pending_requisitions": pending_requisitions,
        "pending_requisition_approvals": pending_requisition_approvals,
        "requisitions": len(requisitions),
        "submitted_rfqs": submitted_rfqs,
        "rfqs_due_for_opening": due_for_opening,
        "sealed_supplier_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Pending"),
        "technical_opened_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Technical Opened"),
        "commercial_opened_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Open"),
        "purchase_orders": len(purchase_orders),
        "open_purchase_orders": _get_open_purchase_order_count(company),
        "pending_vendor_registrations": sum(1 for row in vendor_registrations if row.get("status") == "Pending Review"),
        "vendor_registrations": len(vendor_registrations),
        "suppliers": frappe.db.count("Supplier") if _can_view_area("suppliers") else 0,
    }




def _get_open_purchase_order_count(company=None):
    filters = {"docstatus": 1, "status": ["not in", ["Completed", "Closed", "Cancelled"]]}
    if company and frappe.db.has_column("Purchase Order", "company"):
        filters["company"] = company
    try:
        return frappe.db.count("Purchase Order", filters=filters)
    except Exception:
        return 0


def _get_pending_requisition_count(company=None):
    filters = {"docstatus": 1, "status": ["in", ["Pending", "Partially Ordered", "Submitted"]]}
    if company and frappe.db.has_column("Material Request", "company"):
        filters["company"] = company
    try:
        return len(frappe.get_list("Material Request", filters=filters, pluck="name"))
    except Exception:
        return 0


def _is_pending_requisition(row):
    status = row.get("status")
    if row.get("docstatus") == 2 or status in {"Cancelled", "Stopped", "Rejected", "Ordered"}:
        return False
    return status in {"Pending", "Partially Ordered", "Submitted"} or row.get("docstatus") == 1


def _is_due_for_opening(row):
    if not row.get("closing_date"):
        return False
    closing_time = row.get("closing_time") or "23:59:59"
    try:
        if now_datetime() < get_datetime(f"{row.closing_date} {closing_time}"):
            return False
    except Exception:
        return False
    return (row.get("bid_status_label") or "").startswith("Sealed")


def _get_bid_statuses(rfq_names):
    if not rfq_names:
        return {}
    try:
        from vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation import get_rfq_bid_opening_statuses

        return get_rfq_bid_opening_statuses(rfq_names) or {}
    except Exception:
        return {}


def _get_supplier_counts(rfq_names):
    if not rfq_names:
        return {}
    rows = frappe.db.sql(
        """
            SELECT parent, COUNT(*) AS count
            FROM `tabRequest for Quotation Supplier`
            WHERE parent IN %(rfq_names)s
            GROUP BY parent
        """,
        {"rfq_names": tuple(rfq_names)},
        as_dict=True,
    )
    return {row.parent: row.count for row in rows}


def _get_technical_evaluations_by_rfq(rfq_names):
    if not rfq_names or not frappe.db.exists("DocType", "Vendor Technical Evaluation"):
        return {}
    from vendor_app.api.technical_evaluation import _can_send_for_evaluation, _can_send_to_final_approval

    rows = frappe.db.get_all(
        "Vendor Technical Evaluation",
        filters={
            "request_for_quotation": ["in", rfq_names],
            "workflow_state": ["!=", "Rejected"],
            "assigned_evaluator": ["is", "set"],
        },
        fields=["name", "request_for_quotation", "assigned_evaluator", "workflow_state", "modified"],
        order_by="modified desc",
    )
    pending_approval_rows = frappe.db.sql(
        """
        SELECT vte.name, vte.request_for_quotation
        FROM `tabVendor Technical Evaluation` vte
        INNER JOIN `tabVendor Technical Evaluation Approver` approver
            ON approver.parent = vte.name
        WHERE vte.request_for_quotation IN %(rfq_names)s
          AND vte.workflow_state = 'Pending Final Approval'
          AND approver.user = %(user)s
        ORDER BY vte.modified desc
        """,
        {"rfq_names": tuple(rfq_names), "user": frappe.session.user},
        as_dict=True,
    )
    pending_approval_by_rfq = {}
    for row in pending_approval_rows:
        pending_approval_by_rfq.setdefault(row.request_for_quotation, row.name)

    by_rfq = {}
    for row in rows:
        item = by_rfq.setdefault(row.request_for_quotation, {"evaluators": [], "states": [], "count": 0})
        item["count"] += 1
        item["states"].append(row.workflow_state)
        item["evaluators"].append(row.assigned_evaluator)
        if row.assigned_evaluator == frappe.session.user:
            item["my_evaluation"] = row.name
    for rfq_name, item in by_rfq.items():
        item["states"] = sorted(set(item["states"]))
        item["evaluator_names"] = _get_user_display_names(item["evaluators"])
        item["my_final_approval_evaluation"] = pending_approval_by_rfq.get(rfq_name)
        evaluation_rows = [row for row in rows if row.request_for_quotation == rfq_name]
        item["can_send_final_approval"] = int(_can_send_to_final_approval(rfq_name, evaluation_rows))
        item["can_open_commercial_bid"] = int(bool(item["states"]) and item["states"] == ["Approved"])
    return by_rfq


def _get_user_display_names(users):
    users = sorted({user for user in users if user})
    if not users:
        return []
    rows = frappe.db.get_all("User", filters={"name": ["in", users]}, fields=["name", "full_name"])
    by_name = {row.name: row.full_name or row.name for row in rows}
    return [by_name.get(user, user) for user in users]


def _get_supplier_quotation_rfq_map(quotation_names):
    if not quotation_names:
        return {}
    rows = frappe.db.sql(
        """
            SELECT parent, MAX(request_for_quotation) AS request_for_quotation
            FROM `tabSupplier Quotation Item`
            WHERE parent IN %(quotation_names)s
            GROUP BY parent
        """,
        {"quotation_names": tuple(quotation_names)},
        as_dict=True,
    )
    return {row.parent: row.request_for_quotation for row in rows}


def _quotation_status_color(status):
    if status == "Open":
        return "green"
    if status == "Technical Opened":
        return "blue"
    if status == "Pending":
        return "orange"
    if status in {"Cancelled", "Stopped"}:
        return "red"
    return "gray"


def _document_status_color(status, docstatus=None):
    if docstatus == 1 or status in {"Submitted", "Ordered", "Transferred", "Issued"}:
        return "green"
    if status in {"Pending", "Partially Ordered", "Stopped"}:
        return "orange"
    if status in {"Cancelled", "Rejected"} or docstatus == 2:
        return "red"
    if status in {"Draft"} or docstatus == 0:
        return "gray"
    return "blue"



def _require_requisition_approver():
    if not _has_any_role({"C&P Admin", "C&P Approver", "Requisition Approver", "Purchase Manager", "System Manager"}):
        frappe.throw(_("You need the C&P Approver role to treat requisitions."), frappe.PermissionError)


def _default_requisition_state(doc_or_row):
    status = doc_or_row.get("status") if hasattr(doc_or_row, "get") else None
    docstatus = doc_or_row.get("docstatus") if hasattr(doc_or_row, "get") else None
    if docstatus == 2 or status in {"Cancelled", "Stopped", "Rejected"}:
        return "Cancelled"
    if docstatus == 1:
        return "Pending Approval"
    return "Draft"


def _effective_requisition_state(doc_or_row):
    state = doc_or_row.get("custom_requisition_approval_state") if hasattr(doc_or_row, "get") else None
    fallback = _default_requisition_state(doc_or_row)
    if fallback == "Pending Approval" and state in (None, "", "Draft"):
        return "Pending Approval"
    return state or fallback


def _requisition_approval_color(state):
    return {
        "Approved": "green",
        "Pending Approval": "orange",
        "Returned": "red",
        "Cancelled": "gray",
        "Draft": "gray",
    }.get(state or "", "gray")


def _get_pending_requisition_approval_count(company=None):
    filters = {"docstatus": 1}
    if company and frappe.db.has_column("Material Request", "company"):
        filters["company"] = company
    if frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
        filters["custom_requisition_approval_state"] = ["in", ["", "Draft", "Pending Approval"]]
    try:
        return len(frappe.get_list("Material Request", filters=filters, pluck="name"))
    except Exception:
        return 0


def _ensure_requisition_fields():
    missing = [field for field in ("custom_requisition_approval_state", "custom_requisition_approved_by", "custom_requisition_approved_on", "custom_requisition_return_reason") if not frappe.db.has_column("Material Request", field)]
    if missing:
        frappe.throw(_("Requisition approval fields are not installed. Run bench migrate."))


def _get_role_users(role):
    return [
        row.parent
        for row in frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, fields=["parent"], distinct=True)
        if frappe.db.get_value("User", row.parent, "enabled")
    ]


def _get_requisition_approvers():
    users = set(_get_role_users("Requisition Approver")) | set(_get_role_users("C&P Approver"))
    users.discard("Administrator")
    users.discard("Guest")
    return sorted(users)


def handle_material_request_submit(doc, method=None):
    if not frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
        return
    if doc.get("custom_requisition_approval_state") in (None, "", "Draft", "Returned"):
        doc.db_set("custom_requisition_approval_state", "Pending Approval", update_modified=False)
    _create_requisition_approval_todos(doc)
    _email_requisition_approvers(doc)


def _create_requisition_approval_todos(doc):
    description = _("Review and approve procurement requisition {0}.").format(doc.name)
    for user in _get_requisition_approvers():
        if frappe.db.exists("ToDo", {"reference_type": "Material Request", "reference_name": doc.name, "allocated_to": user, "status": "Open"}):
            continue
        todo = frappe.get_doc({
            "doctype": "ToDo",
            "allocated_to": user,
            "reference_type": "Material Request",
            "reference_name": doc.name,
            "description": description,
            "priority": "Medium",
            "status": "Open",
        })
        todo.insert(ignore_permissions=True)


def _close_requisition_approval_todos(name):
    todos = frappe.get_all(
        "ToDo",
        filters={"reference_type": "Material Request", "reference_name": name, "status": "Open"},
        fields=["name", "description"],
    )
    for todo in todos:
        if not (todo.description or "").startswith("Review and approve procurement requisition"):
            continue
        frappe.db.set_value("ToDo", todo.name, "status", "Closed", update_modified=True)


def _email_requisition_approvers(doc):
    recipients = [frappe.db.get_value("User", user, "email") or user for user in _get_requisition_approvers()]
    recipients = [email for email in recipients if email]
    if not recipients:
        return
    try:
        frappe.sendmail(
            recipients=recipients,
            subject=_("Requisition approval required: {0}").format(doc.name),
            message=_requisition_email_body(doc, _("A submitted requisition is awaiting approval before C&P creates the RFQ.")),
            now=False,
        )
    except Exception:
        frappe.log_error(frappe.get_traceback(), _("Unable to send requisition approval email"))


def _notify_cp_officers_requisition_approved(doc):
    recipients = [frappe.db.get_value("User", user, "email") or user for user in _get_role_users("Vendor C&P Officer")]
    recipients = [email for email in recipients if email]
    if recipients:
        try:
            frappe.sendmail(
                recipients=recipients,
                subject=_("Requisition approved for RFQ: {0}").format(doc.name),
                message=_requisition_email_body(doc, _("This requisition has been approved. C&P can now create a Request for Quotation from it.")),
                now=False,
            )
        except Exception:
            frappe.log_error(frappe.get_traceback(), _("Unable to send approved requisition email"))


def _notify_requisition_owner_returned(doc, reason):
    recipient = frappe.db.get_value("User", doc.owner, "email") or doc.owner
    if not recipient:
        return
    try:
        frappe.sendmail(
            recipients=[recipient],
            subject=_("Requisition returned: {0}").format(doc.name),
            message=_requisition_email_body(doc, _("This requisition was returned for correction."), reason),
            now=False,
        )
    except Exception:
        frappe.log_error(frappe.get_traceback(), _("Unable to send returned requisition email"))


def _requisition_email_body(doc, intro, reason=None):
    reason_html = f"<p><strong>{escape_html(_('Reason'))}:</strong> {escape_html(reason)}</p>" if reason else ""
    return f"""
        <p>{escape_html(intro)}</p>
        <table style=\"border-collapse:collapse;width:100%;max-width:720px;\">
            <tr><td style=\"padding:8px;border:1px solid #d9e2ec;background:#f4f8fb;\">{escape_html(_('Requisition'))}</td><td style=\"padding:8px;border:1px solid #d9e2ec;\">{escape_html(doc.name)}</td></tr>
            <tr><td style=\"padding:8px;border:1px solid #d9e2ec;background:#f4f8fb;\">{escape_html(_('Company'))}</td><td style=\"padding:8px;border:1px solid #d9e2ec;\">{escape_html(doc.get('company') or '')}</td></tr>
            <tr><td style=\"padding:8px;border:1px solid #d9e2ec;background:#f4f8fb;\">{escape_html(_('Required By'))}</td><td style=\"padding:8px;border:1px solid #d9e2ec;\">{escape_html(str(doc.get('schedule_date') or ''))}</td></tr>
        </table>
        {reason_html}
        <p><a href=\"{escape_html(get_url_to_form('Material Request', doc.name))}\">{escape_html(_('Open Requisition'))}</a></p>
    """
