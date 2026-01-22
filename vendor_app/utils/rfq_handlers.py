# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe

def set_default_unsealers(doc, method=None):
	"""
	Set the default total_unsealers for a new RFQ from Vendor Settings.
	"""
	if doc.is_new() and not doc.total_unsealers:
		default_unsealers = frappe.db.get_single_value("Vendor Settings", "number_of_unsealers")
		if default_unsealers:
			doc.total_unsealers = default_unsealers