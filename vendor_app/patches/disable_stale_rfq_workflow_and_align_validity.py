# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe
from frappe.utils import getdate


def execute():
	"""Retire the old vendor_app SQ workflow and align SQ validity with RFQ closing dates."""
	for workflow in ("Supplier Quotation Sealed Bid", "Supplier Quotation Portal Submission"):
		if frappe.db.exists("Workflow", workflow):
			frappe.db.set_value("Workflow", workflow, "is_active", 0, update_modified=False)

	if (
		frappe.db.has_column("Supplier Quotation", "valid_till")
		and frappe.db.has_column("Request for Quotation", "closing_date")
	):
		rows = frappe.db.sql(
			"""
			SELECT DISTINCT sq.name, sq.valid_till, sq.transaction_date, rfq.closing_date
			FROM `tabSupplier Quotation` sq
			INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
			INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = sqi.request_for_quotation
			WHERE sq.docstatus < 2
			  AND rfq.closing_date IS NOT NULL
			""",
			as_dict=1,
		)
		for row in rows:
			if not row.valid_till or getdate(row.valid_till) <= getdate(row.transaction_date):
				frappe.db.set_value(
					"Supplier Quotation",
					row.name,
					"valid_till",
					row.closing_date,
					update_modified=False,
				)

	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.db.commit()
