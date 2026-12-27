# Copyright (c) 2026, RFQ Opening Process and Contributors
# License: GNU General Public License (v3)

import frappe
from frappe.utils import get_datetime, now_datetime


def execute():
	"""Re-seal quotations linked to RFQs whose opening time has not arrived."""
	if not frappe.db.has_column("Supplier Quotation", "submission_status"):
		return
	if not frappe.db.has_column("Request for Quotation", "closing_date"):
		return

	rows = frappe.db.sql(
		"""
		SELECT DISTINCT sq.name, rfq.closing_date, rfq.closing_time
		FROM `tabSupplier Quotation` sq
		INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
		INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = sqi.request_for_quotation
		WHERE sq.docstatus < 2
		  AND sq.submission_status = 'Open'
		  AND rfq.closing_date IS NOT NULL
		""",
		as_dict=1,
	)

	for row in rows:
		closing_time = row.closing_time or "23:59:59"
		closing_at = get_datetime(f"{row.closing_date} {closing_time}")
		if closing_at and now_datetime() < closing_at:
			frappe.db.set_value(
				"Supplier Quotation",
				row.name,
				"submission_status",
				"Pending",
				update_modified=False,
			)

	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.db.commit()
