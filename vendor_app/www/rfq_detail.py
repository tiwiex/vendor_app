# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from frappe.utils import formatdate, getdate
from erpnext.controllers.website_list_for_contact import get_customers_suppliers


def get_context(context):
	context.no_cache = 1
	
	rfq_name = frappe.form_dict.name
	if not rfq_name:
		frappe.throw(_("RFQ name is required"), frappe.PermissionError)
	
	# Get supplier for current user
	supplier = get_supplier()
	if not supplier:
		frappe.throw(_("No supplier found for this user"), frappe.PermissionError)
	
	# Check if supplier has access to this RFQ
	if not check_supplier_has_access(supplier, rfq_name):
		frappe.throw(_("You don't have permission to access this RFQ"), frappe.PermissionError)
	
	# Get RFQ document
	rfq_doc = frappe.get_doc("Request for Quotation", rfq_name)
	
	# Get supplier details
	supplier_doc = frappe.get_doc("Supplier", supplier)
	
	# Get currency information
	currency = supplier_doc.default_currency or frappe.get_cached_value(
		"Company", rfq_doc.company, "default_currency"
	)
	currency_symbol = frappe.db.get_value("Currency", currency, "symbol", cache=True) or currency
	number_format = frappe.db.get_value("Currency", currency, "number_format", cache=True) or "#,###.##"
	
	# Get existing quotations for this RFQ
	existing_quotations = get_existing_quotations(supplier, rfq_name)
	
	context.doc = rfq_doc
	context.supplier = supplier
	context.currency = currency
	context.currency_symbol = currency_symbol
	context.number_format = number_format
	context.buying_price_list = supplier_doc.default_price_list or ""
	context.existing_quotations = existing_quotations
	context.pathname = "rfqs"
	context.title = rfq_name


def get_supplier():
	"""Get supplier linked to current user"""
	customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
	return suppliers[0] if suppliers else None


def check_supplier_has_access(supplier, rfq_name):
	"""Check if supplier has access to this RFQ"""
	return rfq_name in frappe.db.sql_list(
		"""SELECT parent FROM `tabRequest for Quotation Supplier`
		WHERE supplier = %s""",
		(supplier,)
	)


def get_existing_quotations(supplier, rfq_name):
	"""Get existing quotations for this RFQ"""
	quotations = frappe.db.sql("""
		SELECT DISTINCT
			sq.name,
			sq.status,
			sq.transaction_date,
			sq.grand_total,
			sq.currency
		FROM
			`tabSupplier Quotation Item` sqi,
			`tabSupplier Quotation` sq
		WHERE
			sq.supplier = %(supplier)s
			AND sqi.request_for_quotation = %(rfq)s
			AND sqi.parent = sq.name
			AND sq.docstatus < 2
		ORDER BY
			sq.creation DESC
	""", {"supplier": supplier, "rfq": rfq_name}, as_dict=1)
	
	for q in quotations:
		q.formatted_date = formatdate(q.transaction_date)
		q.formatted_amount = frappe.format_value(
			q.grand_total,
			{"fieldtype": "Currency", "options": q.currency},
			currency=q.currency
		)
	
	return quotations

