# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _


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
	validate_rfq_technical_evaluation_threshold(doc)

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
