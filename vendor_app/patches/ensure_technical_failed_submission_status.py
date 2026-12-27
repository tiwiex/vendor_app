import frappe


def execute():
	"""Keep Technical Failed available after two-stage opening options are applied."""
	if not frappe.db.exists("Custom Field", "Supplier Quotation-submission_status"):
		return

	field = frappe.get_doc("Custom Field", "Supplier Quotation-submission_status")
	options = [row.strip() for row in (field.options or "").split("\n") if row.strip()]
	if "Technical Failed" in options:
		return

	if "Technical Opened" in options:
		options.insert(options.index("Technical Opened") + 1, "Technical Failed")
	else:
		options.append("Technical Failed")
	field.options = "\n".join(options)
	field.save(ignore_permissions=True)
	frappe.clear_cache(doctype="Supplier Quotation")
