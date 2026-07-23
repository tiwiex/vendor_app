import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
	"""Create vendor child doctypes and custom fields for document uploads"""
	
	# Create Technical Bid child doctype
	if not frappe.db.exists("DocType", "Vendor Supplier Quotation Technical Bid"):
		tech_doc = frappe.get_doc({
			"doctype": "DocType",
			"name": "Vendor Supplier Quotation Technical Bid",
			"module": "Vendor App",
			"custom": 1,
			"istable": 1,
			"editable_grid": 1,
			"fields": [
				{
					"fieldname": "document_name",
					"fieldtype": "Data",
					"label": "Document Name",
					"in_list_view": 1,
					"reqd": 1
				},
				{
					"fieldname": "file_url",
					"fieldtype": "Attach",
					"label": "File",
					"in_list_view": 1,
					"reqd": 1
				},
				{
					"fieldname": "file_size",
					"fieldtype": "Data",
					"label": "File Size",
					"read_only": 1
				},
				{
					"fieldname": "uploaded_on",
					"fieldtype": "Datetime",
					"label": "Uploaded On",
					"read_only": 1
				}
			]
		})
		tech_doc.insert(ignore_permissions=True)
		print(f"✓ Created DocType: Vendor Supplier Quotation Technical Bid")
	
	# Create Commercial Bid child doctype
	if not frappe.db.exists("DocType", "Vendor Supplier Quotation Commercial Bid"):
		comm_doc = frappe.get_doc({
			"doctype": "DocType",
			"name": "Vendor Supplier Quotation Commercial Bid",
			"module": "Vendor App",
			"custom": 1,
			"istable": 1,
			"editable_grid": 1,
			"fields": [
				{
					"fieldname": "document_name",
					"fieldtype": "Data",
					"label": "Document Name",
					"in_list_view": 1,
					"reqd": 1
				},
				{
					"fieldname": "file_url",
					"fieldtype": "Attach",
					"label": "File",
					"in_list_view": 1,
					"reqd": 1
				},
				{
					"fieldname": "file_size",
					"fieldtype": "Data",
					"label": "File Size",
					"read_only": 1
				},
				{
					"fieldname": "uploaded_on",
					"fieldtype": "Datetime",
					"label": "Uploaded On",
					"read_only": 1
				}
			]
		})
		comm_doc.insert(ignore_permissions=True)
		print(f"✓ Created DocType: Vendor Supplier Quotation Commercial Bid")
	
	# Create custom fields for Supplier Quotation
	custom_fields = {
		"Supplier Quotation": [
			{
				"fieldname": "vendor_portal_docs_section",
				"label": "Bid Documents",
				"fieldtype": "Tab Break",
				"insert_after": "pricing_rules"
			},
			{
				"fieldname": "technical_bid_docs",
				"label": "Technical Bid Documents",
				"fieldtype": "Table",
				"options": "Vendor Supplier Quotation Technical Bid",
				"insert_after": "vendor_portal_docs_section",
				"allow_on_submit": 1
			},
			{
				"fieldname": "commercial_bid_docs",
				"label": "Commercial Bid Documents",
				"fieldtype": "Table",
				"options": "Vendor Supplier Quotation Commercial Bid",
				"insert_after": "technical_bid_docs",
				"allow_on_submit": 1
			}
		]
	}
	
	create_custom_fields(custom_fields, update=True)
	print(f"✓ Created custom fields in Supplier Quotation")
	
	frappe.db.commit()

