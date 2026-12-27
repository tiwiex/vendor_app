import frappe
from frappe.utils import cint, get_datetime, now_datetime


def execute():
	"""Default RFQ-linked Supplier Quotations to sealed/Pending when committee opening is active."""
	if not frappe.db.has_column("Supplier Quotation", "submission_status"):
		return

	_set_submission_status_default()
	_reseal_future_rfq_quotations()
	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.db.commit()


def _set_submission_status_default():
	custom_field_name = "Supplier Quotation-submission_status"
	if frappe.db.exists("Custom Field", custom_field_name):
		frappe.db.set_value(
			"Custom Field",
			custom_field_name,
			{
				"default": "Pending",
				"allow_on_submit": 1,
			},
			update_modified=False,
		)


def _committee_opening_is_enabled():
	if not frappe.db.exists("DocType", "RFQ Opening Settings"):
		return False
	return not bool(
		cint(
			frappe.db.get_single_value(
				"RFQ Opening Settings", "skip_supplier_quotation_opening_by_committee"
			)
		)
	)


def _reseal_future_rfq_quotations():
	if not _committee_opening_is_enabled():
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
