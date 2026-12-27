import frappe


def execute():
	"""Allow purchase evaluators to read master data used by quotation comparison."""
	for doctype in ("Item", "UOM"):
		if frappe.db.exists("DocType", doctype):
			_ensure_read_permissions(doctype, ("Purchase Manager", "Purchase User"))
			frappe.clear_cache(doctype=doctype)
	frappe.db.commit()


def _ensure_read_permissions(doctype, roles):
	for role in roles:
		if not frappe.db.exists("Role", role):
			continue

		filters = {
			"parent": doctype,
			"role": role,
			"permlevel": 0,
		}
		existing = frappe.db.get_value("Custom DocPerm", filters, "name")
		if existing:
			frappe.db.set_value("Custom DocPerm", existing, "read", 1, update_modified=False)
			continue

		frappe.get_doc(
			{
				"doctype": "Custom DocPerm",
				"parent": doctype,
				"parenttype": "DocType",
				"parentfield": "permissions",
				"role": role,
				"permlevel": 0,
				"read": 1,
			}
		).insert(ignore_permissions=True)
