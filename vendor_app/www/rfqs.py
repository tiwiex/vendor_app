# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from frappe.utils import formatdate, getdate, nowdate
from erpnext.controllers.website_list_for_contact import get_customers_suppliers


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
	
	# Get pending count for sidebar
	context.pending_rfq_count = len([r for r in rfqs if r.get("quote_status") == "Pending"])
	
	context.title = _("Request for Quotations")


def get_supplier():
	"""Get supplier linked to current user"""
	customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
	return suppliers[0] if suppliers else None


def get_rfqs_for_supplier(supplier):
	"""Get all RFQs assigned to supplier"""
	rfqs = frappe.db.sql("""
		SELECT 
			rfq.name,
			rfq.transaction_date,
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
	
	# Format dates and get items
	from urllib.parse import quote
	for rfq in rfqs:
		rfq_name = str(rfq.name)  # Ensure it's a string
		rfq.formatted_date = formatdate(rfq.transaction_date)
		rfq.is_expired = getdate(rfq.transaction_date) < getdate(nowdate()) - frappe.utils.relativedelta(days=30)
		# Get first item name for display
		first_item = frappe.get_all("Request for Quotation Item", 
			filters={"parent": rfq_name}, 
			fields=["item_name"], 
			limit=1)
		rfq.first_item_name = first_item[0].item_name if first_item else ""
		# Create URL-encoded link for this RFQ - ensure each RFQ gets its own URL
		rfq.detail_url = "/rfq_detail?name=" + quote(rfq_name, safe='')
		
		# Get submitted quotation for this RFQ if exists
		submitted_quotation = frappe.db.sql("""
			SELECT DISTINCT
				sq.name,
				sq.workflow_state
			FROM
				`tabSupplier Quotation Item` sqi,
				`tabSupplier Quotation` sq
			WHERE
				sq.supplier = %(supplier)s
				AND sqi.request_for_quotation = %(rfq)s
				AND sqi.parent = sq.name
				AND sq.docstatus = 1
			ORDER BY
				sq.creation DESC
			LIMIT 1
		""", {"supplier": supplier, "rfq": rfq_name}, as_dict=1)
		
		if submitted_quotation:
			rfq.submitted_quotation_name = submitted_quotation[0].name
			rfq.submitted_quotation_url = "/supplier_quotation_detail?name=" + quote(submitted_quotation[0].name, safe='')
			rfq.submitted_quotation_workflow_state = submitted_quotation[0].workflow_state
		else:
			rfq.submitted_quotation_name = None
			rfq.submitted_quotation_url = None
			rfq.submitted_quotation_workflow_state = None
	
	return rfqs

