# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from vendor_app.utils.supplier_portal import get_unique_supplier_for_user
from vendor_app.www.rfqs import get_rfqs_for_supplier
from vendor_app.www.supplier_quotations import get_supplier_quotations_for_supplier


def get_context(context):
	context.no_cache = 1
	context.title = _("Vendor Portal")
	supplier = get_unique_supplier_for_user()
	context.supplier = supplier
	context.registration_pending = frappe.form_dict.get("registration_pending")

	if supplier:
		rfqs = get_rfqs_for_supplier(supplier)
		supplier_quotations = get_supplier_quotations_for_supplier(supplier)

		context.rfq_count = len(rfqs)
		context.open_rfq_count = len([r for r in rfqs if not r.get("is_expired") and not r.get("submitted_quotation_name")])
		context.submitted_rfq_count = len([r for r in rfqs if r.get("submitted_quotation_name")])
		context.closed_rfq_count = len([r for r in rfqs if r.get("is_expired")])
		context.pending_rfq_count = len([r for r in rfqs if r.get("quote_status") == "Pending" and not r.get("is_expired")])
		context.quotation_count = len(supplier_quotations)
		context.draft_quotation_count = len([q for q in supplier_quotations if q.get("is_draft")])
		context.submitted_quotation_count = len([q for q in supplier_quotations if q.get("is_submitted")])
		context.recent_rfqs = rfqs[:5]
		context.recent_quotations = supplier_quotations[:5]
	else:
		context.rfq_count = 0
		context.open_rfq_count = 0
		context.submitted_rfq_count = 0
		context.closed_rfq_count = 0
		context.pending_rfq_count = 0
		context.quotation_count = 0
		context.draft_quotation_count = 0
		context.submitted_quotation_count = 0
		context.recent_rfqs = []
		context.recent_quotations = []
	
	context.pathname = "vendor_portal"
