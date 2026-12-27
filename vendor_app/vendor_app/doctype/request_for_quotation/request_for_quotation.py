import json
import os
import frappe
from frappe import _
from erpnext.buying.doctype.request_for_quotation import request_for_quotation
from frappe.utils import cint, get_datetime, get_files_path, now_datetime, now_datetime

from erpnext.accounts.party import get_party_account_currency

TECHNICAL_OPENED = "Technical Opened"
COMMERCIAL_OPENED = "Open"
SEALED = "Pending"


def get_committee_members(committee_rec, rfq_name):
    committeemembers = frappe.db.sql(
        """
	SELECT
		cm.user_id,cm.full_name,cm.parent
	FROM
		`tabCommittee Member` as cm
	WHERE NOT EXISTS
		(
		SELECT
			todo.owner,todo.reference_name
		FROM
			`tabToDo` as todo
		WHERE
			cm.user_id = todo.owner
			AND todo.status = "Open"
			AND todo.reference_name =  %(rfqname)s
		)
	AND
		cm.parent = %(cm)s;""",
        {"cm": committee_rec.committee_name, "rfqname": rfq_name},
        as_dict=1,
    )

    return committeemembers


def make_quote_or_bid_opening_todo(committee, committeemember, rfq):
    todo = frappe.new_doc("ToDo")
    todo.priority = "High"
    todo.color = "#4f8ea8"
    todo.date = rfq.closing_date
    todo.due_time = rfq.closing_time
    todo.owner = committeemember
    todo.description = (
        "Request for Quotation No: {0} Opening for {1} on: {2} at: {3}".format(
            rfq.name, committeemember, rfq.closing_date, rfq.closing_time
        )
    )
    todo.reference_type = "Request for Quotation"
    todo.reference_name = rfq.name
    todo.assigned_by = frappe.session.user
    todo.allocated_to = committeemember
    todo.insert()


def create_quote_or_bid_opening(rfq):
    if frappe.db.exists("Committee", rfq.committee):
        committee = frappe.get_doc("Committee", rfq.committee)
        committeemembers = get_committee_members(committee, rfq.name)
        for cm in committeemembers:
            make_quote_or_bid_opening_todo(committee, cm.user_id, rfq)
    else:
        return


def get_committee_notification_recipients(committee):
    members = frappe.db.get_all(
        "Committee Member",
        filters={"parent": committee},
        fields=["user_id", "full_name"],
        order_by="idx",
    )
    recipients = []
    for member in members:
        if not member.user_id:
            continue
        user = frappe.db.get_value(
            "User",
            member.user_id,
            ["email", "enabled"],
            as_dict=True,
        )
        if user and user.enabled and user.email and user.email not in recipients:
            recipients.append(user.email)
    return recipients


def notify_committee_for_closed_rfqs():
    if not frappe.db.has_column("Request for Quotation", "bid_opening_notification_sent"):
        return {"notified": 0, "skipped": "notification flag is not installed"}

    now = now_datetime()
    notified = 0
    skipped = 0
    rfqs = frappe.db.get_all(
        "Request for Quotation",
        filters={
            "docstatus": 1,
            "closing_date": ["is", "set"],
            "committee": ["is", "set"],
            "bid_opening_notification_sent": 0,
        },
        fields=["name", "closing_date", "closing_time", "committee", "minimum_expected_quotes"],
    )

    for rfq in rfqs:
        closing_time = rfq.closing_time or "23:59:59"
        if now < get_datetime(f"{rfq.closing_date} {closing_time}"):
            skipped += 1
            continue

        if get_supplier_quotation_opening_stage(rfq.name) != "technical":
            frappe.db.set_value(
                "Request for Quotation",
                rfq.name,
                "bid_opening_notification_sent",
                1,
                update_modified=False,
            )
            skipped += 1
            continue

        recipients = get_committee_notification_recipients(rfq.committee)
        if not recipients:
            skipped += 1
            continue

        received_count = count_of_received_supplier_quotations_for_rfq(rfq.name)
        invited_count = frappe.db.count("Request for Quotation Supplier", {"parent": rfq.name})
        minimum_expected = cint(rfq.minimum_expected_quotes or 0)
        ready = received_count >= minimum_expected
        rfq_doc = frappe.get_doc("Request for Quotation", rfq.name)
        rfq_title = getattr(rfq_doc, "rfq_title", None) or getattr(rfq_doc, "title", None) or ""
        opening_status = (
            _("Ready for technical bid opening")
            if ready
            else _("Closed, but minimum quote count has not been reached")
        )
        rfq_link = frappe.utils.get_url_to_form("Request for Quotation", rfq.name)
        subject = _("RFQ {0} is due for bid opening").format(rfq.name)
        message = """
            <p>{status}.</p>
            <p><b>RFQ:</b> {rfq_name}<br>
            <b>Title:</b> {title}<br>
            <b>Closing:</b> {closing_date} {closing_time}<br>
            <b>Submitted suppliers:</b> {received_count} of {invited_count}<br>
            <b>Minimum expected quotes:</b> {minimum_expected}</p>
            <p>Committee members can open the RFQ from the Request for Quotation page or from their assigned ToDo.</p>
            <p><a href="{rfq_link}">Open Request for Quotation</a></p>
        """.format(
            status=opening_status,
            rfq_name=frappe.utils.escape_html(rfq.name),
            title=frappe.utils.escape_html(rfq_title),
            closing_date=frappe.utils.escape_html(str(rfq.closing_date)),
            closing_time=frappe.utils.escape_html(str(closing_time)),
            received_count=received_count,
            invited_count=invited_count,
            minimum_expected=minimum_expected,
            rfq_link=rfq_link,
        )
        frappe.sendmail(
            recipients=recipients,
            subject=subject,
            message=message,
            reference_doctype="Request for Quotation",
            reference_name=rfq.name,
            now=False,
        )
        frappe.db.set_value(
            "Request for Quotation",
            rfq.name,
            "bid_opening_notification_sent",
            1,
            update_modified=False,
        )
        notified += 1

    return {"notified": notified, "skipped": skipped}


