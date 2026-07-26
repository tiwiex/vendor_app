import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


ROLE = "Requisition Approver"


def execute():
	ensure_role()
	create_fields()
	seed_vendor_permissions()
	seed_existing_material_requests()
	create_existing_approval_todos()


def ensure_role():
	if frappe.db.exists("Role", ROLE):
		return
	role = frappe.new_doc("Role")
	role.role_name = ROLE
	role.desk_access = 1
	role.is_custom = 1
	role.insert(ignore_permissions=True)


def create_fields():
	custom_fields = {
		"Material Request": [
			{
				"fieldname": "custom_requisition_approval_section",
				"label": "Requisition Approval",
				"fieldtype": "Section Break",
				"insert_after": "status",
				"collapsible": 1,
			},
			{
				"fieldname": "custom_requisition_approval_state",
				"label": "Requisition Approval State",
				"fieldtype": "Select",
				"options": "Draft\nPending Approval\nApproved\nReturned\nCancelled",
				"insert_after": "custom_requisition_approval_section",
				"read_only": 1,
				"in_list_view": 1,
			},
			{
				"fieldname": "custom_requisition_approved_by",
				"label": "Treated By",
				"fieldtype": "Link",
				"options": "User",
				"insert_after": "custom_requisition_approval_state",
				"read_only": 1,
			},
			{
				"fieldname": "custom_requisition_approval_column",
				"fieldtype": "Column Break",
				"insert_after": "custom_requisition_approved_by",
			},
			{
				"fieldname": "custom_requisition_approved_on",
				"label": "Treated On",
				"fieldtype": "Datetime",
				"insert_after": "custom_requisition_approval_column",
				"read_only": 1,
			},
			{
				"fieldname": "custom_requisition_return_reason",
				"label": "Return Reason",
				"fieldtype": "Small Text",
				"insert_after": "custom_requisition_approved_on",
				"read_only": 1,
			},
		]
	}
	create_custom_fields(custom_fields, update=True)


def seed_vendor_permissions():
	if not frappe.db.exists("DocType", "Vendor Settings"):
		return
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "console_permissions"):
		return
	existing = {row.view_key: row for row in settings.console_permissions or []}
	row = existing.get("requisitions") or settings.append("console_permissions", {"view_key": "requisitions"})
	row.label = row.label or "Requisition"
	row.allowed_roles = _merge_roles(row.allowed_roles, "Vendor C&P Officer", ROLE, "Purchase User", "Purchase Manager", "System Manager")
	row.create_roles = _merge_roles(row.create_roles, "Vendor C&P Officer", "Purchase User", "Purchase Manager", "System Manager")
	row.edit_roles = _merge_roles(row.edit_roles, "Vendor C&P Officer", ROLE, "Purchase User", "Purchase Manager", "System Manager")
	row.manage_roles = _merge_roles(row.manage_roles, ROLE, "Purchase Manager", "System Manager")
	row.allow_create = 1
	row.allow_manage = 1
	settings.flags.ignore_version = True
	settings.save(ignore_permissions=True)


def seed_existing_material_requests():
	if not frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
		return
	frappe.db.sql("""
		UPDATE `tabMaterial Request`
		SET custom_requisition_approval_state = 'Pending Approval'
		WHERE docstatus = 1
		  AND IFNULL(custom_requisition_approval_state, '') = ''
	""")


def create_existing_approval_todos():
	if not frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
		return
	approvers = _get_requisition_approvers()
	if not approvers:
		return
	rows = frappe.get_all(
		"Material Request",
		filters={"docstatus": 1, "custom_requisition_approval_state": "Pending Approval"},
		fields=["name"],
		limit=200,
	)
	for row in rows:
		for user in approvers:
			if frappe.db.exists("ToDo", {"reference_type": "Material Request", "reference_name": row.name, "allocated_to": user, "status": "Open"}):
				continue
			frappe.get_doc({
				"doctype": "ToDo",
				"allocated_to": user,
				"reference_type": "Material Request",
				"reference_name": row.name,
				"description": f"Review and approve procurement requisition {row.name}.",
				"priority": "Medium",
				"status": "Open",
			}).insert(ignore_permissions=True)


def _get_requisition_approvers():
	users = set(_get_role_users(ROLE))
	users.discard("Administrator")
	users.discard("Guest")
	return sorted(users)


def _get_role_users(role):
	return [
		row.parent
		for row in frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, fields=["parent"], distinct=True)
		if frappe.db.get_value("User", row.parent, "enabled")
	]


def _merge_roles(value, *roles):
	existing = [role.strip() for role in str(value or "").replace("\n", ",").split(",") if role.strip()]
	seen = set(existing)
	for role in roles:
		if role and role not in seen:
			existing.append(role)
			seen.add(role)
	return ", ".join(existing)
