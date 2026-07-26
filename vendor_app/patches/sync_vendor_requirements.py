from vendor_app.requirements_source import get_vendor_requirement_rows
import frappe


def execute() -> None:
	sync_vendor_requirements()


def sync_vendor_requirements() -> dict:
	created = 0
	updated = 0
	for row in get_vendor_requirement_rows():
		name = frappe.db.exists("Vendor Requirement", row["requirement_id"])
		if name:
			doc = frappe.get_doc("Vendor Requirement", name)
			updated += 1
		else:
			doc = frappe.new_doc("Vendor Requirement")
			created += 1
		for fieldname, value in row.items():
			doc.set(fieldname, value)
		doc.save(ignore_permissions=True)
	frappe.db.commit()
	return {"created": created, "updated": updated}
