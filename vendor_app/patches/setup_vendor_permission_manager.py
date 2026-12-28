import frappe


ROLES = [
	"C&P Admin",
	"C&P Requisition",
	"C&P Approver",
	"C&P Officer",
	"C&P Evaluator",
	"C&P Committee",
	"C&P Unsealer",
	"C&P Switcher",
	"C&P Registration Approver",
	"Vendor C&P Officer",
	"Vendor Evaluator",
	"Vendor Bid Opening Committee",
	"Vendor Bid Unsealer",
	"Vendor User Switcher",
	"Requisition Approver",
	"Vendor Registration Approver",
]

DEFAULT_CONSOLE_PERMISSIONS = [
	{
		"view_key": "dashboard",
		"label": "Dashboard",
		"allowed_roles": "Vendor C&P Officer, Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Vendor User Switcher, Purchase Manager, System Manager",
	},
	{
		"view_key": "rfqs",
		"label": "RFQs",
		"allowed_roles": "Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase User, Purchase Manager, System Manager",
		"create_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"edit_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"allow_create": 1,
	},
	{
		"view_key": "requisitions",
		"label": "Requisition",
		"allowed_roles": "Vendor C&P Officer, Requisition Approver, Purchase User, Purchase Manager, System Manager",
		"create_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"edit_roles": "Vendor C&P Officer, Requisition Approver, Purchase User, Purchase Manager, System Manager",
		"manage_roles": "Requisition Approver, Purchase Manager, System Manager",
		"allow_create": 1,
		"allow_manage": 1,
	},
	{
		"view_key": "supplier-quotations",
		"label": "Supplier Quotations",
		"allowed_roles": "Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
	},
	{
		"view_key": "purchase-orders",
		"label": "Purchase Orders",
		"allowed_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"create_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"edit_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
		"allow_create": 1,
	},
	{
		"view_key": "vendor-registrations",
		"label": "Vendor Registrations",
		"allowed_roles": "Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
		"edit_roles": "Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
		"manage_roles": "Vendor Registration Approver, Purchase Manager, System Manager",
		"allow_manage": 1,
	},
	{
		"view_key": "suppliers",
		"label": "Suppliers",
		"allowed_roles": "Vendor C&P Officer, Vendor Evaluator, Vendor Registration Approver, Purchase Manager, System Manager",
		"create_roles": "Vendor C&P Officer, Purchase Manager, System Manager",
		"edit_roles": "Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
		"manage_roles": "Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
		"allow_create": 1,
		"allow_manage": 1,
	},
	{
		"view_key": "committee",
		"label": "Committees",
		"allowed_roles": "Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
		"manage_roles": "Vendor C&P Officer, Vendor Registration Approver, Purchase Manager, System Manager",
		"open_bid_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
		"allow_manage": 1,
		"allow_open_bid": 1,
	},
	{
		"view_key": "todos",
		"label": "Opening Tasks",
		"allowed_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
		"open_bid_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
		"allow_open_bid": 1,
	},
	{
		"view_key": "settings",
		"label": "RFQ Settings",
		"allowed_roles": "Purchase Manager, System Manager",
		"manage_roles": "Purchase Manager, System Manager",
		"switch_user_roles": "Vendor User Switcher, Ingentia User Switcher, Purchase Manager, System Manager",
		"allow_manage": 1,
		"allow_switch_user": 1,
	},
]


def execute():
	for role in ROLES:
		ensure_role(role)
	if not frappe.db.exists("DocType", "Vendor Settings"):
		return
	settings = frappe.get_single("Vendor Settings")
	if hasattr(settings, "enable_console_permissions") and settings.enable_console_permissions is None:
		settings.enable_console_permissions = 1
	if hasattr(settings, "enable_console_user_switching") and settings.enable_console_user_switching is None:
		settings.enable_console_user_switching = 1
	if hasattr(settings, "console_permissions"):
		seed_console_permissions(settings)
	settings.save(ignore_permissions=True)


def ensure_role(role_name):
	if frappe.db.exists("Role", role_name):
		return
	role = frappe.new_doc("Role")
	role.role_name = role_name
	role.desk_access = 1
	role.is_custom = 1
	role.insert(ignore_permissions=True)


def seed_console_permissions(settings):
	existing = {row.view_key: row for row in (settings.console_permissions or [])}
	for default in DEFAULT_CONSOLE_PERMISSIONS:
		view_key = default["view_key"]
		row = existing.get(view_key)
		if not row:
			row = settings.append("console_permissions", {"view_key": view_key})
		for fieldname in (
			"label",
			"allowed_roles",
			"create_roles",
			"edit_roles",
			"manage_roles",
			"switch_user_roles",
			"open_bid_roles",
		):
			if hasattr(row, fieldname) and not row.get(fieldname):
				row.set(fieldname, default.get(fieldname))
		for fieldname in ("allow_create", "allow_manage", "allow_switch_user", "allow_open_bid"):
			if hasattr(row, fieldname) and not row.get(fieldname):
				row.set(fieldname, default.get(fieldname) or 0)
