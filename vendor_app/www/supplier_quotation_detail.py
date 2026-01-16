# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import json
import frappe
from frappe import _
from frappe.utils import formatdate
from erpnext.controllers.website_list_for_contact import get_customers_suppliers


def get_context(context):
	context.no_cache = 1
	
	supplier_quotation_name = frappe.form_dict.name
	if not supplier_quotation_name:
		frappe.throw(_("Supplier Quotation name is required"), frappe.PermissionError)
	
	# Get supplier for current user
	supplier = get_supplier()
	if not supplier:
		frappe.throw(_("No supplier found for this user"), frappe.PermissionError)
	
	# Get supplier quotation document
	supplier_quotation_doc = frappe.get_doc("Supplier Quotation", supplier_quotation_name)
	
	# Check if supplier has access
	if supplier_quotation_doc.supplier != supplier:
		frappe.throw(_("You don't have permission to access this supplier quotation"), frappe.PermissionError)
	
	# Get currency symbol
	currency_symbol = frappe.db.get_value("Currency", supplier_quotation_doc.currency, "symbol", cache=True) or supplier_quotation_doc.currency
	
	# Get child table documents
	technical_bid_docs = supplier_quotation_doc.get("technical_bid_docs") or []
	commercial_bid_docs = supplier_quotation_doc.get("commercial_bid_docs") or []
	
	context.doc = supplier_quotation_doc
	context.currency_symbol = currency_symbol
	context.technical_bid_docs = technical_bid_docs
	context.commercial_bid_docs = commercial_bid_docs
	context.pathname = "supplier_quotations"
	context.title = supplier_quotation_name


def get_supplier():
	"""Get supplier linked to current user"""
	customers, suppliers = get_customers_suppliers("Supplier Quotation", frappe.session.user)
	return suppliers[0] if suppliers else None






