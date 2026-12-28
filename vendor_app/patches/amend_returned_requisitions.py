import frappe
from frappe.permissions import add_permission, setup_custom_perms, update_permission_property

from vendor_app.utils.requisition_amend import amend_existing_returned_requisitions


def execute():
	grant_requisition_amend_permission()
	amend_existing_returned_requisitions()
	frappe.clear_cache()


def grant_requisition_amend_permission():
	if not frappe.db.exists("DocType", "Material Request"):
		return
	setup_custom_perms("Material Request")
	if not frappe.db.exists("Custom DocPerm", {"parent": "Material Request", "role": "C&P Requisition", "permlevel": 0}):
		add_permission("Material Request", "C&P Requisition", 0)
	update_permission_property("Material Request", "C&P Requisition", 0, "amend", 1)
