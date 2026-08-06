import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


WORKFLOW_NAME = "Vendor Technical Evaluation Approval"
EVALUATOR_ROLE = "Vendor Technical Evaluator"
APPROVER_ROLE = "Vendor Technical Approver"
FINAL_APPROVAL_REQUEST_ROLES = (
	"Vendor C&P Officer",
	"Vendor Bid Opening Committee",
	"Vendor Bid Unsealer",
	"Purchase User",
	"Purchase Manager",
	"System Manager",
)
FINAL_APPROVAL_TRANSITION_ROLES = (APPROVER_ROLE,) + FINAL_APPROVAL_REQUEST_ROLES


def execute():
	ensure_roles()
	ensure_workflow_actions()
	ensure_workflow_states()
	ensure_final_approval_committee_field()
	ensure_default_final_approval_committee()
	ensure_doctypes()
	ensure_unique_evaluator_request_index()
	ensure_rfq_threshold_field()
	remove_rfq_status_gate_fields()
	allow_technical_failed_supplier_quotation_status()
	setup_workflow()
	frappe.clear_cache(doctype="Request for Quotation")
	frappe.clear_cache(doctype="Supplier Quotation")
	frappe.clear_cache(doctype="Vendor Technical Evaluation")
	frappe.db.commit()


def ensure_roles():
	for role_name in (EVALUATOR_ROLE, APPROVER_ROLE):
		if frappe.db.exists("Role", role_name):
			continue
		role = frappe.new_doc("Role")
		role.role_name = role_name
		role.desk_access = 1
		role.is_custom = 1
		role.insert(ignore_permissions=True)


def ensure_workflow_actions():
	for action in ("Submit Evaluation", "Send for Approval", "Approve", "Reject", "Revise"):
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)


def ensure_workflow_states():
	states = (
		("Draft", "Primary"),
		("Evaluation Submitted", "Info"),
		("Pending Final Approval", "Warning"),
		("Approved", "Success"),
		("Rejected", "Danger"),
	)
	for state, style in states:
		if frappe.db.exists("Workflow State", state):
			doc = frappe.get_doc("Workflow State", state)
			doc.style = style
			doc.save(ignore_permissions=True)
		else:
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": style}).insert(
				ignore_permissions=True
			)


def ensure_final_approval_committee_field():
	create_custom_fields(
		{
			"Committee": [
				{
					"fieldname": "is_technical_bid_final_approval_committee",
					"fieldtype": "Check",
					"label": "Technical Bid Final Approval Committee",
					"insert_after": "minimum_no_of_members_needed_to_open",
					"description": "Allow this committee to be selected as the default final approval group when sending RFQs for technical evaluation.",
				}
			]
		},
		update=True,
	)


def ensure_default_final_approval_committee():
	if not frappe.db.has_column("Committee", "is_technical_bid_final_approval_committee"):
		return
	if frappe.db.exists("Committee", {"is_technical_bid_final_approval_committee": 1, "disabled": 0}):
		return
	committee_name = "Technical Bid Final Approval Committee"
	if frappe.db.exists("Committee", committee_name):
		doc = frappe.get_doc("Committee", committee_name)
	else:
		doc = frappe.new_doc("Committee")
		doc.committee_name = committee_name
		doc.minimum_no_of_members_needed_to_open = 1
		doc.opening_minutes = 1
		doc.committee_register = 1
		doc.evaluation_minutes = 1
		doc.append("committee_members", {"user_id": ensure_user_signature(frappe.session.user)})
	doc.is_technical_bid_final_approval_committee = 1
	doc.save(ignore_permissions=True) if doc.name else doc.insert(ignore_permissions=True)


def ensure_user_signature(user):
	if frappe.db.exists("User Signature", user):
		return user
	signature = frappe.new_doc("User Signature")
	signature.user = user
	signature.insert(ignore_permissions=True)
	return signature.name


def ensure_doctypes():
	ensure_supplier_result_doctype()
	ensure_final_approver_doctype()
	ensure_evaluation_doctype()
	ensure_evaluation_fields()
	remove_evaluator_child_table()


