import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.permissions import add_permission, setup_custom_perms, update_permission_property

from vendor_app.utils.cp_roles import CP_ROLE_FIELDS, LEGACY_ROLE_ALIASES


ROLE_PERMISSIONS = {
	"C&P Admin": {"read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "amend": 1, "delete": 1, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
	"C&P Officer": {"read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "amend": 1, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
	"C&P Approver": {"read": 1, "write": 1, "submit": 0, "report": 1, "print": 1, "email": 1},
	"C&P Requisition": {"read": 1, "write": 1, "create": 1, "submit": 1, "amend": 1, "report": 1, "print": 1, "email": 1},
}

CONSOLE_ROLE_UPDATES = {
	"dashboard": ["C&P Admin", "C&P Officer", "C&P Requisition", "C&P Approver", "C&P Evaluator", "C&P Committee", "C&P Unsealer", "C&P Switcher"],
	"requisitions": ["C&P Admin", "C&P Officer", "C&P Requisition", "C&P Approver"],
	"rfqs": ["C&P Admin", "C&P Officer", "C&P Committee", "C&P Unsealer"],
	"supplier-quotations": ["C&P Admin", "C&P Evaluator", "C&P Committee", "C&P Unsealer"],
	"purchase-orders": ["C&P Admin", "C&P Officer"],
	"vendor-registrations": ["C&P Admin", "C&P Officer", "C&P Registration Approver"],
	"suppliers": ["C&P Admin", "C&P Officer", "C&P Evaluator", "C&P Registration Approver"],
	"committee": ["C&P Admin", "C&P Officer", "C&P Committee", "C&P Unsealer"],
	"todos": ["C&P Admin", "C&P Committee", "C&P Unsealer"],
	"settings": ["C&P Admin"],
	"requirements": ["C&P Admin", "C&P Officer", "C&P Evaluator", "C&P Committee"],
	"action-log": ["C&P Admin"],
}


def execute():
	for role in CP_ROLE_FIELDS:
		ensure_role(role)
	create_department_field()
	grant_material_request_permissions()
	grant_vendor_settings_permissions()
	update_console_permissions()
	update_console_page_roles()
	migrate_legacy_role_holders()
	frappe.clear_cache()


def ensure_role(role_name):
	if frappe.db.exists("Role", role_name):
		return
	role = frappe.new_doc("Role")
	role.role_name = role_name
	role.desk_access = 1
	role.is_custom = 1
	role.insert(ignore_permissions=True)


def create_department_field():
	create_custom_fields(
		{
			"Material Request": [
				{
					"fieldname": "department",
					"label": "Department",
					"fieldtype": "Link",
					"options": "Department",
					"insert_after": "company",
					"in_list_view": 1,
					"in_standard_filter": 1,
				}
			]
		},
		update=True,
	)


def grant_vendor_settings_permissions():
	if not frappe.db.exists("Custom DocPerm", {"parent": "Vendor Settings", "role": "C&P Admin", "permlevel": 0}):
		add_permission("Vendor Settings", "C&P Admin", 0)
	for ptype in ("read", "write", "create", "print", "email", "share"):
		update_permission_property("Vendor Settings", "C&P Admin", 0, ptype, 1)


def grant_material_request_permissions():
	setup_custom_perms("Material Request")
	for role, perms in ROLE_PERMISSIONS.items():
		if not frappe.db.exists("Custom DocPerm", {"parent": "Material Request", "role": role, "permlevel": 0}):
			add_permission("Material Request", role, 0)
		for ptype, value in perms.items():
			update_permission_property("Material Request", role, 0, ptype, value)


def update_console_permissions():
	if not frappe.db.exists("DocType", "Vendor Settings"):
		return
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "console_permissions"):
		return
	changed = False
	for row in settings.console_permissions or []:
		roles = CONSOLE_ROLE_UPDATES.get(row.view_key) or []
		if not roles:
			continue
		for fieldname in ("allowed_roles",):
			merged = _merge_roles(row.get(fieldname), *roles)
			if merged != (row.get(fieldname) or ""):
				row.set(fieldname, merged)
				changed = True
		if row.view_key == "requisitions":
			for fieldname, extra in (
				("create_roles", ["C&P Admin", "C&P Officer", "C&P Requisition"]),
				("edit_roles", ["C&P Admin", "C&P Officer", "C&P Requisition", "C&P Approver"]),
				("manage_roles", ["C&P Admin", "C&P Approver"]),
			):
				merged = _merge_roles(row.get(fieldname), *extra)
				if merged != (row.get(fieldname) or ""):
					row.set(fieldname, merged)
					changed = True
		if row.view_key in {"rfqs", "purchase-orders", "suppliers"}:
			merged = _merge_roles(row.get("create_roles"), "C&P Admin", "C&P Officer")
			if merged != (row.get("create_roles") or ""):
				row.create_roles = merged
				changed = True
		if row.view_key in {"rfqs", "requisitions", "purchase-orders"}:
			for fieldname in ("allowed_roles", "create_roles", "edit_roles"):
				cleaned = _remove_roles(row.get(fieldname), "Purchase User")
				if cleaned != (row.get(fieldname) or ""):
					row.set(fieldname, cleaned)
					changed = True
		if row.view_key == "settings":
			merged = _merge_roles(row.get("manage_roles"), "C&P Admin")
			if merged != (row.get("manage_roles") or ""):
				row.manage_roles = merged
				changed = True
			merged = _merge_roles(row.get("switch_user_roles"), "C&P Admin", "C&P Switcher")
			merged = _remove_roles(merged, "Ingentia User Switcher")
			if merged != (row.get("switch_user_roles") or ""):
				row.switch_user_roles = merged
				changed = True
	if changed:
		settings.flags.ignore_version = True
		settings.save(ignore_permissions=True)


def update_console_page_roles():
	if not frappe.db.exists("Page", "cp-console"):
		return
	page = frappe.get_doc("Page", "cp-console")
	existing = {row.role for row in page.roles}
	changed = False
	for role in list(CP_ROLE_FIELDS) + ["Purchase Manager", "System Manager"]:
		if role not in existing and frappe.db.exists("Role", role):
			page.append("roles", {"role": role})
			changed = True
	if changed:
		page.save(ignore_permissions=True)


def migrate_legacy_role_holders():
	for new_role, legacy_role in LEGACY_ROLE_ALIASES.items():
		if not frappe.db.exists("Role", new_role) or not frappe.db.exists("Role", legacy_role):
			continue
		users = frappe.get_all("Has Role", filters={"role": legacy_role, "parenttype": "User"}, pluck="parent")
		for user in users:
			if user in {"Guest", "Administrator"}:
				continue
			if frappe.db.exists("Has Role", {"parent": user, "role": new_role, "parenttype": "User"}):
				continue
			frappe.get_doc(
				{
					"doctype": "Has Role",
					"parent": user,
					"parenttype": "User",
					"parentfield": "roles",
					"role": new_role,
				}
			).insert(ignore_permissions=True)
			frappe.clear_cache(user=user)


def _remove_roles(value, *roles):
	blocked = set(roles)
	current = [role.strip() for role in str(value or "").replace("\n", ",").split(",") if role.strip() and role.strip() not in blocked]
	return ", ".join(current)


def _merge_roles(value, *roles):
	current = [role.strip() for role in str(value or "").replace("\n", ",").split(",") if role.strip()]
	for role in roles:
		if role not in current:
			current.append(role)
	return ", ".join(current)