# Navari-check whether to skip supplier quotations opening (rfq paramater in case, this is per rfq), for now it will be system wide
def skip_supplier_quotation_opening_by_committee(rfq_name):
    if cint(
        frappe.db.get_single_value(
            "RFQ Opening Settings", "skip_supplier_quotation_opening_by_committee"
        )
    ):
        return True


# Navari-count of received supplier quotations for each supplier and rfq
def count_of_received_supplier_quotations_for_supplier(supplier, rfq_name):
    received_sqs_count = frappe.db.sql(
        """
		SELECT
			count(sq.name) as count_of_received_sqs
		FROM
			`tabSupplier Quotation` as sq
		WHERE
			sq.supplier = %(suppliername)s
		AND
			sq.name in (SELECT 
						DISTINCT sqi.parent
					FROM 
						`tabSupplier Quotation Item` as sqi
					WHERE
						sqi.request_for_quotation = %(rfqname)s)""",
        {"suppliername": supplier, "rfqname": rfq_name},
    )[0][0]

    return received_sqs_count


# Navari-count of received supplier quotations for each supplier and rfq
def allow_multiple_supplier_quotations_from_portal(supplier, rfq_name):
    if cint(
        frappe.db.get_single_value(
            "RFQ Opening Settings", "allow_multiple_supplier_quotations_from_portal"
        )
    ):
        return True
    elif count_of_received_supplier_quotations_for_supplier(supplier, rfq_name) > 0:
        return False
    else:
        return True


def count_of_received_supplier_quotations_for_rfq(rfq_name):
    received_sqs_count = frappe.db.sql(
        """
		SELECT
			count(sq.name) as count_of_received_sqs
		FROM
			`tabSupplier Quotation` as sq
		WHERE
			sq.docstatus = 1
		AND
			sq.name in (SELECT 
						DISTINCT sqi.parent
					FROM 
						`tabSupplier Quotation Item` as sqi
					WHERE
						sqi.request_for_quotation = %(rfqname)s)""",
        {"rfqname": rfq_name},
    )[0][0]

    return received_sqs_count


def get_minimum_expected_quotes_for_rfq(rfq_name):
    # get minimum expected quotes for rfq
    minimum_expected_quotes_for_rfq = frappe.get_value(
        "Request for Quotation", rfq_name, "minimum_expected_quotes"
    )

    return minimum_expected_quotes_for_rfq


def count_of_opened_quote_or_bid_todos(rfq_name):
    count_of_opened_quote_or_bid_entries_for_rfq = frappe.db.sql(
        """
		select
			count(name)
		from
			`tabToDo`
		where
			reference_name =  %(rfqname)s
			and status = "Closed";""",
        {"rfqname": rfq_name},
    )[0][0]

    return count_of_opened_quote_or_bid_entries_for_rfq


