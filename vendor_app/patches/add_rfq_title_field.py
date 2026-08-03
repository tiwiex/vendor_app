# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Add a portable RFQ title/purpose field for supplier portal display."""
	field_name = "Request for Quotation-rfq_title"
	if not frappe.db.exists("Custom Field", field_name):
		frappe.get_doc({
			"doctype": "Custom Field",
			"dt": "Request for Quotation",
			"fieldname": "rfq_title",
			"fieldtype": "Data",
			"label": "RFQ Title",
			"insert_after": "naming_series",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"bold": 1,
			"reqd": 1,
			"description": "Short supplier-facing title or purpose for this Request for Quotation.",
		}).insert(ignore_permissions=True)
	else:
		frappe.db.set_value(
			"Custom Field",
			field_name,
			{
				"in_list_view": 1,
				"in_standard_filter": 1,
				"bold": 1,
				"reqd": 1,
				"description": "Short supplier-facing title or purpose for this Request for Quotation.",
			},
			update_modified=False,
		)

	_configure_rfq_list_metadata()

	frappe.clear_cache(doctype="Request for Quotation")
	_clear_item_title_fallbacks()
	frappe.db.commit()


def _configure_rfq_list_metadata():
	"""Make RFQ Title visible in the standard portal/list views."""
	frappe.db.set_value(
		"DocType",
		"Request for Quotation",
		{
			"title_field": "rfq_title",
			"show_title_field_in_link": 1,
			"search_fields": "status, transaction_date, rfq_title",
		},
		update_modified=False,
	)

	list_view_fields = {
		"company": 0,
		"message_for_supplier": 0,
		"schedule_date": 0,
		"rfq_title": 1,
		"transaction_date": 1,
		"status": 1,
	}

	for fieldname, in_list_view in list_view_fields.items():
		if frappe.db.exists("Custom Field", f"Request for Quotation-{fieldname}"):
			frappe.db.set_value(
				"Custom Field",
				f"Request for Quotation-{fieldname}",
				"in_list_view",
				in_list_view,
				update_modified=False,
			)
		elif frappe.db.exists(
			"DocField",
			{"parent": "Request for Quotation", "fieldname": fieldname},
		):
			frappe.db.set_value(
				"DocField",
				{"parent": "Request for Quotation", "fieldname": fieldname},
				"in_list_view",
				in_list_view,
				update_modified=False,
			)


def _clear_item_title_fallbacks():
	if not frappe.db.has_column("Request for Quotation", "rfq_title"):
		return

	rfqs = frappe.db.sql("""
		SELECT name, rfq_title
		FROM `tabRequest for Quotation`
		WHERE COALESCE(rfq_title, '') != ''
	""", as_dict=1)
	for row in rfqs:
		item_name = frappe.db.get_value(
			"Request for Quotation Item",
			{"parent": row.name},
			"item_name",
			order_by="idx asc",
		)
		if item_name and row.rfq_title == item_name:
			frappe.db.set_value("Request for Quotation", row.name, "rfq_title", "", update_modified=False)