def ensure_supplier_result_doctype():
	if frappe.db.exists("DocType", "Vendor Technical Evaluation Supplier"):
		return
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": "Vendor Technical Evaluation Supplier",
			"module": "Vendor App",
			"custom": 1,
			"istable": 1,
			"editable_grid": 1,
			"fields": [
				{"fieldname": "supplier_quotation", "fieldtype": "Link", "options": "Supplier Quotation", "label": "Supplier Quotation", "reqd": 1, "in_list_view": 1},
				{"fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "label": "Supplier", "in_list_view": 1},
				{"fieldname": "score", "fieldtype": "Percent", "label": "Score (%)", "reqd": 1, "in_list_view": 1},
				{"fieldname": "passed", "fieldtype": "Check", "label": "Passed", "read_only": 1, "in_list_view": 1},
				{"fieldname": "evaluator", "fieldtype": "Link", "options": "User", "label": "Evaluator"},
				{"fieldname": "remarks", "fieldtype": "Small Text", "label": "Remarks"},
			],
		}
	)
	doc.insert(ignore_permissions=True)


def ensure_final_approver_doctype():
	if frappe.db.exists("DocType", "Vendor Technical Evaluation Approver"):
		return
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": "Vendor Technical Evaluation Approver",
			"module": "Vendor App",
			"custom": 1,
			"istable": 1,
			"editable_grid": 1,
			"fields": [
				{"fieldname": "user", "fieldtype": "Link", "options": "User", "label": "User", "reqd": 1, "in_list_view": 1},
				{"fieldname": "full_name", "fieldtype": "Data", "label": "Full Name", "fetch_from": "user.full_name", "read_only": 1, "in_list_view": 1},
			],
		}
	)
	doc.insert(ignore_permissions=True)


