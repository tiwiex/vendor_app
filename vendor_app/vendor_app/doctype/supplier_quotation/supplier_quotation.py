import frappe
from frappe.utils import cint, get_datetime, now_datetime


def _has_submission_status():
	return frappe.db.has_column("Supplier Quotation", "submission_status")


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


def _get_linked_rfq_names(doc):
	return sorted(
		{
			item.request_for_quotation
			for item in doc.get("items", [])
			if item.get("request_for_quotation")
		}
	)


def _rfq_is_not_closed(rfq_name):
	rfq = frappe.db.get_value(
		"Request for Quotation",
		rfq_name,
		["closing_date", "closing_time"],
		as_dict=True,
	)
	if not rfq or not rfq.closing_date:
		return False

	closing_time = rfq.closing_time or "23:59:59"
	return now_datetime() < get_datetime(f"{rfq.closing_date} {closing_time}")


def apply_sealed_status(doc, method=None):
	"""Keep RFQ-linked quotations sealed until committee opening.

	The upstream field defaults to Open. This guard prevents alternate creation
	paths from exposing prices before the RFQ closing time.
	"""
	if not _has_submission_status() or not _committee_opening_is_enabled():
		return

	linked_rfqs = _get_linked_rfq_names(doc)
	if not linked_rfqs:
		return

	if doc.get("submission_status") != "Open":
		doc.submission_status = doc.get("submission_status") or "Pending"
		return

	if doc.docstatus == 0 or any(_rfq_is_not_closed(rfq_name) for rfq_name in linked_rfqs):
		doc.submission_status = "Pending"


def get_permission_query_conditions(user=None):
	user = user or frappe.session.user
	if not _has_submission_status():
		return ""

	return "`tabSupplier Quotation`.submission_status = 'Open'"


def has_permission(doc, ptype="read", user=None):
	user = user or frappe.session.user
	if ptype not in ("read", "print", "email", "export"):
		return None
	if user == "Administrator":
		return None
	if not _has_submission_status():
		return None
	if doc.get("submission_status") == "Open":
		return None

	return False
