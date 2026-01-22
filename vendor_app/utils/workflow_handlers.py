# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.workflow import apply_workflow


def auto_seal_bid(doc, method=None):
	"""
	Log the automatic sealing after submission.
	The workflow now transitions directly from Draft -> Sealed on submit.
	This function just logs the action for audit trail.
	"""
	# Check current workflow state
	current_state = doc.get("workflow_state")
	
	# Log if the document was just sealed
	if current_state == "Sealed":
		try:
			# Log the sealing action
			log_bid_action(
				doc=doc,
				action="Bid Sealed",
				from_state="Draft",
				to_state="Sealed",
				user=frappe.session.user,
				notes="Automatically sealed upon submission"
			)
			
		except Exception as e:
			frappe.log_error(
				f"Error logging bid seal for {doc.name}: {str(e)}",
				"Bid Seal Logging Error"
			)


def log_bid_action(doc, action, from_state, to_state, user, notes=None):
	"""
	Log bid opening/sealing actions for audit trail.
	Stores the action as a Comment for full traceability.
	"""
	try:
		comment_text = f"""
<strong>Bid Action: {action}</strong><br>
<strong>Transition:</strong> {from_state} → {to_state}<br>
<strong>Performed by:</strong> {user}<br>
<strong>Date/Time:</strong> {frappe.utils.now_datetime()}<br>
"""
		if notes:
			comment_text += f"<strong>Notes:</strong> {notes}<br>"
		
		# Create a Comment for audit trail
		comment = frappe.get_doc({
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": doc.doctype,
			"reference_name": doc.name,
			"content": comment_text,
			"comment_email": user,
			"comment_by": user
		})
		comment.insert(ignore_permissions=True)
		
		frappe.db.commit()
		
	except Exception as e:
		frappe.log_error(
			f"Error logging bid action for {doc.name}: {str(e)}",
			"Bid Action Logging Error"
		)


def on_workflow_state_change(doc, method=None):
	"""
	Hook to log workflow state changes for audit trail.
	This is called whenever a workflow state changes.
	"""
	# Get the previous state if it exists
	if doc._doc_before_save:
		previous_state = doc._doc_before_save.get("workflow_state")
		current_state = doc.get("workflow_state")
		
		if previous_state != current_state:
			# Determine the action based on the transition
			action = "State Changed"
			if current_state == "Sealed":
				action = "Bid Sealed"
			elif current_state == "Technical Opened":
				action = "Technical Bid Opened"
			elif current_state == "Commercial Opened":
				action = "Commercial Bid Opened"
			
			# Log the state change
			log_bid_action(
				doc=doc,
				action=action,
				from_state=previous_state or "None",
				to_state=current_state,
				user=frappe.session.user,
				notes=f"Workflow state changed by user action"
			)


def validate_bid_opening_permissions(doc, method=None):
	"""
	Validate that only authorized users can open sealed bids.
	This provides an additional security layer beyond workflow permissions.
	"""
	if not doc._doc_before_save:
		return
	
	previous_state = doc._doc_before_save.get("workflow_state")
	current_state = doc.get("workflow_state")
	
	# Check if someone is trying to open a sealed bid
	if previous_state == "Sealed" and current_state in ["Technical Opened", "Commercial Opened"]:
		# Check if user has Bid Opening Committee role
		if not ("Vendor Bid Opening Committee" in frappe.get_roles() or "System Manager" in frappe.get_roles()):
			frappe.throw(
				_("Only Bid Opening Committee members can open sealed bids"),
				frappe.PermissionError
			)
