import frappe


APPROVER_ROLE = "Vendor Registration Approver"
WORKFLOW_NAME = "Vendor Registration Approval"
STATES = (
	("Draft", "Primary", 0),
	("Pending Review", "Warning", 0),
	("Approved", "Success", 0),
	("Rejected", "Danger", 0),
)


def execute():
	ensure_role(APPROVER_ROLE)
	for action in ("Complete", "Reopen for Editing", "Approve", "Reject"):
		ensure_action(action)
	for state, style, _docstatus in STATES:
		ensure_state(state, style)
	setup_workflow()


def ensure_role(role_name):
	if frappe.db.exists("Role", role_name):
		return
	role = frappe.new_doc("Role")
	role.role_name = role_name
	role.desk_access = 1
	role.is_custom = 1
	role.insert(ignore_permissions=True)


def ensure_action(action):
	if not frappe.db.exists("Workflow Action Master", action):
		frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(ignore_permissions=True)


def ensure_state(state, style):
	if frappe.db.exists("Workflow State", state):
		doc = frappe.get_doc("Workflow State", state)
		doc.style = style
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": style}).insert(ignore_permissions=True)


def setup_workflow():
	if frappe.db.exists("Workflow", WORKFLOW_NAME):
		workflow = frappe.get_doc("Workflow", WORKFLOW_NAME)
		workflow.states = []
		workflow.transitions = []
	else:
		workflow = frappe.new_doc("Workflow")
		workflow.workflow_name = WORKFLOW_NAME
	workflow.document_type = "Vendor Registration"
	workflow.workflow_state_field = "status"
	workflow.is_active = 1
	workflow.send_email_alert = 0
	workflow.append("states", {"state": "Draft", "doc_status": 0, "allow_edit": "Vendor C&P Officer"})
	workflow.append("states", {"state": "Pending Review", "doc_status": 0, "allow_edit": "Vendor C&P Officer", "message": "Vendor registration is awaiting document review and approval."})
	workflow.append("states", {"state": "Approved", "doc_status": 0, "allow_edit": "System Manager"})
	workflow.append("states", {"state": "Rejected", "doc_status": 0, "allow_edit": "Vendor C&P Officer", "message": "Vendor registration was rejected. Review notes should explain the decision."})
	workflow.append("transitions", {"state": "Draft", "action": "Complete", "next_state": "Pending Review", "allowed": "Vendor C&P Officer", "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Pending Review", "action": "Reopen for Editing", "next_state": "Draft", "allowed": "Vendor C&P Officer", "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Rejected", "action": "Reopen for Editing", "next_state": "Draft", "allowed": "Vendor C&P Officer", "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Pending Review", "action": "Approve", "next_state": "Approved", "allowed": APPROVER_ROLE, "allow_self_approval": 1})
	workflow.append("transitions", {"state": "Pending Review", "action": "Reject", "next_state": "Rejected", "allowed": APPROVER_ROLE, "allow_self_approval": 1})
	workflow.save(ignore_permissions=True) if workflow.name else workflow.insert(ignore_permissions=True)
