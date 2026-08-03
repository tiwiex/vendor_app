# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe


def execute():
	"""Add RFQ technical evaluation controls and committee marker fields."""
	_add_custom_fields()
	_set_existing_defaults()
	frappe.clear_cache(doctype="Request for Quotation")
	frappe.clear_cache(doctype="Committee")
	frappe.db.commit()


def _add_custom_fields():
	fields = [
		{
			"name": "Request for Quotation-technical_evaluation_section",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_section",
			"fieldtype": "Section Break",
			"label": "Technical Evaluation",
			"insert_after": "closing_time",
			"collapsible": 1,
			"allow_on_submit": 1,
		},
		{
			"name": "Request for Quotation-technical_evaluation_threshold",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_threshold",
			"fieldtype": "Percent",
			"label": "Technical Evaluation Threshold (%)",
			"insert_after": "technical_evaluation_section",
			"default": "60",
			"allow_on_submit": 1,
			"description": "Minimum average technical score required before a supplier can progress to commercial bid opening.",
		},
		{
			"name": "Request for Quotation-technical_approval_committee",
			"dt": "Request for Quotation",
			"fieldname": "technical_approval_committee",
			"fieldtype": "Link",
			"options": "Committee",
			"label": "Technical Approval Committee",
			"insert_after": "technical_evaluation_threshold",
			"allow_on_submit": 1,
			"description": "Committee responsible for approving the final technical evaluation before commercial bids are opened.",
		},
		{
			"name": "Request for Quotation-technical_evaluation_column_break",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_column_break",
			"fieldtype": "Column Break",
			"insert_after": "technical_approval_committee",
			"allow_on_submit": 1,
		},
		{
			"name": "Request for Quotation-technical_evaluation_status",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_status",
			"fieldtype": "Select",
			"options": "Not Started\nPending Approval\nApproved\nRejected",
			"label": "Technical Evaluation Status",
			"insert_after": "technical_evaluation_column_break",
			"default": "Not Started",
			"allow_on_submit": 1,
			"in_list_view": 1,
		},
		{
			"name": "Request for Quotation-technical_evaluation_approved_by",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_approved_by",
			"fieldtype": "Link",
			"options": "User",
			"label": "Technical Evaluation Approved By",
			"insert_after": "technical_evaluation_status",
			"allow_on_submit": 1,
			"read_only": 1,
		},
		{
			"name": "Request for Quotation-technical_evaluation_approved_on",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_approved_on",
			"fieldtype": "Datetime",
			"label": "Technical Evaluation Approved On",
			"insert_after": "technical_evaluation_approved_by",
			"allow_on_submit": 1,
			"read_only": 1,
		},
		{
			"name": "Request for Quotation-technical_evaluation_remarks",
			"dt": "Request for Quotation",
			"fieldname": "technical_evaluation_remarks",
			"fieldtype": "Small Text",
			"label": "Technical Evaluation Remarks",
			"insert_after": "technical_evaluation_approved_on",
			"allow_on_submit": 1,
		},
		{
			"name": "Committee-is_technical_bid_approval_committee",
			"dt": "Committee",
			"fieldname": "is_technical_bid_approval_committee",
			"fieldtype": "Check",
			"label": "Technical Bid Approval Committee",
			"insert_after": "minimum_no_of_members_needed_to_open",
			"description": "Allow this committee to be selected as the RFQ technical evaluation approval committee.",
		},
	]
	for field in fields:
		_create_custom_field(field)


def _create_custom_field(field):
	if frappe.db.exists("Custom Field", field["name"]):
		return
	doc = frappe.get_doc({"doctype": "Custom Field", **field})
	doc.insert(ignore_permissions=True)


def _set_existing_defaults():
	if frappe.db.has_column("Request for Quotation", "technical_evaluation_threshold"):
		frappe.db.sql(
			"""
			UPDATE `tabRequest for Quotation`
			SET technical_evaluation_threshold = 60
			WHERE technical_evaluation_threshold IS NULL
			   OR technical_evaluation_threshold = 0
			"""
		)
	if frappe.db.has_column("Request for Quotation", "technical_evaluation_status"):
		frappe.db.sql(
			"""
			UPDATE `tabRequest for Quotation`
			SET technical_evaluation_status = 'Not Started'
			WHERE technical_evaluation_status IS NULL
			   OR technical_evaluation_status = ''
			"""
		)
