# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Clear labels left behind by vendor_app's retired Supplier Quotation workflow."""
	if frappe.db.has_column("Supplier Quotation", "workflow_state"):
		frappe.db.sql(
			"""
			UPDATE `tabSupplier Quotation`
			SET workflow_state = NULL
			WHERE workflow_state IN ('Sealed', 'Technical Opened', 'Commercial Opened')
			"""
		)

	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.db.commit()
