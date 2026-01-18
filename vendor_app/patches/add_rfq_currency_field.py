# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""
	Add currency and conversion_rate fields to Request for Quotation doctype
	This ensures all supplier quotations use the same currency
	"""
	frappe.logger().info("Adding currency fields to Request for Quotation")
	
	# First, check if the currency field already exists
	currency_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-currency")
	conversion_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-conversion_rate")
	
	if not currency_field_exists:
		# Create the currency custom field
		try:
			custom_field = frappe.get_doc({
				"doctype": "Custom Field",
				"dt": "Request for Quotation",
				"fieldname": "currency",
				"fieldtype": "Link",
				"options": "Currency",
				"label": "Currency",
				"insert_after": "company",
				"reqd": 1,
				"bold": 1,
				"in_list_view": 1,
				"in_standard_filter": 1,
				"description": "Currency to be used for all supplier quotations for this RFQ"
			})
			custom_field.insert(ignore_permissions=True)
			frappe.logger().info("✓ Currency field created successfully")
		except Exception as e:
			frappe.log_error(f"Error creating currency field: {str(e)}", "RFQ Currency Field Creation")
	else:
		frappe.logger().info("Currency field already exists")
	
	if not conversion_field_exists:
		# Create the conversion_rate custom field
		try:
			custom_field = frappe.get_doc({
				"doctype": "Custom Field",
				"dt": "Request for Quotation",
				"fieldname": "conversion_rate",
				"fieldtype": "Float",
				"label": "Exchange Rate",
				"insert_after": "currency",
				"default": "1.0",
				"hidden": 1,
				"precision": "9"
			})
			custom_field.insert(ignore_permissions=True)
			frappe.logger().info("✓ Conversion rate field created successfully")
		except Exception as e:
			frappe.log_error(f"Error creating conversion_rate field: {str(e)}", "RFQ Conversion Rate Field Creation")
	else:
		frappe.logger().info("Conversion rate field already exists")
	
	# Clear cache to make fields available
	frappe.clear_cache(doctype="Request for Quotation")
	
	# Set default currency for existing RFQs that don't have one
	# Use SQL to avoid validation issues
	rfqs = frappe.db.sql("""
		SELECT name, company 
		FROM `tabRequest for Quotation` 
		WHERE currency IS NULL OR currency = ''
	""", as_dict=1)
	
	updated_count = 0
	for rfq in rfqs:
		try:
			# Get company default currency
			default_currency = frappe.get_cached_value("Company", rfq.company, "default_currency")
			if default_currency:
				frappe.db.sql("""
					UPDATE `tabRequest for Quotation` 
					SET currency = %s, conversion_rate = 1.0
					WHERE name = %s
				""", (default_currency, rfq.name))
				updated_count += 1
		except Exception as e:
			frappe.log_error(f"Error updating RFQ {rfq.name}: {str(e)}", "RFQ Currency Update")
	
	frappe.db.commit()
	
	if updated_count > 0:
		frappe.logger().info(f"✓ Updated {updated_count} RFQs with default company currency")
	
	frappe.logger().info("✓ RFQ currency field migration completed")

