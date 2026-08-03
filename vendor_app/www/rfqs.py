# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from frappe.utils import formatdate, get_datetime, getdate, now_datetime
from vendor_app.utils.supplier_portal import get_unique_supplier_for_user


def get_context(context):
	context.no_cache = 1
	
	# Get supplier for current user
	supplier = get_supplier()
	if not supplier:
		frappe.throw(_("No supplier found for this user"), frappe.PermissionError)
	
	context.supplier = supplier
	context.pathname = "rfqs"
	
	# Get all RFQs for this supplier
	rfqs = get_rfqs_for_supplier(supplier)
	context.rfqs = rfqs
	context.rfq_total_count = len(rfqs)
	context.rfq_open_count = len([r for r in rfqs if not r.get("is_expired") and not r.get("submitted_quotation_name")])
	context.rfq_submitted_count = len([r for r in rfqs if r.get("submitted_quotation_name")])
	context.rfq_closed_count = len([r for r in rfqs if r.get("is_expired")])
	
	# Get pending count for sidebar
	context.pending_rfq_count = len([r for r in rfqs if r.get("quote_status") == "Pending"])
	
	context.title = _("Request for Quotations")


def get_supplier():
	"""Get the single supplier linked to current portal user."""
	return get_unique_supplier_for_user()


def get_rfqs_for_supplier(supplier):
	"""Get all RFQs assigned to supplier"""
	rfq_title_select = "rfq.rfq_title," if frappe.db.has_column("Request for Quotation", "rfq_title") else "NULL AS rfq_title,"
	rfqs = frappe.db.sql(f"""
		SELECT 
			rfq.name,
			{rfq_title_select}
			rfq.transaction_date,
			rfq.closing_date,
			rfq.closing_time,
			rfq.status,
			rfq.company,
			rfq.message_for_supplier,
			rfq_sup.quote_status,
			rfq_sup.email_sent
		FROM 
			`tabRequest for Quotation` rfq
		INNER JOIN 
			`tabRequest for Quotation Supplier` rfq_sup
		ON 
			rfq.name = rfq_sup.parent
		WHERE 
			rfq_sup.supplier = %(supplier)s
			AND rfq.docstatus = 1
			AND rfq.status != 'Cancelled'
		ORDER BY 
			rfq.transaction_date DESC, rfq.creation DESC
	""", {"supplier": supplier}, as_dict=1)
	
	workflow_state_select = ", sq.workflow_state" if frappe.db.has_column("Supplier Quotation", "workflow_state") else ", NULL AS workflow_state"
	submission_status_select = ", sq.submission_status" if frappe.db.has_column("Supplier Quotation", "submission_status") else ", NULL AS submission_status"

	# Format dates and get items
	from urllib.parse import quote
	for rfq in rfqs:
		rfq_name = str(rfq.name)  # Ensure it's a string
		rfq.formatted_date = _format_date_display(rfq.transaction_date)
		rfq.closing_display = _format_closing_display(rfq.closing_date, rfq.closing_time)
		rfq.closing_relative = _format_closing_relative(rfq.closing_date, rfq.closing_time)
		rfq.is_expired = False
		if rfq.closing_date:
			closing_time = rfq.closing_time or "23:59:59"
			rfq.is_expired = now_datetime() > get_datetime(f"{rfq.closing_date} {closing_time}")
		# Keep the item available for detail context, but never use it as the RFQ title.
		first_item = frappe.get_all("Request for Quotation Item", 
			filters={"parent": rfq_name}, 
			fields=["item_name"], 
			limit=1)
		rfq.first_item_name = first_item[0].item_name if first_item else ""
		rfq.display_title = rfq.rfq_title or ""
		# Create URL-encoded link for this RFQ - ensure each RFQ gets its own URL
		rfq.detail_url = "/rfq_detail?name=" + quote(rfq_name, safe='')

		# Get supplier quotation activity for this RFQ if it exists
		quotation = frappe.db.sql(f"""
			SELECT DISTINCT
				sq.name,
				sq.docstatus{workflow_state_select}{submission_status_select}
			FROM
				`tabSupplier Quotation Item` sqi,
				`tabSupplier Quotation` sq
			WHERE
				sq.supplier = %(supplier)s
				AND sqi.request_for_quotation = %(rfq)s
				AND sqi.parent = sq.name
				AND sq.docstatus < 2
			ORDER BY
				sq.docstatus DESC,
				sq.creation DESC
			LIMIT 1
		""", {"supplier": supplier, "rfq": rfq_name}, as_dict=1)

		rfq.submitted_quotation_name = None
		rfq.submitted_quotation_url = None
		rfq.submitted_quotation_workflow_state = None
		rfq.draft_quotation_name = None
		rfq.draft_quotation_url = None
		if quotation and quotation[0].docstatus == 1:
			rfq.submitted_quotation_name = quotation[0].name
			rfq.submitted_quotation_url = "/supplier_quotation_detail?name=" + quote(quotation[0].name, safe='')
			rfq.submitted_quotation_workflow_state = quotation[0].submission_status or quotation[0].workflow_state
		elif quotation and quotation[0].docstatus == 0:
			rfq.draft_quotation_name = quotation[0].name
			rfq.draft_quotation_url = rfq.detail_url + "&draft=" + quote(quotation[0].name, safe='')
	
	return rfqs


def _format_closing_display(closing_date, closing_time=None):
	if not closing_date:
		return ""
	time_value = closing_time or "23:59:59"
	closing_dt = get_datetime(f"{closing_date} {time_value}")
	return closing_dt.strftime("%A, %d %B at %H:%M")


def _format_date_display(value):
	if not value:
		return ""
	return get_datetime(value).strftime("%A, %d %B")


def _format_closing_relative(closing_date, closing_time=None):
	if not closing_date:
		return ""
	time_value = closing_time or "23:59:59"
	closing_dt = get_datetime(f"{closing_date} {time_value}")
	now_dt = now_datetime()
	if closing_dt < now_dt:
		return _("Closed")
	days = (getdate(closing_date) - getdate(now_dt)).days
	if days <= 0:
		return _("Closes today")
	if days == 1:
		return _("1 day to go")
	return _("{0} days to go").format(days)
