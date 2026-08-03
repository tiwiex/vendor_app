from importlib import import_module

import frappe
from frappe import _
from frappe.utils import now_datetime


ORIGINAL_OPEN_SUPPLIER_QUOTATIONS = (
	"rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation"
)


@frappe.whitelist()
def open_supplier_quotations(rfq_name, stage=None, todo_name=None):
	"""Guard commercial opening until the RFQ technical evaluation is approved."""
	opening_module = _get_opening_module()
	opening_stage = opening_module.get_supplier_quotation_opening_stage(rfq_name)
	if (stage or opening_stage) == "commercial":
		_validate_commercial_opening_allowed(rfq_name)

	return opening_module.open_supplier_quotations(rfq_name=rfq_name, stage=stage, todo_name=todo_name)


@frappe.whitelist()
def approve_technical_evaluation(rfq_name, status, remarks=None):
	if not frappe.has_permission("Request for Quotation", "write", rfq_name):
		frappe.throw(_("You do not have permission to approve technical evaluation for this RFQ."), frappe.PermissionError)
	_validate_technical_approval_authority(rfq_name)

	status = (status or "").strip()
	if status not in {"Pending Approval", "Approved", "Rejected"}:
		frappe.throw(_("Select a valid technical evaluation status."))

	_update_technical_evaluation_status(rfq_name, status, remarks)
	return {"rfq_name": rfq_name, "technical_evaluation_status": status}


def _validate_commercial_opening_allowed(rfq_name):
	if not _has_rfq_field("technical_evaluation_status"):
		return

	values = frappe.db.get_value(
		"Request for Quotation",
		rfq_name,
		["technical_evaluation_status", "technical_evaluation_threshold", "technical_approval_committee"],
		as_dict=True,
	)
	if not values:
		frappe.throw(_("Request for Quotation {0} was not found.").format(rfq_name))

	if values.technical_evaluation_status != "Approved":
		threshold = values.technical_evaluation_threshold or 60
		frappe.throw(
			_(
				"Commercial bids for {0} cannot be opened until the technical evaluation is approved. Current threshold: {1}%."
			).format(rfq_name, threshold)
		)


def _validate_technical_approval_authority(rfq_name):
	if not _has_rfq_field("technical_approval_committee"):
		return
	committee = frappe.db.get_value("Request for Quotation", rfq_name, "technical_approval_committee")
	if not committee:
		return
	if _has_role("System Manager") or _has_role("Purchase Manager"):
		return

	user_signature = frappe.db.get_value("User Signature", {"user": frappe.session.user}, "name")
	if user_signature and frappe.db.exists(
		"Committee Member",
		{"parent": committee, "user_id": user_signature},
	):
		return

	frappe.throw(
		_("Only the selected technical approval committee can approve or reject this RFQ's technical evaluation."),
		frappe.PermissionError,
	)


def _update_technical_evaluation_status(rfq_name, status, remarks=None):
	if not _has_rfq_field("technical_evaluation_status"):
		frappe.throw(_("Technical evaluation fields have not been installed. Run migrations first."))

	values = {
		"technical_evaluation_status": status,
		"technical_evaluation_remarks": remarks or "",
	}
	if status == "Approved":
		values.update(
			{
				"technical_evaluation_approved_by": frappe.session.user,
				"technical_evaluation_approved_on": now_datetime(),
			}
		)
	else:
		values.update(
			{
				"technical_evaluation_approved_by": None,
				"technical_evaluation_approved_on": None,
			}
		)

	frappe.db.set_value("Request for Quotation", rfq_name, values)


def _get_opening_module():
	return import_module(ORIGINAL_OPEN_SUPPLIER_QUOTATIONS)


def _has_rfq_field(fieldname):
	return frappe.db.has_column("Request for Quotation", fieldname)


def _has_role(role):
	return role in frappe.get_roles(frappe.session.user)
