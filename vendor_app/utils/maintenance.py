# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe

@frappe.whitelist()
def clear_procurement_data():
	"""
	Clears all Supplier Quotations, RFQs, and Unseal Logs.
	Useful for resetting the system during testing.
	"""
	if "System Manager" not in frappe.get_roles():
		frappe.throw("Only System Managers can perform this action.")

	# 1. Force documents to Draft state to bypass submission locks
	frappe.db.sql("UPDATE `tabSupplier Quotation` SET docstatus=0")
	frappe.db.sql("UPDATE `tabRequest for Quotation` SET docstatus=0")
	frappe.db.commit()

	# 2. Delete Supplier Quotations
	sq_list = frappe.get_all("Supplier Quotation", pluck="name")
	for name in sq_list:
		frappe.delete_doc("Supplier Quotation", name, force=1)

	# 3. Delete Request for Quotations
	rfq_list = frappe.get_all("Request for Quotation", pluck="name")
	for name in rfq_list:
		frappe.delete_doc("Request for Quotation", name, force=1)

	# 4. Delete Unseal Logs
	log_list = frappe.get_all("Vendor RFQ Unseal", pluck="name")
	for name in log_list:
		frappe.delete_doc("Vendor RFQ Unseal", name, force=1)

	frappe.db.commit()
	
	return "All procurement data has been cleared successfully."