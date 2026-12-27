import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter


def execute():
	"""Apply Ingentia RFQ defaults that must survive migrate on every site."""
	_set_simple_rfq_naming_series()
	_remove_rfq_workflow_state_field()
	_add_procurement_read_permissions()
	frappe.clear_cache(doctype="Request for Quotation")
	frappe.clear_cache(doctype="RFQ Opening Settings")
	frappe.db.commit()


def _set_simple_rfq_naming_series():
	filters = {
		"doc_type": "Request for Quotation",
		"field_name": "naming_series",
		"property": "options",
	}
	existing = frappe.db.get_value("Property Setter", filters, "name")
	if existing:
		frappe.db.set_value("Property Setter", existing, "value", "RFQ-.YYYY.-", update_modified=False)
	else:
		make_property_setter(
			"Request for Quotation",
			"naming_series",
			"options",
			"RFQ-.YYYY.-",
			"Text",
			validate_fields_for_doctype=False,
		)


def _remove_rfq_workflow_state_field():
	name = "Request for Quotation-workflow_state"
	if frappe.db.exists("Custom Field", name):
		frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)


def _add_procurement_read_permissions():
	if not frappe.db.exists("DocType", "RFQ Opening Settings"):
		return

	doc = frappe.get_doc("DocType", "RFQ Opening Settings")
	existing_roles = {row.role for row in doc.permissions}
	changed = False
	for role in ("Purchase Manager", "Purchase User"):
		if frappe.db.exists("Role", role) and role not in existing_roles:
			doc.append("permissions", {"role": role, "read": 1})
			changed = True

	if changed:
		doc.flags.ignore_permissions = True
		doc.save()