def close_current_opening_todo(todo_name, rfq_name):
    if not todo_name:
        return

    todo = frappe.get_doc("ToDo", todo_name)
    if todo.reference_type != "Request for Quotation" or todo.reference_name != rfq_name:
        frappe.throw(_("This opening task does not belong to Request for Quotation {0}.").format(rfq_name))
    if todo.owner != frappe.session.user and todo.allocated_to != frappe.session.user:
        frappe.throw(_("Only the assigned committee member can complete this opening task."))

    if todo.status != "Closed":
        frappe.db.set_value("ToDo", todo.name, "status", "Closed", update_modified=False)


def get_minimum_no_of_members_needed_to_open_sqs(rfq_name):
    # get committee associated with rfq
    rfq_committee = frappe.get_value("Request for Quotation", rfq_name, "committee")
    # get minimum members to open rfq
    minimum_no_of_members_needed_to_open_sqs = frappe.get_value(
        "Committee", rfq_committee, "minimum_no_of_members_needed_to_open"
    )

    return minimum_no_of_members_needed_to_open_sqs


def check_rfq_opening_date_and_time(rfq_name):
    # Get RFQ
    rfq = frappe.get_doc("Request for Quotation", rfq_name)
    # Date and Time Validations
    closing_datetime = "%s %s" % (rfq.closing_date, rfq.closing_time)
    if get_datetime() < get_datetime(closing_datetime):
        return False
    else:
        return True


def get_supplier_quotation_opening_stage(rfq_name):
    if frappe.db.count(
        "Supplier Quotation Item",
        filters={"request_for_quotation": rfq_name},
    ) == 0:
        return "technical"

    rows = frappe.db.sql(
        """
            SELECT DISTINCT sq.submission_status
            FROM `tabSupplier Quotation` sq
            JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
            WHERE sqi.request_for_quotation = %(rfqname)s
              AND sq.docstatus = 1
        """,
        {"rfqname": rfq_name},
        as_dict=1,
    )
    statuses = {row.submission_status for row in rows}
    if SEALED in statuses:
        return "technical"
    if TECHNICAL_OPENED in statuses:
        return "commercial"
    return "complete"


