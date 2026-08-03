from importlib import import_module

import frappe

ORIGINAL_OPEN_SUPPLIER_QUOTATIONS = (
	"rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation"
)


@frappe.whitelist()
def open_supplier_quotations(rfq_name, stage=None, todo_name=None):
	"""Guard commercial opening until the RFQ technical evaluation is approved."""
	opening_module = _get_opening_module()
	opening_stage = opening_module.get_supplier_quotation_opening_stage(rfq_name)
	if (stage or opening_stage) == "commercial":
		from vendor_app.api.technical_evaluation import apply_approved_results_for_commercial_opening

		apply_approved_results_for_commercial_opening(rfq_name)

	return opening_module.open_supplier_quotations(rfq_name=rfq_name, stage=stage, todo_name=todo_name)


def _get_opening_module():
	return import_module(ORIGINAL_OPEN_SUPPLIER_QUOTATIONS)
