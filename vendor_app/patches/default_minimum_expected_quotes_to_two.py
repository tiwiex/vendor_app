import frappe


def execute():
	"""Default new RFQs to a two-quote minimum unless the buyer chooses otherwise."""
	custom_field = "Request for Quotation-minimum_expected_quotes"
	if frappe.db.exists("Custom Field", custom_field):
		frappe.db.set_value("Custom Field", custom_field, "default", "2", update_modified=False)
		frappe.clear_cache(doctype="Request for Quotation")
		frappe.db.commit()
