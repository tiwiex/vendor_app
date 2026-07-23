# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Mark vendor portal child tables as custom so non-developer-mode sites can migrate."""
	for doctype in (
		"Vendor Supplier Quotation Technical Bid",
		"Vendor Supplier Quotation Commercial Bid",
	):
		if frappe.db.exists("DocType", doctype):
			frappe.db.set_value("DocType", doctype, "custom", 1, update_modified=False)
			frappe.db.set_value("DocType", doctype, "module", "Vendor App", update_modified=False)
	frappe.clear_cache()
	frappe.db.commit()