def ensure_evaluation_doctype():
	if frappe.db.exists("DocType", "Vendor Technical Evaluation"):
		return
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": "Vendor Technical Evaluation",
			"module": "Vendor App",
			"custom": 1,
			"autoname": "VTE-.YYYY.-.#####",
			"allow_import": 1,
			"track_changes": 1,
			"fields": [
				{"fieldname": "workflow_state", "fieldtype": "Select", "label": "Workflow State", "options": "Draft\nEvaluation Submitted\nPending Final Approval\nApproved\nRejected", "default": "Draft", "read_only": 1, "in_list_view": 1, "in_standard_filter": 1},
				{"fieldname": "request_for_quotation", "fieldtype": "Link", "options": "Request for Quotation", "label": "Request for Quotation", "reqd": 1, "in_list_view": 1, "in_standard_filter": 1},
				{"fieldname": "rfq_title", "fieldtype": "Data", "label": "RFQ Title", "read_only": 1},
				{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": "Company", "read_only": 1, "in_standard_filter": 1},
				{"fieldname": "technical_evaluation_threshold", "fieldtype": "Percent", "label": "Technical Evaluation Threshold (%)", "reqd": 1, "read_only": 1, "in_list_view": 1},
				{"fieldname": "assigned_evaluator", "fieldtype": "Link", "options": "User", "label": "Assigned Evaluator", "read_only": 1, "in_list_view": 1, "in_standard_filter": 1},
				{"fieldname": "supplier_results", "fieldtype": "Table", "options": "Vendor Technical Evaluation Supplier", "label": "Supplier Scores", "reqd": 1},
				{"fieldname": "final_approval_committee", "fieldtype": "Link", "options": "Committee", "label": "Final Technical Approval Committee", "read_only": 1},
				{"fieldname": "final_approvers", "fieldtype": "Table", "options": "Vendor Technical Evaluation Approver", "label": "Final Technical Approvers", "reqd": 1},
				{"fieldname": "sent_for_evaluation_by", "fieldtype": "Link", "options": "User", "label": "Sent For Evaluation By", "read_only": 1},
				{"fieldname": "sent_for_evaluation_on", "fieldtype": "Datetime", "label": "Sent For Evaluation On", "read_only": 1},
				{"fieldname": "evaluation_summary", "fieldtype": "Small Text", "label": "Evaluation Summary"},
				{"fieldname": "submitted_by", "fieldtype": "Link", "options": "User", "label": "Submitted By", "read_only": 1},
				{"fieldname": "submitted_on", "fieldtype": "Datetime", "label": "Submitted On", "read_only": 1},
				{"fieldname": "approved_by", "fieldtype": "Link", "options": "User", "label": "Approved By", "read_only": 1},
				{"fieldname": "approved_on", "fieldtype": "Datetime", "label": "Approved On", "read_only": 1},
				{"fieldname": "approval_remarks", "fieldtype": "Small Text", "label": "Approval Remarks"},
			],
			"permissions": [
				{"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "submit": 0, "cancel": 0, "amend": 0, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
				{"role": "Purchase Manager", "read": 1, "write": 1, "create": 1, "delete": 0, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
				{"role": "Purchase User", "read": 1, "write": 1, "create": 1, "delete": 0, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
				{"role": EVALUATOR_ROLE, "read": 1, "write": 1, "create": 1, "delete": 0, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
				{"role": APPROVER_ROLE, "read": 1, "write": 1, "create": 0, "delete": 0, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1},
			],
		}
	)
	doc.insert(ignore_permissions=True)


def ensure_evaluation_fields():
	if not frappe.db.exists("DocType", "Vendor Technical Evaluation"):
		return
	doc = frappe.get_doc("DocType", "Vendor Technical Evaluation")
	doc.autoname = "VTE-.YYYY.-.#####"
	existing = {row.fieldname: row for row in doc.fields}
	workflow_state_options = "Draft\nEvaluation Submitted\nPending Final Approval\nApproved\nRejected"
	if "workflow_state" in existing:
		existing["workflow_state"].options = workflow_state_options
		existing["workflow_state"].default = "Draft"
		existing["workflow_state"].read_only = 1
	if "technical_evaluation_threshold" in existing:
		existing["technical_evaluation_threshold"].read_only = 1
	_add_field_if_missing(
		doc,
		existing,
		{
			"fieldname": "assigned_evaluator",
			"fieldtype": "Link",
			"options": "User",
			"label": "Assigned Evaluator",
			"read_only": 1,
			"in_list_view": 1,
			"in_standard_filter": 1,
		},
		before="supplier_results",
	)
	if "evaluators" in existing:
		doc.fields = [row for row in doc.fields if row.fieldname != "evaluators"]
	_add_field_if_missing(
		doc,
		existing,
		{
			"fieldname": "final_approval_committee",
			"fieldtype": "Link",
			"options": "Committee",
			"label": "Final Technical Approval Committee",
			"read_only": 1,
		},
		before="final_approvers",
	)
	_add_field_if_missing(
		doc,
		existing,
		{
			"fieldname": "sent_for_evaluation_by",
			"fieldtype": "Link",
			"options": "User",
			"label": "Sent For Evaluation By",
			"read_only": 1,
		},
		before="evaluation_summary",
	)
	_add_field_if_missing(
		doc,
		existing,
		{
			"fieldname": "sent_for_evaluation_on",
			"fieldtype": "Datetime",
			"label": "Sent For Evaluation On",
			"read_only": 1,
		},
		before="evaluation_summary",
	)
	doc.save(ignore_permissions=True)


def _add_field_if_missing(doc, existing, field, before=None):
	if field["fieldname"] in existing:
		return
	doc.append("fields", field)


def remove_evaluator_child_table():
	if frappe.db.exists("DocType", "Vendor Technical Evaluation Evaluator"):
		frappe.delete_doc("DocType", "Vendor Technical Evaluation Evaluator", ignore_permissions=True)


def ensure_unique_evaluator_request_index():
	if not frappe.db.exists("DocType", "Vendor Technical Evaluation"):
		return
	index_name = "uniq_rfq_assigned_evaluator"
	exists = frappe.db.sql(
		"""
		SELECT 1
		FROM information_schema.statistics
		WHERE table_schema = DATABASE()
		  AND table_name = 'tabVendor Technical Evaluation'
		  AND index_name = %s
		LIMIT 1
		""",
		index_name,
	)
	if exists:
		return
	frappe.db.sql(
		"""
		ALTER TABLE `tabVendor Technical Evaluation`
		ADD UNIQUE KEY `uniq_rfq_assigned_evaluator` (`request_for_quotation`, `assigned_evaluator`)
		"""
	)


def ensure_rfq_threshold_field():
	create_custom_fields(
		{
			"Request for Quotation": [
				{
					"fieldname": "technical_evaluation_section",
					"fieldtype": "Section Break",
					"label": "Technical Evaluation",
					"insert_after": "closing_time",
					"collapsible": 1,
					"allow_on_submit": 1,
				},
				{
					"fieldname": "technical_evaluation_threshold",
					"fieldtype": "Percent",
					"label": "Technical Evaluation Threshold (%)",
					"insert_after": "technical_evaluation_section",
					"default": "60",
					"allow_on_submit": 1,
					"description": "Minimum average technical score required before a supplier can progress to commercial bid opening.",
				},
			]
		},
		update=True,
	)


def remove_rfq_status_gate_fields():
	for fieldname in (
		"technical_approval_committee",
		"technical_evaluation_column_break",
		"technical_evaluation_status",
		"technical_evaluation_approved_by",
		"technical_evaluation_approved_on",
		"technical_evaluation_remarks",
	):
		name = f"Request for Quotation-{fieldname}"
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True)
	if frappe.db.exists("Custom Field", "Committee-is_technical_bid_approval_committee"):
		frappe.delete_doc("Custom Field", "Committee-is_technical_bid_approval_committee", ignore_permissions=True)


def allow_technical_failed_supplier_quotation_status():
	if not frappe.db.exists("Custom Field", "Supplier Quotation-submission_status"):
		return
	field = frappe.get_doc("Custom Field", "Supplier Quotation-submission_status")
	options = [row.strip() for row in (field.options or "").split("\n") if row.strip()]
	if "Technical Failed" not in options:
		options.append("Technical Failed")
		field.options = "\n".join(options)
		field.save(ignore_permissions=True)


def setup_workflow():
	if frappe.db.exists("Workflow", WORKFLOW_NAME):
		workflow = frappe.get_doc("Workflow", WORKFLOW_NAME)
		workflow.states = []
		workflow.transitions = []
	else:
		workflow = frappe.new_doc("Workflow")
		workflow.workflow_name = WORKFLOW_NAME
	workflow.document_type = "Vendor Technical Evaluation"
	workflow.workflow_state_field = "workflow_state"
	workflow.is_active = 1
	workflow.send_email_alert = 0
	workflow.append("states", {"state": "Draft", "doc_status": 0, "allow_edit": EVALUATOR_ROLE})
	workflow.append("states", {"state": "Evaluation Submitted", "doc_status": 0, "allow_edit": EVALUATOR_ROLE})
	workflow.append("states", {"state": "Pending Final Approval", "doc_status": 0, "allow_edit": EVALUATOR_ROLE})
	workflow.append("states", {"state": "Approved", "doc_status": 0, "allow_edit": "System Manager"})
	workflow.append("states", {"state": "Rejected", "doc_status": 0, "allow_edit": EVALUATOR_ROLE})
	workflow.append("transitions", {"state": "Draft", "action": "Submit Evaluation", "next_state": "Evaluation Submitted", "allowed": EVALUATOR_ROLE, "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Rejected", "action": "Submit Evaluation", "next_state": "Evaluation Submitted", "allowed": EVALUATOR_ROLE, "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Evaluation Submitted", "action": "Revise", "next_state": "Draft", "allowed": EVALUATOR_ROLE, "allow_self_approval": 1})
	for role in FINAL_APPROVAL_REQUEST_ROLES:
		workflow.append(
			"transitions",
			{
				"state": "Evaluation Submitted",
				"action": "Send for Approval",
				"next_state": "Pending Final Approval",
				"allowed": role,
				"allow_self_approval": 1,
			},
		)
	for role in FINAL_APPROVAL_TRANSITION_ROLES:
		workflow.append(
			"transitions",
			{
				"state": "Pending Final Approval",
				"action": "Approve",
				"next_state": "Approved",
				"allowed": role,
				"allow_self_approval": 1,
			},
		)
		workflow.append(
			"transitions",
			{
				"state": "Pending Final Approval",
				"action": "Reject",
				"next_state": "Rejected",
				"allowed": role,
				"allow_self_approval": 1,
			},
		)
	workflow.append("transitions", {"state": "Pending Final Approval", "action": "Revise", "next_state": "Draft", "allowed": EVALUATOR_ROLE, "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Rejected", "action": "Revise", "next_state": "Draft", "allowed": EVALUATOR_ROLE, "allow_self_approval": 1})
	workflow.save(ignore_permissions=True) if workflow.name else workflow.insert(ignore_permissions=True)
