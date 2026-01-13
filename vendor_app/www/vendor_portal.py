# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _


def get_context(context):
	context.no_cache = 1
	context.title = _("Vendor Portal")
	
	# Get supplier for current user
	from erpnext.controllers.website_list_for_contact import get_customers_suppliers
	
	customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
	supplier = suppliers[0] if suppliers else None
	
	context.supplier = supplier
	
	# Get statistics
	if supplier:
		# Count RFQs
		rfq_count = frappe.db.count("Request for Quotation Supplier", {
			"supplier": supplier,
			"parent": ["in", frappe.db.get_all("Request for Quotation", {"docstatus": 1, "status": ["!=", "Cancelled"]}, pluck="name")]
		})
		
		# Count pending RFQs
		pending_rfq_count = frappe.db.count("Request for Quotation Supplier", {
			"supplier": supplier,
			"quote_status": "Pending",
			"parent": ["in", frappe.db.get_all("Request for Quotation", {"docstatus": 1, "status": ["!=", "Cancelled"]}, pluck="name")]
		})
		
		# Count quotations
		quotation_count = frappe.db.count("Supplier Quotation", {
			"supplier": supplier,
			"docstatus": ["<", 2]
		})
		
		context.rfq_count = rfq_count
		context.pending_rfq_count = pending_rfq_count
		context.quotation_count = quotation_count
	else:
		context.rfq_count = 0
		context.pending_rfq_count = 0
		context.quotation_count = 0
	
	context.pathname = "vendor_portal"

