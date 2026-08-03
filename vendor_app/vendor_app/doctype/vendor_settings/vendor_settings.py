# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


VENDOR_USER_ROLE_FIELDS = {
	"Vendor C&P Officer": "cp_officer",
	"Vendor Evaluator": "evaluator",
	"Vendor Bid Opening Committee": "bid_opening_committee",
	"Vendor Bid Unsealer": "bid_unsealer",
	"Vendor User Switcher": "user_switcher",
	"Requisition Approver": "requisition_approver",
	"Vendor Registration Approver": "registration_approver",
}


class VendorSettings(Document):
	def on_update(self):
		self._apply_user_role_access()

	def _apply_user_role_access(self):
		if not self._table_exists("Vendor User Role Access"):
			return
		managed_roles = set(VENDOR_USER_ROLE_FIELDS)
		for row in self.user_role_access or []:
			if not row.user or not frappe.db.exists("User", row.user):
				continue
			for role, fieldname in VENDOR_USER_ROLE_FIELDS.items():
				should_have = bool(row.get(fieldname))
				existing = frappe.db.exists("Has Role", {"parent": row.user, "role": role})
				if should_have and not existing:
					frappe.get_doc({
						"doctype": "Has Role",
						"parent": row.user,
						"parenttype": "User",
						"parentfield": "roles",
						"role": role,
					}).insert(ignore_permissions=True)
				elif not should_have and existing:
					frappe.delete_doc("Has Role", existing, ignore_permissions=True, force=True)
			frappe.clear_cache(user=row.user)

	def _table_exists(self, doctype_name):
		try:
			return bool(frappe.db.table_exists(doctype_name))
		except Exception:
			return False


@frappe.whitelist()
def setup_vendor_access_control():
	from vendor_app.patches.setup_vendor_permission_manager import execute

	execute()
	return {"status": "success", "message": "Vendor access control setup complete."}


@frappe.whitelist()
def sync_vendor_console_users(add_only=1):
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "user_role_access"):
		return {"added": 0}
	access_roles = _get_console_access_roles(settings)
	existing = {row.user: row for row in (settings.user_role_access or []) if row.user}
	users = frappe.db.sql(
		"""
		SELECT DISTINCT hr.parent AS user
		FROM `tabHas Role` hr
		JOIN `tabUser` u ON u.name = hr.parent
		WHERE hr.role IN %(roles)s
		  AND u.enabled = 1
		  AND u.user_type = 'System User'
		ORDER BY u.full_name, u.name
		""",
		{"roles": tuple(access_roles)},
		as_dict=True,
	)
	added = 0
	seen = set()
	for item in users:
		user = item.user
		seen.add(user)
		row = existing.get(user)
		if not row:
			row = settings.append("user_role_access", {"user": user})
			added += 1
		roles = {r.role for r in frappe.get_all("Has Role", filters={"parent": user}, fields=["role"])}
		matched_roles = sorted(access_roles.intersection(roles))
		if hasattr(row, "access_roles"):
			row.access_roles = ", ".join(matched_roles)
		for role, fieldname in VENDOR_USER_ROLE_FIELDS.items():
			row.set(fieldname, 1 if role in roles else 0)
	if not int(add_only or 0):
		settings.set("user_role_access", [row for row in (settings.user_role_access or []) if row.user in seen])
	settings.flags.ignore_version = True
	settings.save(ignore_permissions=True)
	frappe.db.commit()
	return {"added": added, "roles": sorted(access_roles)}


def _get_console_access_roles(settings):
	roles = set(VENDOR_USER_ROLE_FIELDS)
	roles.update({"System Manager", "Purchase Manager", "Purchase User", "Ingentia User Switcher"})
	for row in settings.get("console_permissions") or []:
		for fieldname in (
			"allowed_roles",
			"create_roles",
			"edit_roles",
			"manage_roles",
			"switch_user_roles",
			"open_bid_roles",
		):
			roles.update(_split_roles(row.get(fieldname)))
	return {role for role in roles if role and frappe.db.exists("Role", role)}


def _split_roles(value):
	if not value:
		return set()
	return {role.strip() for role in str(value).replace("\n", ",").split(",") if role.strip()}
