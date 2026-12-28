import frappe
from frappe import _

from vendor_app.utils.cp_roles import (
	has_department_requisition_access,
	has_full_requisition_access,
)


@frappe.whitelist()
def get_employee_department(user=None):
	user = user or frappe.session.user
	if not user or not frappe.db.exists("DocType", "Employee"):
		return None
	if not frappe.db.has_column("Employee", "user_id") or not frappe.db.has_column("Employee", "department"):
		return None
	if user != frappe.session.user and frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
		user = frappe.session.user
	return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "department")


def set_requisition_department(doc, method=None):
	if not frappe.get_meta("Material Request").has_field("department"):
		return
	if doc.get("department"):
		return
	department = get_employee_department(doc.owner or frappe.session.user)
	if department:
		doc.department = department
		return
	if has_department_requisition_access(doc.owner or frappe.session.user) and not has_full_requisition_access(
		doc.owner or frappe.session.user
	):
		frappe.throw(_("Set a department on the employee record before creating a requisition."))


def get_permission_query_conditions(user=None):
	user = user or frappe.session.user
	if has_full_requisition_access(user) or not has_department_requisition_access(user):
		return ""
	if not frappe.db.has_column("Material Request", "department"):
		return "1=0"
	department = get_employee_department(user)
	if not department:
		return "`tabMaterial Request`.owner = {0}".format(frappe.db.escape(user))
	return "`tabMaterial Request`.department = {0}".format(frappe.db.escape(department))


def has_permission(doc, ptype="read", user=None):
	user = user or frappe.session.user
	if has_full_requisition_access(user) or not has_department_requisition_access(user):
		return None
	if ptype == "create":
		return bool(get_employee_department(user))
	department = get_employee_department(user)
	doc_department = doc.get("department") if hasattr(doc, "get") else None
	if department and doc_department:
		return doc_department == department
	return (doc.get("owner") if hasattr(doc, "get") else None) == user
