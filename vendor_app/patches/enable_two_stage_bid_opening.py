import frappe


def execute():
	if not frappe.db.exists("Custom Field", "Supplier Quotation-submission_status"):
		return

	field = frappe.get_doc("Custom Field", "Supplier Quotation-submission_status")
	field.options = "Pending\nTechnical Opened\nTechnical Failed\nOpen\nCancelled"
	field.default = "Pending"
	field.allow_on_submit = 1
	field.read_only = 1
	field.hidden = 1
	field.print_hide = 1
	field.report_hide = 1
	field.save(ignore_permissions=True)
	frappe.clear_cache(doctype="Supplier Quotation")
