import frappe
from frappe import _
from frappe.utils import flt, now_datetime


TECHNICAL_EVALUATION_DOCTYPE = "Vendor Technical Evaluation"
TECHNICAL_OPENED = "Technical Opened"
COMMERCIAL_OPENED = "Open"
TECHNICAL_FAILED = "Technical Failed"


@frappe.whitelist()
def get_or_create_for_rfq(rfq_name):
	if not frappe.has_permission("Request for Quotation", "read", rfq_name):
		frappe.throw(_("You do not have permission to view this RFQ."), frappe.PermissionError)

	existing = frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{"request_for_quotation": rfq_name, "workflow_state": ["!=", "Rejected"]},
		"name",
		order_by="modified desc",
	)
	if existing:
		return {"name": existing}

	if not frappe.has_permission(TECHNICAL_EVALUATION_DOCTYPE, "create"):
		frappe.throw(_("You do not have permission to create a technical evaluation."), frappe.PermissionError)

	rfq = frappe.get_doc("Request for Quotation", rfq_name)
	doc = frappe.new_doc(TECHNICAL_EVALUATION_DOCTYPE)
	doc.request_for_quotation = rfq.name
	doc.rfq_title = rfq.get("rfq_title") or rfq.get("title") or rfq.name
	doc.company = rfq.get("company")
	doc.technical_evaluation_threshold = flt(rfq.get("technical_evaluation_threshold") or 60)
	doc.workflow_state = "Draft"
	_add_supplier_rows(doc, rfq.name)
	doc.insert(ignore_permissions=True)
	frappe.db.commit()
	return {"name": doc.name}


@frappe.whitelist()
def submit_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	if doc.workflow_state not in ("Draft", "Rejected"):
		frappe.throw(_("Only draft or rejected technical evaluations can be submitted."))
	_validate_scores(doc)
	doc.workflow_state = "Pending Final Approval"
	doc.submitted_by = frappe.session.user
	doc.submitted_on = now_datetime()
	if remarks:
		doc.evaluation_summary = remarks
	doc.save(ignore_permissions=True)
	share_with_final_approvers(doc)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state}


@frappe.whitelist()
def approve_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	if doc.workflow_state != "Pending Final Approval":
		frappe.throw(_("Only technical evaluations pending final approval can be approved."))
	_validate_final_approver(doc)
	_validate_scores(doc)
	doc.workflow_state = "Approved"
	doc.approved_by = frappe.session.user
	doc.approved_on = now_datetime()
	if remarks:
		doc.approval_remarks = remarks
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state}


@frappe.whitelist()
def reject_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	if doc.workflow_state != "Pending Final Approval":
		frappe.throw(_("Only technical evaluations pending final approval can be rejected."))
	_validate_final_approver(doc)
	doc.workflow_state = "Rejected"
	doc.approved_by = None
	doc.approved_on = None
	doc.approval_remarks = remarks or ""
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state}


def get_approved_evaluation(rfq_name):
	return frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{"request_for_quotation": rfq_name, "workflow_state": "Approved"},
		"name",
		order_by="approved_on desc, modified desc",
	)


def apply_approved_results_for_commercial_opening(rfq_name):
	evaluation_name = get_approved_evaluation(rfq_name)
	if not evaluation_name:
		threshold = frappe.db.get_value("Request for Quotation", rfq_name, "technical_evaluation_threshold") or 60
		frappe.throw(
			_(
				"Commercial bids for {0} cannot be opened until the technical evaluation workflow is approved. Current threshold: {1}%."
			).format(rfq_name, threshold)
		)

	doc = frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, evaluation_name)
	rows = [row for row in (doc.get("supplier_results") or []) if row.supplier_quotation]
	passed = {row.supplier_quotation for row in rows if row.passed}
	failed = {row.supplier_quotation for row in rows if row.supplier_quotation and not row.passed}
	technical_opened = set(_get_rfq_supplier_quotations(rfq_name, TECHNICAL_OPENED))
	missing = sorted(technical_opened - passed - failed)
	if missing:
		frappe.throw(
			_("Technical evaluation {0} is missing score rows for: {1}.").format(
				evaluation_name, ", ".join(missing)
			)
		)
	if not passed:
		frappe.throw(_("No supplier met the technical threshold for {0}; commercial bids cannot be opened.").format(rfq_name))

	for supplier_quotation in failed:
		if supplier_quotation in technical_opened:
			frappe.db.set_value(
				"Supplier Quotation",
				supplier_quotation,
				"submission_status",
				TECHNICAL_FAILED,
				update_modified=False,
			)
	frappe.db.commit()
	return {"evaluation": evaluation_name, "passed": sorted(passed), "failed": sorted(failed)}


