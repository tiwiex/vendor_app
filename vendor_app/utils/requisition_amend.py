import frappe
from frappe import _
from frappe.utils import nowdate


def get_latest_requisition_amendment(name):
	"""Return the newest amendment in a returned requisition chain."""
	current = name
	seen = set()
	while current and current not in seen:
		seen.add(current)
		amendment = frappe.db.get_value(
			"Material Request",
			{"amended_from": current},
			"name",
			order_by="creation desc",
		)
		if not amendment:
			return current if current != name else None
		current = amendment
	return current if current != name else None


def resolve_open_requisition_name(name):
	"""Open the editable amendment for a returned requisition."""
	if not name or not frappe.db.exists("Material Request", name):
		return name
	docstatus, state = frappe.db.get_value(
		"Material Request",
		name,
		["docstatus", "custom_requisition_approval_state"]
		if frappe.db.has_column("Material Request", "custom_requisition_approval_state")
		else ["docstatus", "name"],
	) or (None, None)
	amendment = get_latest_requisition_amendment(name)
	if amendment:
		return amendment
	if docstatus == 1 and state == "Returned":
		amended = amend_returned_requisition(frappe.get_doc("Material Request", name))
		return amended.name
	if docstatus != 2:
		return name
	if frappe.db.has_column("Material Request", "custom_requisition_approval_state") and state not in (None, "", "Returned"):
		return name
	if state == "Returned":
		amended = amend_returned_requisition(frappe.get_doc("Material Request", name))
		return amended.name
	return name


def amend_returned_requisition(doc):
	"""Cancel a returned submitted requisition and create an editable amendment."""
	if not doc or doc.doctype != "Material Request":
		frappe.throw(_("Select a valid requisition."))

	existing = get_latest_requisition_amendment(doc.name)
	if existing:
		return frappe.get_doc("Material Request", existing)

	original_owner = doc.owner
	return_reason = doc.get("custom_requisition_return_reason")
	returned_by = doc.get("custom_requisition_approved_by")
	returned_on = doc.get("custom_requisition_approved_on")

	if doc.docstatus == 1:
		doc.flags.ignore_permissions = True
		doc.cancel()
		doc.reload()
	elif doc.docstatus != 2:
		frappe.throw(_("Only submitted or cancelled returned requisitions can be amended."))

	amended = frappe.copy_doc(doc)
	amended.amended_from = doc.name
	amended.amendment_date = nowdate()
	amended.docstatus = 0
	if amended.meta.has_field("status"):
		amended.status = "Draft"
	if amended.meta.has_field("custom_requisition_approval_state"):
		amended.custom_requisition_approval_state = "Returned"
	if amended.meta.has_field("custom_requisition_return_reason"):
		amended.custom_requisition_return_reason = return_reason
	if amended.meta.has_field("custom_requisition_approved_by"):
		amended.custom_requisition_approved_by = returned_by
	if amended.meta.has_field("custom_requisition_approved_on"):
		amended.custom_requisition_approved_on = returned_on
	amended.flags.ignore_permissions = True
	amended.insert()
	if original_owner and amended.owner != original_owner:
		frappe.db.set_value("Material Request", amended.name, "owner", original_owner, update_modified=False)
		amended.owner = original_owner
	amended.add_comment(
		"Comment",
		_("Requisition returned for correction. Amend this draft and submit it again."),
	)
	return amended


def amend_existing_returned_requisitions():
	"""Convert already returned submitted requisitions into editable amendments."""
	if not frappe.db.has_column("Material Request", "custom_requisition_approval_state"):
		return []
	names = frappe.get_all(
		"Material Request",
		filters={"docstatus": 1, "custom_requisition_approval_state": "Returned"},
		pluck="name",
	)
	amended = []
	for name in names:
		doc = frappe.get_doc("Material Request", name)
		amended.append(amend_returned_requisition(doc).name)
	return amended
