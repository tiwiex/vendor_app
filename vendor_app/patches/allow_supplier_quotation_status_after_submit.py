import frappe


def execute():
	"""Allow committee opening to update Supplier Quotation submission status after submit."""
	custom_field_name = "Supplier Quotation-submission_status"
	if frappe.db.exists("Custom Field", custom_field_name):
		frappe.db.set_value(
			"Custom Field",
			custom_field_name,
			"allow_on_submit",
			1,
			update_modified=False,
		)
		frappe.clear_cache(doctype="Supplier Quotation")
		frappe.db.commit()
