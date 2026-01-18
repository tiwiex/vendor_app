# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe

def execute():
	"""
	Patch to:
	1. Set valid_till field as required on Supplier Quotation
	2. Ensure list view shows workflow state properly
	"""
	
	# Create or update Property Setter for valid_till field
	property_setter_name = "Supplier Quotation-valid_till-reqd"
	
	if frappe.db.exists("Property Setter", property_setter_name):
		print(f"Property Setter {property_setter_name} already exists, updating...")
		doc = frappe.get_doc("Property Setter", property_setter_name)
		doc.value = "1"
		doc.save()
	else:
		print(f"Creating Property Setter {property_setter_name}...")
		doc = frappe.get_doc({
			"doctype": "Property Setter",
			"doctype_or_field": "DocField",
			"doc_type": "Supplier Quotation",
			"field_name": "valid_till",
			"property": "reqd",
			"property_type": "Check",
			"value": "1"
		})
		doc.insert(ignore_permissions=True)
	
	frappe.db.commit()
	print("✓ Set valid_till field as required on Supplier Quotation")
	print("✓ List view customization is applied via client script (supplier_quotation_list.js)")
	print("\nNote: Clear cache and refresh browser to see list view changes")


