# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import datetime

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, get_time, getdate, now_datetime
from erpnext.setup.utils import get_exchange_rate


RFQ_REQUEST_MODES = {"Quotation Only", "Staged RFP", "Double Envelope"}


def get_suppliers_for_user(user=None):
	"""Return Suppliers explicitly linked to a portal user."""
	user = user or frappe.session.user
	if not user or user == "Guest":
		return []

	return frappe.db.sql_list(
		"""
		SELECT DISTINCT parent
		FROM `tabPortal User`
		WHERE parenttype = 'Supplier'
		  AND user = %s
		ORDER BY parent
		""",
		(user,),
	)


def get_unique_supplier_for_user(user=None):
	"""Resolve the current portal user to one Supplier, or fail loudly."""
	suppliers = get_suppliers_for_user(user)
	if not suppliers:
		return None
	if len(suppliers) > 1:
		frappe.throw(
			_(
				"This portal user is linked to multiple Suppliers: {0}. Please keep one Supplier Portal User link only."
			).format(", ".join(suppliers)),
			frappe.PermissionError,
		)
	return suppliers[0]


def validate_user_can_act_for_supplier(supplier, user=None):
	"""Validate a portal action is for the user's single linked Supplier."""
	linked_supplier = get_unique_supplier_for_user(user)
	if not linked_supplier or linked_supplier != supplier:
		frappe.throw(
			_("You don't have permission to act for supplier {0}").format(supplier),
			frappe.PermissionError,
		)
	return linked_supplier


def validate_unique_supplier_portal_users(doc, method=None):
	"""Prevent one portal user being linked to multiple Supplier records."""
	users = [row.user for row in (doc.get("portal_users") or []) if row.user]
	duplicate_rows = sorted({user for user in users if users.count(user) > 1})
	if duplicate_rows:
		frappe.throw(
			_("A portal user can only be listed once on this Supplier: {0}").format(", ".join(duplicate_rows))
		)

	for user in users:
		other_suppliers = frappe.db.sql_list(
			"""
			SELECT DISTINCT parent
			FROM `tabPortal User`
			WHERE parenttype = 'Supplier'
			  AND user = %s
			  AND parent != %s
			ORDER BY parent
			""",
			(user, doc.name),
		)
		if other_suppliers:
			frappe.throw(
				_("Portal user {0} is already linked to Supplier(s): {1}").format(
					frappe.bold(user), ", ".join(other_suppliers)
				)
			)


def get_duplicate_supplier_portal_users():
	"""Return portal users linked to more than one Supplier."""
	rows = frappe.db.sql(
		"""
		SELECT user, parent
		FROM `tabPortal User`
		WHERE parenttype = 'Supplier'
		  AND COALESCE(user, '') != ''
		ORDER BY user, parent
		""",
		as_dict=1,
	)

	by_user = {}
	for row in rows:
		by_user.setdefault(row.user, set()).add(row.parent)

	return [
		{"user": user, "suppliers": sorted(suppliers), "supplier_count": len(suppliers)}
		for user, suppliers in sorted(by_user.items())
		if len(suppliers) > 1
	]


def validate_unique_rfq_supplier_emails(doc, method=None):
	"""Prevent one RFQ invitation email from representing multiple suppliers."""
	validate_rfq_request_mode(doc)
	validate_rfq_technical_evaluation_threshold(doc)
	apply_rfq_readable_exchange_rate(doc)
	validate_rfq_submission_deadline(doc)

	email_to_suppliers = {}
	for row in doc.get("suppliers") or []:
		email = (row.email_id or "").strip().lower()
		if not email:
			continue
		email_to_suppliers.setdefault(email, set()).add(row.supplier)

	duplicates = {email: sorted(suppliers) for email, suppliers in email_to_suppliers.items() if len(suppliers) > 1}
	if duplicates:
		messages = ["{0}: {1}".format(email, ", ".join(suppliers)) for email, suppliers in sorted(duplicates.items())]
		frappe.throw(
			_("Each RFQ supplier must have a unique invitation email. Please fix duplicate email addresses: {0}").format(
				"; ".join(messages)
			)
		)