def can_view_opened_technical_bids(rfq_name, user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if roles.intersection({"System Manager", "Purchase Manager"}):
		return True

	committee = frappe.db.get_value("Request for Quotation", rfq_name, "committee")
	if not committee:
		return False

	return bool(
		frappe.db.exists(
			"Committee Member",
			{"parent": committee, "user_id": user},
		)
	)


def can_view_submission_register(rfq_name, user=None):
	user = user or frappe.session.user
	if frappe.has_permission("Request for Quotation", "read", rfq_name, user=user):
		return True

	roles = set(frappe.get_roles(user))
	if roles.intersection({"System Manager", "Purchase Manager", "Purchase User"}):
		return True

	committee = frappe.db.get_value("Request for Quotation", rfq_name, "committee")
	if not committee:
		return False

	return bool(
		frappe.db.exists(
			"Committee Member",
			{"parent": committee, "user_id": user},
		)
	)


@frappe.whitelist()
def get_supplier_submission_register(rfq_name):
	if not can_view_submission_register(rfq_name):
		frappe.throw(_("You do not have permission to view the RFQ submission register."))

	invited_suppliers = frappe.db.get_all(
		"Request for Quotation Supplier",
		filters={"parent": rfq_name},
		fields=["supplier", "contact", "email_id", "email_sent"],
		order_by="idx",
	)

	submission_rows = frappe.db.sql(
		"""
			SELECT
				sq.supplier,
				COUNT(DISTINCT sq.name) AS submission_count,
				MAX(sq.modified) AS last_submitted_on,
				GROUP_CONCAT(DISTINCT sq.submission_status ORDER BY sq.submission_status SEPARATOR ', ') AS submission_status
			FROM `tabSupplier Quotation` sq
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			WHERE sqi.request_for_quotation = %(rfqname)s
			  AND sq.docstatus = 1
			GROUP BY sq.supplier
		""",
		{"rfqname": rfq_name},
		as_dict=1,
	)
	submissions_by_supplier = {row.supplier: row for row in submission_rows}

	rows = []
	for supplier in invited_suppliers:
		submission = submissions_by_supplier.get(supplier.supplier)
		rows.append(
			{
				"supplier": supplier.supplier,
				"contact": supplier.contact,
				"email_id": supplier.email_id,
				"email_sent": bool(supplier.email_sent),
				"submitted": bool(submission),
				"submission_count": submission.submission_count if submission else 0,
				"last_submitted_on": submission.last_submitted_on if submission else None,
				"submission_status": submission.submission_status if submission else None,
				"bid_status": get_bid_status_label(submission.submission_status if submission else None),
			}
		)

	invited_count = len(invited_suppliers)
	submitted_count = sum(1 for row in rows if row["submitted"])

	return {
		"rfq_name": rfq_name,
		"opening_stage": get_supplier_quotation_opening_stage(rfq_name),
		"invited_count": invited_count,
		"submitted_count": submitted_count,
		"pending_count": invited_count - submitted_count,
		"rows": rows,
	}


def get_committee_member_rows(rfq_name):
	committee = frappe.db.get_value("Request for Quotation", rfq_name, "committee")
	if not committee:
		return []

	members = frappe.db.get_all(
		"Committee Member",
		filters={"parent": committee},
		fields=["user_id", "full_name"],
		order_by="idx",
	)
	todos = frappe.db.get_all(
		"ToDo",
		filters={"reference_type": "Request for Quotation", "reference_name": rfq_name},
		fields=["name", "allocated_to", "status", "modified"],
	)
	todos_by_user = {todo.allocated_to: todo for todo in todos}

	rows = []
	for member in members:
		todo = todos_by_user.get(member.user_id)
		rows.append(
			{
				"user_id": member.user_id,
				"full_name": member.full_name,
				"todo_name": todo.name if todo else None,
				"opening_action": todo.status if todo else _("No Task"),
				"last_action_on": todo.modified if todo else None,
			}
		)
	return rows


@frappe.whitelist()
def get_bid_status_overview(rfq_name):
	register = get_supplier_submission_register(rfq_name)
	committee_members = get_committee_member_rows(rfq_name)
	technical_documents = []
	if register.get("opening_stage") != "technical" and can_view_opened_technical_bids(rfq_name):
		technical_documents = get_opened_technical_bid_documents(rfq_name)

	return {
		"register": register,
		"committee_members": committee_members,
		"committee_progress": get_committee_opening_progress(rfq_name, committee_members),
		"technical_documents": technical_documents,
	}


def get_committee_opening_progress(rfq_name, committee_members=None):
	committee_members = committee_members if committee_members is not None else get_committee_member_rows(rfq_name)
	required_count = cint(get_minimum_no_of_members_needed_to_open_sqs(rfq_name)) or len(committee_members)
	return {
		"opened_count": sum(1 for member in committee_members if member.get("opening_action") == "Closed"),
		"required_count": required_count,
		"total_count": len(committee_members),
	}


@frappe.whitelist()
def get_rfq_bid_opening_statuses(rfq_names):
	if isinstance(rfq_names, str):
		rfq_names = json.loads(rfq_names)
	rfq_names = [name for name in (rfq_names or []) if name]
	if not rfq_names:
		return {}

	allowed_rfqs = [
		name for name in rfq_names if frappe.has_permission("Request for Quotation", "read", name)
	]
	if not allowed_rfqs:
		return {}

	rfqs = frappe.db.get_all(
		"Request for Quotation",
		filters={"name": ["in", allowed_rfqs]},
		fields=["name", "docstatus"],
	)
	invited_counts = _get_rfq_invited_supplier_counts(allowed_rfqs)
	submission_rows = _get_rfq_submission_status_rows(allowed_rfqs)
	submissions_by_rfq = {}
	for row in submission_rows:
		submissions_by_rfq.setdefault(row.request_for_quotation, []).append(row)

	statuses = {}
	for rfq in rfqs:
		rows = submissions_by_rfq.get(rfq.name, [])
		statuses[rfq.name] = _build_rfq_bid_opening_status(
			docstatus=rfq.docstatus,
			invited_count=invited_counts.get(rfq.name, 0),
			submission_rows=rows,
		)

	return statuses


def _get_rfq_invited_supplier_counts(rfq_names):
	rows = frappe.db.sql(
		"""
			SELECT parent AS rfq_name, COUNT(*) AS invited_count
			FROM `tabRequest for Quotation Supplier`
			WHERE parent IN %(rfqnames)s
			GROUP BY parent
		""",
		{"rfqnames": tuple(rfq_names)},
		as_dict=1,
	)
	return {row.rfq_name: row.invited_count for row in rows}


def _get_rfq_submission_status_rows(rfq_names):
	return frappe.db.sql(
		"""
			SELECT
				sqi.request_for_quotation,
				sq.supplier,
				sq.submission_status,
				COUNT(DISTINCT sq.name) AS quotation_count
			FROM `tabSupplier Quotation` sq
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			WHERE sqi.request_for_quotation IN %(rfqnames)s
			  AND sq.docstatus = 1
			GROUP BY sqi.request_for_quotation, sq.supplier, sq.submission_status
		""",
		{"rfqnames": tuple(rfq_names)},
		as_dict=1,
	)


def _build_rfq_bid_opening_status(docstatus, invited_count, submission_rows):
	if docstatus == 0:
		return _rfq_bid_status("Draft", "gray", "RFQ is still in draft.")
	if docstatus == 2:
		return _rfq_bid_status("Cancelled", "red", "RFQ has been cancelled.")

	submitted_suppliers = {row.supplier for row in submission_rows}
	submitted_count = len(submitted_suppliers)
	status_values = {row.submission_status for row in submission_rows if row.submission_status}
	count_suffix = f" {submitted_count}/{invited_count}" if invited_count else f" {submitted_count}"

	if submitted_count == 0:
		return _rfq_bid_status(
			"Awaiting Quotes",
			"gray",
			"No submitted supplier quotations have been received yet.",
		)
	if SEALED in status_values:
		return _rfq_bid_status(
			f"Sealed{count_suffix}",
			"orange",
			"Supplier quotations have been submitted but commercial values remain sealed.",
		)
	if TECHNICAL_OPENED in status_values:
		return _rfq_bid_status(
			f"Technical Opened{count_suffix}",
			"blue",
			"Technical bids have been opened; commercial values remain sealed.",
		)
	if COMMERCIAL_OPENED in status_values:
		return _rfq_bid_status(
			f"Commercial Opened{count_suffix}",
			"green",
			"Commercial bids have been opened and quotations are available for evaluation.",
		)
	return _rfq_bid_status(
		f"Submitted{count_suffix}",
		"gray",
		"Supplier quotations have been submitted.",
	)


def _rfq_bid_status(label, color, title):
	return {"label": _(label), "color": color, "title": _(title)}


@frappe.whitelist()
def get_supplier_quotation_comparison(rfq_name):
	if get_supplier_quotation_opening_stage(rfq_name) != "complete":
		frappe.throw(_("Supplier Quotation Comparison is available only after commercial bid opening is completed."))

	if not can_view_submission_register(rfq_name):
		frappe.throw(_("You do not have permission to view this RFQ comparison."))

	rfq_fields = ["name", "company", "currency"]
	if frappe.db.has_column("Request for Quotation", "title"):
		rfq_fields.append("title")
	if frappe.db.has_column("Request for Quotation", "rfq_title"):
		rfq_fields.append("rfq_title")
	rfq = frappe.db.get_value(
		"Request for Quotation",
		rfq_name,
		rfq_fields,
		as_dict=True,
	)
	if not rfq:
		frappe.throw(_("Request for Quotation {0} was not found.").format(rfq_name))

	rows = frappe.db.sql(
		"""
			SELECT
				sq.name AS supplier_quotation,
				sq.supplier,
				sq.currency,
				sq.grand_total,
				sq.base_grand_total,
				sq.status,
				sq.valid_till,
				sqi.item_code,
				sqi.item_name,
				sqi.description,
				sqi.qty,
				sqi.uom,
				sqi.amount,
				sqi.base_amount,
				sqi.rate,
				sqi.base_rate
			FROM `tabSupplier Quotation` sq
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			WHERE sqi.request_for_quotation = %(rfqname)s
			  AND sq.docstatus = 1
			  AND sq.submission_status = %(commercial_opened)s
			ORDER BY sq.supplier, sq.name, sqi.idx
		""",
		{"rfqname": rfq_name, "commercial_opened": COMMERCIAL_OPENED},
		as_dict=1,
	)

	suppliers = {}
	items = []
	for row in rows:
		supplier_key = row.supplier_quotation
		if supplier_key not in suppliers:
			suppliers[supplier_key] = {
				"supplier": row.supplier,
				"supplier_quotation": row.supplier_quotation,
				"currency": row.currency,
				"status": row.status,
				"valid_till": row.valid_till,
				"grand_total": row.grand_total or 0,
				"base_grand_total": row.base_grand_total or 0,
			}
		items.append(
			{
				"supplier": row.supplier,
				"supplier_quotation": row.supplier_quotation,
				"item_code": row.item_code,
				"item_name": row.item_name,
				"description": row.description,
				"qty": row.qty or 0,
				"uom": row.uom,
				"rate": row.rate or 0,
				"amount": row.amount or 0,
				"base_rate": row.base_rate or 0,
				"base_amount": row.base_amount or 0,
				"currency": row.currency,
			}
		)

	supplier_rows = sorted(
		suppliers.values(),
		key=lambda row: (row.get("base_grand_total") or 0, row.get("supplier") or ""),
	)
	for index, row in enumerate(supplier_rows, start=1):
		row["rank"] = index
		row["lowest_total"] = index == 1 and len(supplier_rows) > 1

	return {
		"rfq": rfq,
		"supplier_count": len(supplier_rows),
		"item_count": len(items),
		"suppliers": supplier_rows,
		"items": items,
	}


def get_bid_status_label(submission_status):
	if not submission_status:
		return _("Not Submitted")
	if submission_status == SEALED:
		return _("Sealed")
	if submission_status == TECHNICAL_OPENED:
		return _("Technical Opened")
	if submission_status == COMMERCIAL_OPENED:
		return _("Unsealed")
	return _(submission_status)


@frappe.whitelist()
def get_manage_bid_opening(rfq_name):
	if not frappe.has_permission("Request for Quotation", "read", rfq_name):
		frappe.throw(_("You do not have permission to view this Request for Quotation."))

	rfq = frappe.db.get_value(
		"Request for Quotation",
		rfq_name,
		["closing_date", "closing_time"],
		as_dict=True,
	)
	if not rfq:
		frappe.throw(_("Request for Quotation {0} was not found.").format(rfq_name))

	closing_time = rfq.closing_time or "23:59:59"
	closing_datetime = get_datetime(f"{rfq.closing_date} {closing_time}")
	is_closed = get_datetime() >= closing_datetime

	todo = frappe.db.get_value(
		"ToDo",
		{
			"reference_type": "Request for Quotation",
			"reference_name": rfq_name,
			"allocated_to": frappe.session.user,
			"status": "Open",
		},
		["name", "allocated_to", "status", "date", "description"],
		as_dict=True,
	)

	return {
		"rfq_name": rfq_name,
		"is_closed": is_closed,
		"closing_datetime": str(closing_datetime),
		"opening_stage": get_supplier_quotation_opening_stage(rfq_name),
		"todo": todo,
	}


@frappe.whitelist()
def open_bid_from_rfq(rfq_name, stage=None):
	opening = get_manage_bid_opening(rfq_name)
	if not opening.get("is_closed"):
		frappe.throw(
			_("This RFQ has not reached its closing date/time yet. Bid opening will be available after {0}.").format(
				opening.get("closing_datetime")
			)
		)
	if opening.get("opening_stage") == "complete":
		frappe.throw(_("Technical and commercial bid opening has already been completed for this RFQ."))
	if not opening.get("todo"):
		frappe.throw(
			_("There is no open bid-opening ToDo assigned to you for this RFQ.")
		)

	result = open_supplier_quotations(
		rfq_name,
		stage=stage or opening.get("opening_stage"),
		todo_name=opening.get("todo").name,
	)
	return result or {
		"stage": opening.get("opening_stage"),
		"next_stage": opening.get("opening_stage"),
		"opened": 0,
		"waiting_for_quorum": True,
	}


@frappe.whitelist()
def get_opened_technical_bid_documents(rfq_name):
	if not can_view_opened_technical_bids(rfq_name):
		frappe.throw(_("Only committee members and purchase managers can view opened technical bid documents."))

	stage = get_supplier_quotation_opening_stage(rfq_name)
	if stage == "technical":
		frappe.throw(_("Technical bids for {0} have not been opened by the committee yet.").format(rfq_name))

	if not frappe.db.exists("DocType", "Vendor Supplier Quotation Technical Bid"):
		return []

	return frappe.db.sql(
		"""
			SELECT
				DISTINCT sq.name AS supplier_quotation,
				sq.supplier,
				doc.document_name,
				doc.file_url
			FROM `tabSupplier Quotation` sq
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			JOIN `tabVendor Supplier Quotation Technical Bid` doc
				ON doc.parent = sq.name
				AND doc.parenttype = 'Supplier Quotation'
				AND doc.parentfield = 'technical_bid_docs'
			WHERE sqi.request_for_quotation = %(rfqname)s
			  AND sq.docstatus = 1
			  AND sq.submission_status IN (%(technical_opened)s, %(commercial_opened)s)
			  AND IFNULL(doc.file_url, '') != ''
			ORDER BY sq.supplier, sq.name, doc.idx
		""",
		{
			"rfqname": rfq_name,
			"technical_opened": TECHNICAL_OPENED,
			"commercial_opened": COMMERCIAL_OPENED,
		},
		as_dict=1,
	)


@frappe.whitelist()
def download_technical_bid_document(rfq_name, file_url):
	if not can_view_opened_technical_bids(rfq_name):
		frappe.throw(_("Only committee members and purchase managers can view opened technical bid documents."))

	stage = get_supplier_quotation_opening_stage(rfq_name)
	if stage == "technical":
		frappe.throw(_("Technical bids for {0} have not been opened by the committee yet.").format(rfq_name))

	allowed = frappe.db.sql(
		"""
			SELECT doc.document_name
			FROM `tabVendor Supplier Quotation Technical Bid` doc
			JOIN `tabSupplier Quotation` sq ON doc.parent = sq.name
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			WHERE sqi.request_for_quotation = %(rfqname)s
			  AND doc.parenttype = 'Supplier Quotation'
			  AND doc.parentfield = 'technical_bid_docs'
			  AND doc.file_url = %(file_url)s
			  AND sq.docstatus = 1
			  AND sq.submission_status IN (%(technical_opened)s, %(commercial_opened)s)
			LIMIT 1
		""",
		{
			"rfqname": rfq_name,
			"file_url": file_url,
			"technical_opened": TECHNICAL_OPENED,
			"commercial_opened": COMMERCIAL_OPENED,
		},
		as_dict=1,
	)
	if not allowed:
		frappe.throw(_("This file is not an opened technical bid document for {0}.").format(rfq_name))

	if file_url.startswith("/private/files/"):
		file_path = os.path.join(get_files_path(is_private=1), file_url.split("/private/files/", 1)[1])
	elif file_url.startswith("/files/"):
		file_path = os.path.join(get_files_path(), file_url.split("/files/", 1)[1])
	else:
		frappe.throw(_("Unsupported file path."))

	if not os.path.exists(file_path):
		frappe.throw(_("The requested bid document file was not found."))

	with open(file_path, "rb") as bid_file:
		frappe.local.response.filename = allowed[0].document_name or os.path.basename(file_path)
		frappe.local.response.filecontent = bid_file.read()
		frappe.local.response.type = "download"


def reset_opening_todos_for_commercial_stage(rfq_name):
    frappe.db.sql(
        """
            UPDATE `tabToDo`
            SET status = 'Open',
                description = CONCAT('Request for Quotation No: ', reference_name, ' Commercial Bid Opening')
            WHERE reference_type = 'Request for Quotation'
              AND reference_name = %(rfqname)s
        """,
        {"rfqname": rfq_name},
    )


def open_rfq_supplier_quotations(rfq_name, stage):
    from_status = SEALED if stage == "technical" else TECHNICAL_OPENED
    to_status = TECHNICAL_OPENED if stage == "technical" else COMMERCIAL_OPENED

    sqis = frappe.db.sql(
        """ 
			SELECT 
				distinct sqi.parent as sq
			FROM 
				`tabSupplier Quotation Item` as sqi
			WHERE
				sqi.request_for_quotation =  %(rfqname)s;""",
        {"rfqname": rfq_name},
        as_dict=1,
    )

    for sqi in sqis:
        supplierquotation = frappe.get_doc("Supplier Quotation", sqi.sq)
        if supplierquotation.docstatus == 1 and supplierquotation.submission_status == from_status:
            frappe.db.set_value(
                "Supplier Quotation",
                supplierquotation.name,
                "submission_status",
                to_status,
                update_modified=False,
            )


def send_to_supplier(self):
    """Sends RFQ mail to involved suppliers."""
    for rfq_supplier in self.suppliers:
        if rfq_supplier.email_id is not None and rfq_supplier.send_email:
            self.validate_email_id(rfq_supplier)

            # make new user if required
            update_password_link, contact = self.update_supplier_contact(
                rfq_supplier, self.get_link()
            )

            self.update_supplier_part_no(rfq_supplier.supplier)
            self.supplier_rfq_mail(rfq_supplier, update_password_link, self.get_link())
            rfq_supplier.email_sent = 1
            if not rfq_supplier.contact:
                rfq_supplier.contact = contact
            rfq_supplier.save()

    if not skip_supplier_quotation_opening_by_committee(self.name):
        create_quote_or_bid_opening(self)


# End Navari


@frappe.whitelist()
def create_supplier_quotation_override(doc):
    if isinstance(doc, str):
        doc = json.loads(doc)

    try:
        # Navari (check for multiple sqs && closing date and time)
        if not allow_multiple_supplier_quotations_from_portal(
            doc.get("supplier"), doc.get("name")
        ):
            frappe.throw(
                _(
                    "Supplier Quotation for Request for Quotation {0} already submitted".format(
                        doc.get("name")
                    )
                )
            )
        closing_datetime = "%s %s" % (doc.get("closing_date"), doc.get("closing_time"))
        if get_datetime() > get_datetime(closing_datetime):
            frappe.throw(
                _(
                    "Submission Closing Date and Time {0} has already passed".format(
                        closing_datetime
                    )
                )
            )
            # End Navari

        sq_doc = frappe.get_doc(
            {
                "doctype": "Supplier Quotation",
                "supplier": doc.get("supplier"),
                "terms": doc.get("terms"),
                "company": doc.get("company"),
                "currency": doc.get("currency")
                or get_party_account_currency(
                    "Supplier", doc.get("supplier"), doc.get("company")
                ),
                "buying_price_list": doc.get("buying_price_list")
                or frappe.db.get_value("Buying Settings", None, "buying_price_list"),
            }
        )
        request_for_quotation.add_items(sq_doc, doc.get("supplier"), doc.get("items"))
        sq_doc.flags.ignore_permissions = True
        sq_doc.run_method("set_missing_values")
        # Navari set submission status to pending
        if not skip_supplier_quotation_opening_by_committee(doc.get("name")):
            sq_doc.submission_status = "Pending"
            # End Navari
        sq_doc.save()
        frappe.msgprint(_("Supplier Quotation {0} created").format(sq_doc.name))
        return sq_doc.name
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Create Supplier Quotation failed")
        raise


@frappe.whitelist()
def get_opening_stage(rfq_name):
    stage = get_supplier_quotation_opening_stage(rfq_name)
    labels = {
        "technical": _("Open Technical Bids"),
        "commercial": _("Open Commercial Bids"),
        "complete": _("Bids Opened"),
    }
    return {"stage": stage, "label": labels.get(stage)}


@frappe.whitelist()
def open_supplier_quotations(rfq_name, stage=None, todo_name=None):
    if not check_rfq_opening_date_and_time(rfq_name):
        frappe.throw(_("Quote or bid opening is only allowed on or after the closing date and time."))
    opening_stage = get_supplier_quotation_opening_stage(rfq_name)
    if opening_stage == "complete":
        frappe.throw(_("Supplier quotations for {0} have already been opened.").format(rfq_name))
    if stage and stage != opening_stage:
        frappe.throw(_("The current opening stage for {0} is {1}.").format(rfq_name, opening_stage))

    received_sqs_for_rfq = count_of_received_supplier_quotations_for_rfq(rfq_name)
    minimum_expected_quotes_for_rfq = cint(get_minimum_expected_quotes_for_rfq(rfq_name) or 0)
    if received_sqs_for_rfq < minimum_expected_quotes_for_rfq:
        message = _(
            "The received supplier quote(s) for {0} is {1}, which is less than the expected number of {2} quotes".format(
                rfq_name, received_sqs_for_rfq, minimum_expected_quotes_for_rfq
            )
        )
        frappe.throw(message)

    close_current_opening_todo(todo_name, rfq_name)
    opened_quote_or_bid_todos = count_of_opened_quote_or_bid_todos(rfq_name)
    minimum_no_of_members_needed_to_open_sqs = (
        get_minimum_no_of_members_needed_to_open_sqs(rfq_name)
    )

    if opened_quote_or_bid_todos >= minimum_no_of_members_needed_to_open_sqs:
        open_rfq_supplier_quotations(rfq_name, opening_stage)
        if opening_stage == "technical":
            reset_opening_todos_for_commercial_stage(rfq_name)
            frappe.msgprint(
                _("{0} Supplier Quotations technical bids opened. Commercial bids remain sealed.").format(received_sqs_for_rfq)
            )
            return {"stage": "technical", "next_stage": "commercial", "opened": received_sqs_for_rfq}

        frappe.msgprint(
            _("{0} Supplier Quotations commercial bids opened. Supplier quotations are now visible.").format(received_sqs_for_rfq)
        )
        return {"stage": "commercial", "next_stage": "complete", "opened": received_sqs_for_rfq}
