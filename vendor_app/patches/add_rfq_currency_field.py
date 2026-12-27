# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe
from frappe.utils import flt


def execute():
	"""
	Add currency and conversion_rate fields to Request for Quotation doctype
	This ensures all supplier quotations use the same currency
	"""
	frappe.logger().info("Adding currency fields to Request for Quotation")
	
	# First, check if the currency field already exists
	currency_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-currency")
	readable_exchange_rate_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-rfq_readable_exchange_rate")
	conversion_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-conversion_rate")
	plc_conversion_field_exists = frappe.db.exists("Custom Field", "Request for Quotation-plc_conversion_rate")
	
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

	if not readable_exchange_rate_field_exists:
		try:
			custom_field = frappe.get_doc({
				"doctype": "Custom Field",
				"dt": "Request for Quotation",
				"fieldname": "rfq_readable_exchange_rate",
				"fieldtype": "Float",
				"label": "Exchange Rate",
				"insert_after": "currency",
				"default": "1.0",
				"hidden": 1,
				"precision": "9",
				"description": "Friendly rate entered as 1 company currency equals this amount in the RFQ currency."
			})
			custom_field.insert(ignore_permissions=True)
			frappe.logger().info("✓ RFQ readable exchange rate field created successfully")
		except Exception as e:
			frappe.log_error(f"Error creating rfq_readable_exchange_rate field: {str(e)}", "RFQ Readable Exchange Rate Field Creation")
	else:
		frappe.logger().info("RFQ readable exchange rate field already exists")
	
	if not conversion_field_exists:
		# Create the conversion_rate custom field
		try:
			custom_field = frappe.get_doc({
				"doctype": "Custom Field",
				"dt": "Request for Quotation",
				"fieldname": "conversion_rate",
				"fieldtype": "Float",
				"label": "Exchange Rate",
				"insert_after": "rfq_readable_exchange_rate",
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

	if not plc_conversion_field_exists:
		try:
			custom_field = frappe.get_doc({
				"doctype": "Custom Field",
				"dt": "Request for Quotation",
				"fieldname": "plc_conversion_rate",
				"fieldtype": "Float",
				"label": "Price List Exchange Rate",
				"insert_after": "conversion_rate",
				"default": "1.0",
				"hidden": 1,
				"precision": "9"
			})
			custom_field.insert(ignore_permissions=True)
			frappe.logger().info("✓ Price list conversion rate field created successfully")
		except Exception as e:
			frappe.log_error(f"Error creating plc_conversion_rate field: {str(e)}", "RFQ PLC Conversion Rate Field Creation")
	else:
		frappe.logger().info("Price list conversion rate field already exists")

	_update_rfq_currency_field_properties()
	_backfill_rfq_readable_exchange_rates()
	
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
					SET currency = %s, rfq_readable_exchange_rate = 1.0, conversion_rate = 1.0, plc_conversion_rate = 1.0
					WHERE name = %s
				""", (default_currency, rfq.name))
				updated_count += 1
		except Exception as e:
			frappe.log_error(f"Error updating RFQ {rfq.name}: {str(e)}", "RFQ Currency Update")
	
	frappe.db.commit()
	
	if updated_count > 0:
		frappe.logger().info(f"✓ Updated {updated_count} RFQs with default company currency")
	
	frappe.logger().info("✓ RFQ currency field migration completed")


def _update_rfq_currency_field_properties():
	updates = {
		"Request for Quotation-currency": {"hidden": 0, "insert_after": "company"},
		"Request for Quotation-rfq_readable_exchange_rate": {
			"hidden": 1,
			"insert_after": "currency",
			"description": "Friendly rate entered as 1 company currency equals this amount in the RFQ currency.",
		},
		"Request for Quotation-conversion_rate": {"hidden": 1, "insert_after": "rfq_readable_exchange_rate"},
		"Request for Quotation-plc_conversion_rate": {"hidden": 1, "insert_after": "conversion_rate"},
	}
	for name, values in updates.items():
		if not frappe.db.exists("Custom Field", name):
			continue
		field = frappe.get_doc("Custom Field", name)
		changed = False
		for key, value in values.items():
			if field.get(key) != value:
				field.set(key, value)
				changed = True
		if changed:
			field.save(ignore_permissions=True)


def _backfill_rfq_readable_exchange_rates():
	if not frappe.db.has_column("Request for Quotation", "rfq_readable_exchange_rate"):
		return
	rows = frappe.db.sql(
		"""
		SELECT rfq.name, rfq.company, rfq.currency, rfq.conversion_rate, rfq.rfq_readable_exchange_rate
		FROM `tabRequest for Quotation` rfq
		WHERE COALESCE(rfq.currency, '') != ''
		""",
		as_dict=True,
	)
	for row in rows:
		company_currency = frappe.get_cached_value("Company", row.company, "default_currency") if row.company else None
		if row.currency == company_currency:
			readable_rate = 1.0
		else:
			readable_rate = flt(row.rfq_readable_exchange_rate)
			if flt(row.conversion_rate) and (not readable_rate or readable_rate == 1.0):
				readable_rate = 1 / flt(row.conversion_rate)
		if readable_rate:
			frappe.db.set_value(
				"Request for Quotation",
				row.name,
				"rfq_readable_exchange_rate",
				readable_rate,
				update_modified=False,
			)