def validate_technical_evaluation(doc, method=None):
	if not doc.technical_evaluation_threshold and doc.request_for_quotation:
		doc.technical_evaluation_threshold = frappe.db.get_value(
			"Request for Quotation", doc.request_for_quotation, "technical_evaluation_threshold"
		) or 60
	if flt(doc.technical_evaluation_threshold) <= 0 or flt(doc.technical_evaluation_threshold) > 100:
		frappe.throw(_("Technical Evaluation Threshold must be greater than 0 and not more than 100."))
	for row in doc.get("supplier_results") or []:
		row.passed = 1 if flt(row.score) >= flt(doc.technical_evaluation_threshold) else 0
	_validate_workflow_transition(doc)


def handle_technical_evaluation_update(doc, method=None):
	if doc.workflow_state == "Pending Final Approval":
		share_with_final_approvers(doc)


def share_with_final_approvers(doc):
	for row in doc.get("final_approvers") or []:
		if not row.user:
			continue
		frappe.share.add(
			TECHNICAL_EVALUATION_DOCTYPE,
			doc.name,
			row.user,
			read=1,
			write=1,
			share=0,
			notify=0,
		)


def _get_evaluation_doc(evaluation, permission_type):
	if not evaluation or not frappe.db.exists(TECHNICAL_EVALUATION_DOCTYPE, evaluation):
		frappe.throw(_("Select a valid technical evaluation."))
	if not frappe.has_permission(TECHNICAL_EVALUATION_DOCTYPE, permission_type, evaluation):
		doc = frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, evaluation)
		if _is_selected_final_approver(doc):
			return doc
		frappe.throw(_("You do not have permission for this technical evaluation."), frappe.PermissionError)
	return frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, evaluation)


def _validate_scores(doc):
	rows = doc.get("supplier_results") or []
	if not rows:
		frappe.throw(_("Add supplier score rows before submitting technical evaluation."))
	for row in rows:
		if row.score in (None, ""):
			frappe.throw(_("Enter a technical score for supplier quotation {0}.").format(row.supplier_quotation))
		if flt(row.score) < 0 or flt(row.score) > 100:
			frappe.throw(_("Technical scores must be between 0 and 100."))


def _validate_final_approver(doc):
	approvers = {row.user for row in (doc.get("final_approvers") or []) if row.user}
	if not approvers:
		frappe.throw(_("Add at least one final technical approver."))
	if _is_selected_final_approver(doc) or _has_role("System Manager") or _has_role("Purchase Manager"):
		return
	frappe.throw(_("Only a selected final technical approver can approve or reject this evaluation."), frappe.PermissionError)


def _validate_workflow_transition(doc):
	if doc.is_new():
		return
	old = doc.get_doc_before_save()
	if not old or old.workflow_state == doc.workflow_state:
		return
	if doc.workflow_state == "Pending Final Approval":
		_validate_scores(doc)
		doc.submitted_by = doc.submitted_by or frappe.session.user
		doc.submitted_on = doc.submitted_on or now_datetime()
	elif doc.workflow_state in ("Approved", "Rejected"):
		_validate_final_approver(doc)
		if doc.workflow_state == "Approved":
			doc.approved_by = doc.approved_by or frappe.session.user
			doc.approved_on = doc.approved_on or now_datetime()


def _is_selected_final_approver(doc):
	return frappe.session.user in {row.user for row in (doc.get("final_approvers") or []) if row.user}


def _add_supplier_rows(doc, rfq_name):
	for row in _get_rfq_supplier_quotation_rows(rfq_name, TECHNICAL_OPENED):
		doc.append(
			"supplier_results",
			{
				"supplier_quotation": row.name,
				"supplier": row.supplier,
				"score": 0,
				"passed": 0,
			},
		)


def _get_rfq_supplier_quotations(rfq_name, submission_status):
	return [row.name for row in _get_rfq_supplier_quotation_rows(rfq_name, submission_status)]


def _get_rfq_supplier_quotation_rows(rfq_name, submission_status):
	if not frappe.db.has_column("Supplier Quotation", "submission_status"):
		return []
	return frappe.db.sql(
		"""
		SELECT DISTINCT sq.name, sq.supplier
		FROM `tabSupplier Quotation` sq
		INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
		WHERE sq.docstatus = 1
		  AND sqi.request_for_quotation = %(rfq_name)s
		  AND sq.submission_status = %(submission_status)s
		ORDER BY sq.name
		""",
		{"rfq_name": rfq_name, "submission_status": submission_status},
		as_dict=True,
	)


def _has_role(role):
	return role in frappe.get_roles(frappe.session.user)
