# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from frappe.utils import formatdate
from vendor_app.utils.supplier_portal import get_unique_supplier_for_user


def get_context(context):
	context.no_cache = 1
	
	# Get supplier for current user
	supplier = get_supplier()
	if not supplier:
		frappe.throw(_("No supplier found for this user"), frappe.PermissionError)
	
	context.supplier = supplier
	context.pathname = "supplier_quotations"
	
	# Get all supplier quotations for this supplier
	supplier_quotations = get_supplier_quotations_for_supplier(supplier)
	context.supplier_quotations = supplier_quotations
	context.quotation_total_count = len(supplier_quotations)
	context.quotation_draft_count = len([q for q in supplier_quotations if q.get("is_draft")])
	context.quotation_submitted_count = len([q for q in supplier_quotations if q.get("is_submitted")])
	context.quotation_opening_count = len([
		q for q in supplier_quotations
		if q.get("display_status") in ("Sealed", "Technical Opened", "Commercial Opened", "Open")
	])
	
	context.title = _("Supplier Quotation")


def get_supplier():
	"""Get the single supplier linked to current portal user."""
	return get_unique_supplier_for_user()


def get_supplier_quotations_for_supplier(supplier):
	"""Get all supplier quotations for supplier"""
	workflow_state_select = ", workflow_state" if frappe.db.has_column("Supplier Quotation", "workflow_state") else ", NULL AS workflow_state"
	submission_status_select = ", submission_status" if frappe.db.has_column("Supplier Quotation", "submission_status") else ", NULL AS submission_status"

	supplier_quotations = frappe.db.sql(f"""
		SELECT 
			name,
			status,
			transaction_date,
			grand_total,
			currency,
			company,
			docstatus{workflow_state_select}{submission_status_select}
		FROM 
			`tabSupplier Quotation`
		WHERE 
			supplier = %(supplier)s
			AND docstatus < 2
		ORDER BY 
			transaction_date DESC, creation DESC
		LIMIT 100
	""", {"supplier": supplier}, as_dict=1)
	
	# Format data
	for q in supplier_quotations:
		q.formatted_date = formatdate(q.transaction_date)
		
		q.formatted_amount = frappe.format_value(
			q.grand_total,
			{"fieldtype": "Currency", "options": q.currency},
			currency=q.currency
		)

		q.is_submitted = q.docstatus == 1
		q.is_draft = q.docstatus == 0
		# Use workflow_state if available, otherwise use docstatus
		q.display_status = q.submission_status or q.workflow_state or ("Draft" if q.docstatus == 0 else "Submitted")
		# Get first item name for display
		first_item = frappe.get_all("Supplier Quotation Item",
			filters={"parent": q.name},
			fields=["item_name"],
			limit=1)
		q.first_item_name = first_item[0].item_name if first_item else ""
		
		# Get RFQ reference from Supplier Quotation Item
		rfq_item = frappe.get_all("Supplier Quotation Item",
			filters={"parent": q.name},
			fields=["request_for_quotation"],
			limit=1)
		q.rfq_reference = rfq_item[0].request_for_quotation if rfq_item and rfq_item[0].request_for_quotation else None
	
	return supplier_quotations
