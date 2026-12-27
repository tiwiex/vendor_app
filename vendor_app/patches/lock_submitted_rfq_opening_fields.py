import frappe


RFQ_OPENING_FIELDS = ("closing_date", "closing_time", "minimum_expected_quotes", "committee")


def execute():
	"""Prevent submitted RFQs from changing closing/quorum governance fields."""
	for fieldname in RFQ_OPENING_FIELDS:
		custom_field_name = f"Request for Quotation-{fieldname}"
		if frappe.db.exists("Custom Field", custom_field_name):
			frappe.db.set_value(
				"Custom Field",
				custom_field_name,
				"allow_on_submit",
				0,
				update_modified=False,
			)
	frappe.clear_cache(doctype="Request for Quotation")
	frappe.db.commit()
