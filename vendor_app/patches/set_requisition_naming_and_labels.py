import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter


DEFAULT_SERIES = "REQ-.YYYY.-"
LEGACY_SERIES = "MAT-MR-.YYYY.-"
SERIES_OPTIONS = f"{DEFAULT_SERIES}\n{LEGACY_SERIES}"


def execute():
	"""Show Material Request as Requisition and number new records with REQ-."""
	make_property_setter(
		"Material Request",
		"naming_series",
		"options",
		SERIES_OPTIONS,
		"Text",
		validate_fields_for_doctype=False,
	)
	make_property_setter(
		"Material Request",
		"naming_series",
		"default",
		DEFAULT_SERIES,
		"Text",
		validate_fields_for_doctype=False,
	)
	frappe.clear_cache(doctype="Material Request")
	frappe.db.commit()
