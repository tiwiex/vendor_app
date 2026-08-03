import frappe
from frappe import _
from vendor_app.api.registration import DEFAULT_REQUIREMENTS


def get_context(context):
	context.no_cache = 1
	context.title = _("Vendor Registration")
	context.pathname = "vendor_registration"
	context.requirements = DEFAULT_REQUIREMENTS