def validate_rfq_technical_evaluation_threshold(doc):
	if not hasattr(doc, "technical_evaluation_threshold"):
		return
	threshold = doc.technical_evaluation_threshold
	if threshold in (None, ""):
		doc.technical_evaluation_threshold = 60
		return
	threshold = float(threshold)
	if threshold <= 0 or threshold > 100:
		frappe.throw(_("Technical Evaluation Threshold must be greater than 0 and not more than 100."))


def validate_rfq_request_mode(doc):
	if not hasattr(doc, "rfq_request_mode"):
		return
	mode = (doc.rfq_request_mode or "").strip()
	if not mode:
		frappe.throw(_("Select an RFQ Request Mode before saving this RFQ."))
	if mode not in RFQ_REQUEST_MODES:
		frappe.throw(_("RFQ Request Mode must be one of: {0}.").format(", ".join(sorted(RFQ_REQUEST_MODES))))


def validate_rfq_submission_deadline(doc):
	if not _is_submit_action(doc):
		return
	closing_datetime = get_rfq_closing_datetime(doc.get("closing_date"), doc.get("closing_time"))
	if not closing_datetime:
		return
	if closing_datetime <= now_datetime():
		frappe.throw(
			_("Closing Date and Time must be in the future before this RFQ can be submitted.")
		)


def apply_rfq_readable_exchange_rate(doc):
	if not hasattr(doc, "currency"):
		return
	company_currency = frappe.get_cached_value("Company", doc.company, "default_currency") if doc.company else None
	if not doc.currency or not company_currency or doc.currency == company_currency:
		if hasattr(doc, "rfq_readable_exchange_rate"):
			doc.rfq_readable_exchange_rate = flt(doc.get("rfq_readable_exchange_rate") or 1.0)
		if hasattr(doc, "conversion_rate"):
			doc.conversion_rate = 1.0
		if hasattr(doc, "plc_conversion_rate"):
			doc.plc_conversion_rate = 1.0
		return

	readable_rate = flt(doc.get("rfq_readable_exchange_rate"))
	if readable_rate <= 0:
		internal_rate = flt(doc.get("conversion_rate"))
		readable_rate = (1 / internal_rate) if internal_rate > 0 else 0
	if readable_rate == 1.0:
		internal_rate = flt(doc.get("conversion_rate"))
		if internal_rate and internal_rate != 1.0:
			readable_rate = 1 / internal_rate
		else:
			fetched_rate = flt(get_exchange_rate(doc.currency, company_currency, doc.get("transaction_date")))
			readable_rate = (1 / fetched_rate) if fetched_rate else readable_rate
	if readable_rate <= 0:
		frappe.throw(_("Enter a valid Exchange Rate greater than zero."))

	doc.rfq_readable_exchange_rate = readable_rate
	internal_rate = 1 / readable_rate
	if hasattr(doc, "conversion_rate"):
		doc.conversion_rate = internal_rate
	if hasattr(doc, "plc_conversion_rate"):
		doc.plc_conversion_rate = internal_rate


def get_rfq_closing_datetime(closing_date, closing_time=None):
	if not closing_date:
		return None
	closing_date = getdate(closing_date)
	if isinstance(closing_time, datetime.timedelta):
		closing_time = (datetime.datetime.min + closing_time).time()
	elif isinstance(closing_time, str) and closing_time.strip():
		closing_time = get_time(closing_time)
	elif not closing_time:
		closing_time = datetime.time(23, 59, 59)
	return get_datetime(datetime.datetime.combine(closing_date, closing_time))


def _is_submit_action(doc):
	return getattr(doc, "_action", None) == "submit" or bool(getattr(getattr(doc, "flags", None), "in_submit", False))
