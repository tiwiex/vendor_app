import frappe


def execute():
	if not frappe.db.exists("DocType", "Vendor Settings"):
		return
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "console_permissions"):
		return
	existing = {row.view_key: row for row in settings.console_permissions or []}
	row = existing.get("purchase-orders") or settings.append("console_permissions", {"view_key": "purchase-orders"})
	row.label = row.label or "Purchase Orders"
	row.allowed_roles = _merge_roles(row.allowed_roles, "Vendor C&P Officer", "Purchase User", "Purchase Manager", "System Manager")
	row.create_roles = _merge_roles(row.create_roles, "Vendor C&P Officer", "Purchase User", "Purchase Manager", "System Manager")
	row.edit_roles = _merge_roles(row.edit_roles, "Vendor C&P Officer", "Purchase User", "Purchase Manager", "System Manager")
	row.allow_create = 1
	settings.flags.ignore_version = True
	settings.save(ignore_permissions=True)


def _merge_roles(value, *roles):
	existing = [role.strip() for role in str(value or "").replace("\n", ",").split(",") if role.strip()]
	seen = set(existing)
	for role in roles:
		if role and role not in seen:
			existing.append(role)
			seen.add(role)
	return ", ".join(existing)
