import frappe


COMMITTEE_ROLES = ("Vendor Bid Opening Committee", "Vendor User Switcher")


def execute():
	"""Ensure bid-opening committee members can access C&P Console and switch-user testing."""
	if not frappe.db.exists("DocType", "Committee Member") or not frappe.db.exists("DocType", "User Signature"):
		return

	for role in COMMITTEE_ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role}).insert(ignore_permissions=True)

	user_signatures = frappe.get_all(
		"Committee Member",
		filters={"user_id": ["!=", ""]},
		fields=["user_id"],
		pluck="user_id",
	)
	users = {
		frappe.db.get_value("User Signature", user_signature, "user")
		for user_signature in user_signatures
	}
	users.discard(None)
	users.discard("")

	for user in sorted(users):
		if not frappe.db.exists("User", user):
			continue
		doc = frappe.get_doc("User", user)
		doc.add_roles(*COMMITTEE_ROLES)

	frappe.db.commit()
