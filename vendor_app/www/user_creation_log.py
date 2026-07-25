import frappe
from frappe import _

from vendor_app.patches.create_supplier_portal_users_from_supplier_email import audit_supplier_portal_users


no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in to view the supplier user creation audit."), frappe.PermissionError)

	roles = set(frappe.get_roles(frappe.session.user))
	if not ({"System Manager", "Vendor C&P Manager"} & roles):
		frappe.throw(_("You do not have permission to view the supplier user creation audit."), frappe.PermissionError)

	context.no_cache = 1
	context.title = _("Supplier User Creation Log")
	context.audit = audit_supplier_portal_users()
	return context
