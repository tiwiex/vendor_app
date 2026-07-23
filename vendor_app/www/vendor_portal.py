# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _


def get_context(context):
	context.no_cache = 1
	context.title = _("Vendor Portal")
	
	# Get supplier for current user
	from vendor_app.utils.supplier_portal import get_unique_supplier_for_user
	
	supplier = get_unique_supplier_for_user()
	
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

