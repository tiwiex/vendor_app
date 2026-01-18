# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe

def execute():
	"""
	Patch to fix Supplier Quotations stuck in 'Submitted' workflow state.
	Updates them to 'Sealed' state to match the new workflow.
	"""
	# Get all Supplier Quotations in Submitted state
	quotations = frappe.get_all(
		"Supplier Quotation",
		filters={
			"workflow_state": "Submitted",
			"docstatus": 1
		},
		fields=["name", "workflow_state"]
	)
	
	if not quotations:
		print("No quotations found in 'Submitted' state")
		return
	
	print(f"Found {len(quotations)} quotations in 'Submitted' state")
	
	# Update each to Sealed
	for quotation in quotations:
		try:
			frappe.db.set_value(
				"Supplier Quotation",
				quotation.name,
				"workflow_state",
				"Sealed",
				update_modified=False
			)
			print(f"✓ Updated {quotation.name} to Sealed")
			
			# Log the action
			comment = frappe.get_doc({
				"doctype": "Comment",
				"comment_type": "Info",
				"reference_doctype": "Supplier Quotation",
				"reference_name": quotation.name,
				"content": "<strong>Workflow State Corrected</strong><br>Changed from 'Submitted' to 'Sealed' via system patch",
				"comment_by": "Administrator"
			})
			comment.insert(ignore_permissions=True)
			
		except Exception as e:
			frappe.log_error(f"Error updating {quotation.name}: {str(e)}", "Fix Submitted Quotations")
			print(f"✗ Error updating {quotation.name}: {str(e)}")
	
	frappe.db.commit()
	print(f"Successfully updated {len(quotations)} quotations to 'Sealed' state")



