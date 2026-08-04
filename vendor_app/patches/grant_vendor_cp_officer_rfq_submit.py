import frappe


ROLE = "Vendor C&P Officer"
DOCTYPE = "Request for Quotation"


def execute():
	if not frappe.db.exists("Role", ROLE):
		return

	name = frappe.db.get_value("Custom DocPerm", {"parent": DOCTYPE, "role": ROLE, "permlevel": 0}, "name")
	if name:
		doc = frappe.get_doc("Custom DocPerm", name)
	else:
		doc = frappe.new_doc("Custom DocPerm")
		doc.parent = DOCTYPE
		doc.parenttype = "DocType"
		doc.parentfield = "permissions"
		doc.role = ROLE
		doc.permlevel = 0

	doc.read = 1
	doc.write = 1
	doc.create = 1
	doc.submit = 1
	doc.cancel = 0
	doc.amend = 1
	doc.report = 1
	doc.export = 1
	doc.email = 1
	doc.print = 1
	doc.save(ignore_permissions=True)
	frappe.clear_cache(doctype=DOCTYPE)
