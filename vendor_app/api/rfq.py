import frappe
from frappe import _
from frappe.utils import now_datetime

from vendor_app.utils.supplier_portal import get_rfq_closing_datetime


@frappe.whitelist()
def extend_rfq_deadline(rfq_name, closing_date, closing_time=None, reason=None):
	if not rfq_name or not frappe.db.exists("Request for Quotation", rfq_name):
		frappe.throw(_("Select a valid RFQ."))
	if not frappe.has_permission("Request for Quotation", "write", rfq_name):
		frappe.throw(_("You do not have permission to update this RFQ."), frappe.PermissionError)

	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Enter a reason for extending the submission deadline."))

	doc = frappe.get_doc("Request for Quotation", rfq_name)
	if doc.docstatus != 1:
		frappe.throw(_("Only submitted RFQs can be reopened by extending the submission deadline."))
	if (doc.status or "") == "Cancelled":
		frappe.throw(_("Cancelled RFQs cannot be reopened."))

	new_closing = get_rfq_closing_datetime(closing_date, closing_time)
	if not new_closing:
		frappe.throw(_("Enter a valid closing date and time."))
	if new_closing <= now_datetime():
		frappe.throw(_("The new submission deadline must be in the future."))

	old_closing = get_rfq_closing_datetime(doc.get("closing_date"), doc.get("closing_time"))
	if old_closing and new_closing == old_closing:
		frappe.throw(_("Select a different submission deadline to reopen this RFQ."))

	values = {"closing_date": closing_date, "closing_time": closing_time}
	if hasattr(doc, "status") and (doc.status or "") == "Closed":
		values["status"] = "Submitted"
	frappe.db.set_value("Request for Quotation", rfq_name, values, update_modified=True)

	comment = _(
		"Submission deadline changed from {0} to {1}. Reason: {2}"
	).format(
		old_closing.strftime("%Y-%m-%d %H:%M:%S") if old_closing else "-",
		new_closing.strftime("%Y-%m-%d %H:%M:%S"),
		reason,
	)
	doc.add_comment("Comment", comment)
	frappe.db.commit()
	return {
		"name": rfq_name,
		"closing_date": closing_date,
		"closing_time": closing_time,
		"closing_datetime": new_closing.strftime("%Y-%m-%d %H:%M:%S"),
	}
