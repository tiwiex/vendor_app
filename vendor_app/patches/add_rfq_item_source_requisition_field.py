# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Add hidden RFQ Item source breakdown for consolidated requisition lines."""
	field_name = "Request for Quotation Item-source_requisition_items"
	if not frappe.db.exists("Custom Field", field_name):
		frappe.get_doc({
			"doctype": "Custom Field",
			"dt": "Request for Quotation Item",
			"fieldname": "source_requisition_items",
			"fieldtype": "Code",
			"label": "Source Requisition Items",
			"insert_after": "material_request_item",
			"hidden": 1,
			"read_only": 1,
			"no_copy": 1,
			"description": "JSON source breakdown used when compatible requisition items are consolidated into one supplier-facing RFQ line.",
		}).insert(ignore_permissions=True)
	else:
		frappe.db.set_value(
			"Custom Field",
			field_name,
			{
				"hidden": 1,
				"read_only": 1,
				"no_copy": 1,
				"description": "JSON source breakdown used when compatible requisition items are consolidated into one supplier-facing RFQ line.",
			},
			update_modified=False,
		)

	frappe.clear_cache(doctype="Request for Quotation Item")
	frappe.db.commit()
