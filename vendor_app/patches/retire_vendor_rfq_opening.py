# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Retire the old vendor_app unseal fields after committee opening replaced them.

	This is intentionally destructive for the old custom fields/permissions, but
	idempotent so it can run on sites already cleaned manually.
	"""
	old_custom_fields = [
		"Request for Quotation-total_unsealers",
		"Request for Quotation-unseal_count",
		"Request for Quotation-unsealed",
		"Request for Quotation-workflow_state",
	]
	for name in old_custom_fields:
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)

	old_docperms = [
		"rfq-vendor-unsealer-perm",
		"rfq-vendor-committee-perm",
	]
	for name in old_docperms:
		if frappe.db.exists("Custom DocPerm", name):
			frappe.delete_doc("Custom DocPerm", name, ignore_permissions=True, force=True)

	if frappe.db.exists("Workflow", "Supplier Quotation Sealed Bid"):
		frappe.db.set_value("Workflow", "Supplier Quotation Sealed Bid", "is_active", 0, update_modified=False)

	frappe.clear_cache(doctype="Request for Quotation")
	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.db.commit()
