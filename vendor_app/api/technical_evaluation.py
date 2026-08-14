from importlib import import_module

import frappe
from frappe import _
from frappe.utils import escape_html, flt, get_url_to_form, now_datetime


TECHNICAL_EVALUATION_DOCTYPE = "Vendor Technical Evaluation"
TECHNICAL_OPENED = "Technical Opened"
COMMERCIAL_OPENED = "Open"
TECHNICAL_FAILED = "Technical Failed"
EVALUATION_SUBMITTED = "Evaluation Submitted"
EVALUATOR_ROLE = "Vendor Technical Evaluator"
FINAL_APPROVAL_TODO_PREFIX = "Complete final technical approval for evaluation"
QUOTATION_ONLY_MODE = "Quotation Only"


@frappe.whitelist()
def get_evaluation_dispatch_context(rfq_name):
	if not frappe.has_permission("Request for Quotation", "read", rfq_name):
		frappe.throw(_("You do not have permission to view this RFQ."), frappe.PermissionError)

	request_mode = _get_rfq_request_mode(rfq_name)
	stage = _get_opening_stage(rfq_name)
	active_evaluations = _get_active_evaluations(rfq_name)
	current_user_evaluation = _get_existing_evaluation_for_evaluator(rfq_name, frappe.session.user)
	threshold = _get_summary_threshold(rfq_name, active_evaluations)
	pending_final_approval = _get_pending_final_approval_for_approver(rfq_name, frappe.session.user)
	technical_enabled = request_mode != QUOTATION_ONLY_MODE
	return {
		"rfq_name": rfq_name,
		"request_mode": request_mode,
		"threshold": flt(threshold),
		"opening_stage": stage,
		"technical_enabled": int(technical_enabled),
		"can_send": technical_enabled and stage == "commercial" and not active_evaluations and _can_send_for_evaluation(rfq_name),
		"can_send_final_approval": technical_enabled and _can_send_to_final_approval(rfq_name, active_evaluations),
		"can_open_commercial_bid": technical_enabled and _can_open_commercial_bid(active_evaluations),
		"existing_evaluation": current_user_evaluation if technical_enabled else None,
		"current_user_evaluation": current_user_evaluation if technical_enabled else None,
		"pending_final_approval_evaluation": pending_final_approval if technical_enabled else None,
		"existing_evaluations": active_evaluations,
		"evaluators": get_technical_evaluator_users(),
		"final_approval_committees": get_final_approval_committees(),
		"default_final_approval_committee": get_default_final_approval_committee(),
	}


@frappe.whitelist()
def get_technical_evaluator_users():
	rows = frappe.db.sql(
		"""
		SELECT DISTINCT u.name, u.full_name, u.email
		FROM `tabUser` u
		INNER JOIN `tabHas Role` hr ON hr.parent = u.name
		WHERE hr.parenttype = 'User'
		  AND hr.role = %(role)s
		  AND u.enabled = 1
		  AND u.name NOT IN ('Guest', 'Administrator')
		ORDER BY COALESCE(NULLIF(u.full_name, ''), u.name)
		""",
		{"role": EVALUATOR_ROLE},
		as_dict=True,
	)
	return rows


@frappe.whitelist()
def send_for_evaluation(rfq_name, evaluators, threshold=None):
	_validate_rfq_supports_technical_evaluation(rfq_name)
	if not _can_send_for_evaluation(rfq_name):
		frappe.throw(_("You do not have permission to send this RFQ for evaluation."), frappe.PermissionError)
	if _get_opening_stage(rfq_name) != "commercial":
		frappe.throw(_("Technical bids must be opened before the RFQ can be sent for evaluation."))

	evaluator_users = _normalize_user_list(evaluators)
	if not evaluator_users:
		frappe.throw(_("Select at least one technical evaluator."))
	_validate_evaluators_have_role(evaluator_users)

	final_approval_committee = get_default_final_approval_committee()
	return _send_for_evaluation(rfq_name, evaluator_users, threshold, final_approval_committee)


@frappe.whitelist()
def send_for_evaluation_with_committee(rfq_name, evaluators, threshold=None, final_approval_committee=None):
	_validate_rfq_supports_technical_evaluation(rfq_name)
	if not _can_send_for_evaluation(rfq_name):
		frappe.throw(_("You do not have permission to send this RFQ for evaluation."), frappe.PermissionError)
	if _get_opening_stage(rfq_name) != "commercial":
		frappe.throw(_("Technical bids must be opened before the RFQ can be sent for evaluation."))

	evaluator_users = _normalize_user_list(evaluators)
	if not evaluator_users:
		frappe.throw(_("Select at least one technical evaluator."))
	_validate_evaluators_have_role(evaluator_users)
	return _send_for_evaluation(rfq_name, evaluator_users, threshold, final_approval_committee)


@frappe.whitelist()
def get_final_approval_committees():
	if not frappe.db.exists("DocType", "Committee") or not frappe.db.has_column(
		"Committee", "is_technical_bid_final_approval_committee"
	):
		return []
	return frappe.db.get_all(
		"Committee",
		filters={"is_technical_bid_final_approval_committee": 1, "disabled": 0},
		fields=["name", "committee_name", "minimum_no_of_members_needed_to_open"],
		order_by="modified desc",
		limit=50,
	)


def get_default_final_approval_committee():
	committees = get_final_approval_committees()
	return committees[0].name if committees else None


@frappe.whitelist()
def get_evaluation_summary(rfq_name):
	if not frappe.has_permission("Request for Quotation", "read", rfq_name):
		frappe.throw(_("You do not have permission to view this RFQ."), frappe.PermissionError)

	evaluations = _get_active_evaluations(rfq_name)
	threshold = _get_summary_threshold(rfq_name, evaluations)
	evaluation_docs = [frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, row.name) for row in evaluations]
	pending_approvals_for_user = set(_get_pending_final_approval_names_for_approver(rfq_name, frappe.session.user))
	evaluator_users = [doc.get("assigned_evaluator") for doc in evaluation_docs if doc.get("assigned_evaluator")]
	evaluator_names = _get_user_display_names(evaluator_users)
	quotations = _get_rfq_supplier_quotation_rows_for_summary(rfq_name)
	summary_rows = []

	for quotation in quotations:
		scores = []
		average_scores = []
		for doc in evaluation_docs:
			result = next(
				(row for row in (doc.get("supplier_results") or []) if row.supplier_quotation == quotation.name),
				None,
			)
			score = flt(result.score) if result else None
			should_count = doc.workflow_state in (EVALUATION_SUBMITTED, "Pending Final Approval", "Approved") and result and result.score not in (None, "")
			if should_count:
				average_scores.append(score)
			scores.append(
				{
					"evaluation": doc.name,
					"evaluator": doc.get("assigned_evaluator"),
					"evaluator_name": evaluator_names.get(doc.get("assigned_evaluator")) or doc.get("assigned_evaluator"),
					"workflow_state": doc.workflow_state,
					"score": score if result else None,
					"passed": bool(result.passed) if result else False,
				}
			)
		average_score = sum(average_scores) / len(average_scores) if average_scores else None
		summary_rows.append(
			{
				"supplier_quotation": quotation.name,
				"supplier": quotation.supplier,
				"submission_status": quotation.submission_status,
				"scores": scores,
				"average_score": average_score,
				"passed_average": average_score is not None and average_score >= threshold,
			}
		)

	return {
		"rfq_name": rfq_name,
		"threshold": threshold,
		"all_approved": bool(evaluations) and all(row.workflow_state == "Approved" for row in evaluations),
		"can_current_user_approve_any": int(bool(pending_approvals_for_user)),
		"pending_evaluations": [row.name for row in evaluations if row.workflow_state != "Approved"],
		"pending_final_approval_evaluation": _get_pending_final_approval_for_approver(rfq_name, frappe.session.user),
		"evaluations": [
			{
				"name": doc.name,
				"assigned_evaluator": doc.get("assigned_evaluator"),
				"evaluator_name": evaluator_names.get(doc.get("assigned_evaluator")) or doc.get("assigned_evaluator"),
				"workflow_state": doc.workflow_state,
				"evaluation_summary": doc.get("evaluation_summary"),
				"approval_remarks": doc.get("approval_remarks"),
				"submitted_on": doc.get("submitted_on"),
				"approved_by": doc.get("approved_by"),
				"approved_on": doc.get("approved_on"),
				"can_current_user_approve": int(doc.name in pending_approvals_for_user),
			}
			for doc in evaluation_docs
		],
		"supplier_results": summary_rows,
	}


def _send_for_evaluation(rfq_name, evaluator_users, threshold=None, final_approval_committee=None):
	active_evaluations = _get_active_evaluations(rfq_name)
	if active_evaluations:
		names = [row.name for row in active_evaluations]
		return {
			"name": names[0],
			"names": names,
			"created": [],
			"reused": names,
			"existing": True,
		}

	approvers = _get_committee_user_members(final_approval_committee)
	if not approvers:
		frappe.throw(_("Select a final technical approval committee with at least one member."))

	created = []
	reused = []
	for user in evaluator_users:
		existing = _get_existing_evaluation_for_evaluator(rfq_name, user)
		if existing:
			reused.append(existing)
			continue
		doc = _build_evaluation_doc(rfq_name, threshold)
		if doc.meta.has_field("assigned_evaluator"):
			doc.assigned_evaluator = user
		if doc.meta.has_field("final_approval_committee"):
			doc.final_approval_committee = final_approval_committee
		for approver in approvers:
			doc.append("final_approvers", {"user": approver})
		doc.sent_for_evaluation_by = frappe.session.user
		doc.sent_for_evaluation_on = now_datetime()
		doc.insert(ignore_permissions=True)
		share_with_evaluator(doc)
		notify_evaluators(doc, [user])
		created.append(doc.name)
	frappe.db.commit()
	names = created + reused
	return {"name": names[0] if names else None, "names": names, "created": created, "reused": reused, "existing": bool(reused and not created)}


@frappe.whitelist()
def get_or_create_for_rfq(rfq_name):
	if not frappe.has_permission("Request for Quotation", "read", rfq_name):
		frappe.throw(_("You do not have permission to view this RFQ."), frappe.PermissionError)

	current_user_evaluation = _get_existing_evaluation_for_evaluator(rfq_name, frappe.session.user)
	if current_user_evaluation:
		return {"name": current_user_evaluation}

	frappe.throw(_("Send the RFQ for evaluation first so each evaluator receives an assigned evaluation request."))


@frappe.whitelist()
def send_to_final_approval(rfq_name):
	_validate_rfq_supports_technical_evaluation(rfq_name)
	if not _can_manage_final_approval_request(rfq_name):
		frappe.throw(_("You do not have permission to send this RFQ for final technical approval."), frappe.PermissionError)

	evaluations = _get_active_evaluations(rfq_name)
	if not evaluations:
		frappe.throw(_("Send this RFQ for technical evaluation before requesting final technical approval."))

	docs = [frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, row.name) for row in evaluations]
	incomplete_docs = []
	ready_docs = []
	for doc in docs:
		if doc.workflow_state == "Approved":
			continue
		if doc.workflow_state == "Pending Final Approval":
			continue
		if doc.workflow_state not in ("Draft", EVALUATION_SUBMITTED, "Rejected"):
			frappe.throw(_("Technical evaluation {0} is not ready for final approval.").format(doc.name))
		if not doc.get("submitted_on"):
			incomplete_docs.append(doc.name)
			continue
		_validate_scores(doc)
		ready_docs.append(doc)

	if incomplete_docs:
		frappe.throw(
			_("Complete and submit all assigned technical evaluations before sending for final approval: {0}.").format(
				", ".join(incomplete_docs)
			)
		)

	if not ready_docs:
		frappe.throw(_("There are no completed technical evaluations ready to send for final approval."))

	for doc in ready_docs:
		doc.workflow_state = "Pending Final Approval"
		doc.submitted_by = frappe.session.user
		doc.submitted_on = now_datetime()
		doc.flags.allow_final_approval_send = True
		doc.save(ignore_permissions=True)
		share_with_final_approvers(doc)
		create_final_approval_todos(doc)
		notify_final_approvers(doc)

	frappe.db.commit()
	return {
		"rfq_name": rfq_name,
		"sent": [doc.name for doc in ready_docs],
		"pending": [row.name for row in _get_active_evaluations(rfq_name) if row.workflow_state != "Approved"],
	}


@frappe.whitelist()
def submit_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	if doc.workflow_state in ("Pending Final Approval", "Approved"):
		frappe.throw(_("This technical evaluation has already been sent for final approval."))
	_validate_evaluator_can_complete(doc)
	_validate_scores(doc)
	doc.submitted_by = frappe.session.user
	doc.submitted_on = now_datetime()
	if remarks:
		doc.approval_remarks = remarks
	doc.workflow_state = EVALUATION_SUBMITTED
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state, "submitted_on": doc.submitted_on}


@frappe.whitelist()
def approve_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	_apply_approval(doc, remarks)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state}


@frappe.whitelist()
def reject_evaluation(evaluation, remarks=None):
	doc = _get_evaluation_doc(evaluation, "write")
	_apply_rejection(doc, remarks)
	frappe.db.commit()
	return {"name": doc.name, "workflow_state": doc.workflow_state}


@frappe.whitelist()
def approve_final_approval(rfq_name, remarks=None):
	names = _get_pending_final_approval_names_for_approver(rfq_name, frappe.session.user)
	if not names:
		frappe.throw(_("There are no pending final approvals assigned to you for this RFQ."))

	for name in names:
		doc = _get_evaluation_doc(name, "write")
		_apply_approval(doc, remarks)

	frappe.db.commit()
	return {"rfq_name": rfq_name, "approved": names}


@frappe.whitelist()
def reject_final_approval(rfq_name, remarks=None):
	names = _get_pending_final_approval_names_for_approver(rfq_name, frappe.session.user)
	if not names:
		frappe.throw(_("There are no pending final approvals assigned to you for this RFQ."))

	for name in names:
		doc = _get_evaluation_doc(name, "write")
		_apply_rejection(doc, remarks)

	frappe.db.commit()
	return {"rfq_name": rfq_name, "rejected": names}


def get_approved_evaluation(rfq_name):
	return frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{"request_for_quotation": rfq_name, "workflow_state": "Approved"},
		"name",
		order_by="approved_on desc, modified desc",
	)


def apply_approved_results_for_commercial_opening(rfq_name):
	_validate_rfq_supports_technical_evaluation(rfq_name)
	evaluations = _get_active_evaluations(rfq_name)
	if not evaluations:
		threshold = frappe.db.get_value("Request for Quotation", rfq_name, "technical_evaluation_threshold") or 60
		frappe.throw(
			_(
				"Commercial bids for {0} cannot be opened until the technical evaluation workflow is approved. Current threshold: {1}%."
			).format(rfq_name, threshold)
		)
	pending = [row.name for row in evaluations if row.workflow_state != "Approved"]
	if pending:
		frappe.throw(
			_("Commercial bids for {0} cannot be opened until all evaluator submissions are finally approved: {1}.").format(
				rfq_name, ", ".join(pending)
			)
		)

	technical_opened = set(_get_rfq_supplier_quotations(rfq_name, TECHNICAL_OPENED))
	threshold = flt(evaluations[0].technical_evaluation_threshold)
	averages = _get_average_scores(evaluations, technical_opened)
	passed = {quotation for quotation, score in averages.items() if score >= threshold}
	failed = technical_opened - passed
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
	return {"evaluations": [row.name for row in evaluations], "passed": sorted(passed), "failed": sorted(failed)}


def validate_technical_evaluation(doc, method=None):
	if not doc.technical_evaluation_threshold and doc.request_for_quotation:
		doc.technical_evaluation_threshold = frappe.db.get_value(
			"Request for Quotation", doc.request_for_quotation, "technical_evaluation_threshold"
		) or 60
	if flt(doc.technical_evaluation_threshold) <= 0 or flt(doc.technical_evaluation_threshold) > 100:
		frappe.throw(_("Technical Evaluation Threshold must be greater than 0 and not more than 100."))
	_validate_frozen_threshold(doc)
	_validate_unique_evaluator_request(doc)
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


def create_final_approval_todos(doc):
	description = _("{0} {1} for RFQ {2}.").format(FINAL_APPROVAL_TODO_PREFIX, doc.name, doc.request_for_quotation)
	for row in doc.get("final_approvers") or []:
		user = row.user
		if not user:
			continue
		if frappe.db.exists(
			"ToDo",
			{
				"reference_type": "Request for Quotation",
				"reference_name": doc.request_for_quotation,
				"allocated_to": user,
				"status": "Open",
				"description": description,
			},
		):
			continue
		todo = frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"reference_type": "Request for Quotation",
				"reference_name": doc.request_for_quotation,
				"description": description,
				"priority": "High",
				"status": "Open",
			}
		)
		todo.insert(ignore_permissions=True)


def close_final_approval_todos(evaluation_name):
	description_prefix = _("{0} {1}").format(FINAL_APPROVAL_TODO_PREFIX, evaluation_name)
	todos = frappe.get_all(
		"ToDo",
		filters={
			"reference_type": "Request for Quotation",
			"status": "Open",
			"description": ["like", "{0}%".format(description_prefix)],
		},
		fields=["name"],
	)
	for todo in todos:
		frappe.db.set_value("ToDo", todo.name, "status", "Closed", update_modified=True)


def share_with_evaluator(doc):
	if doc.get("assigned_evaluator"):
		frappe.share.add(
			TECHNICAL_EVALUATION_DOCTYPE,
			doc.name,
			doc.assigned_evaluator,
			read=1,
			write=1,
			share=0,
			notify=0,
		)


def notify_evaluators(doc, evaluator_users):
	recipients = [user for user in evaluator_users if user]
	if not recipients:
		return
	rfq_title = doc.rfq_title or doc.request_for_quotation
	frappe.sendmail(
		recipients=recipients,
		subject=_("Technical evaluation assigned: {0} ({1})").format(rfq_title, doc.request_for_quotation),
		message=_get_evaluator_email_message(doc),
		reference_doctype=TECHNICAL_EVALUATION_DOCTYPE,
		reference_name=doc.name,
		now=False,
	)


def notify_final_approvers(doc):
	recipients = [row.user for row in (doc.get("final_approvers") or []) if row.user]
	if not recipients:
		return
	frappe.sendmail(
		recipients=recipients,
		subject=_("Final technical approval requested: {0} ({1})").format(
			doc.rfq_title or doc.request_for_quotation,
			doc.name,
		),
		message=_get_final_approver_email_message(doc),
		reference_doctype=TECHNICAL_EVALUATION_DOCTYPE,
		reference_name=doc.name,
		now=False,
	)


def _get_final_approver_email_message(doc):
	evaluation_url = get_url_to_form(TECHNICAL_EVALUATION_DOCTYPE, doc.name)
	rfq_url = get_url_to_form("Request for Quotation", doc.request_for_quotation)
	return """
		<p>{greeting}</p>
		<p>{intro}</p>
		<p>
			<a href="{evaluation_url}" style="background:#0f62fe;border-radius:4px;color:#fff;display:inline-block;font-weight:600;padding:10px 14px;text-decoration:none;">
				{open_approval}
			</a>
		</p>
		<table style="border-collapse:collapse;margin:16px 0;width:100%;">
			<tbody>
				{detail_rows}
			</tbody>
		</table>
		<p>{instruction}</p>
	""".format(
		greeting=_("Hello,"),
		intro=_("A technical evaluation has been sent for final approval."),
		evaluation_url=escape_html(evaluation_url),
		open_approval=_("Open Technical Final Approval"),
		detail_rows=_get_evaluator_email_detail_rows(
			[
				(_("Evaluation"), escape_html(doc.name)),
				(_("RFQ"), '<a href="{0}">{1}</a>'.format(escape_html(rfq_url), escape_html(doc.request_for_quotation))),
				(_("Title"), escape_html(doc.rfq_title or doc.request_for_quotation)),
				(_("Evaluator"), escape_html(doc.get("assigned_evaluator") or "")),
				(_("Threshold"), "{0}%".format(flt(doc.technical_evaluation_threshold))),
			]
		),
		instruction=_("Review the evaluator scores and remarks, then approve or reject the technical evaluation. Commercial bids remain sealed until all final technical approvals are complete."),
	)


def _get_evaluator_email_message(doc):
	rfq = frappe.get_cached_doc("Request for Quotation", doc.request_for_quotation)
	rfq_title = doc.rfq_title or rfq.get("rfq_title") or rfq.get("title") or rfq.name
	evaluation_url = get_url_to_form(TECHNICAL_EVALUATION_DOCTYPE, doc.name)
	rfq_url = get_url_to_form("Request for Quotation", rfq.name)
	closing = _format_rfq_closing(rfq)
	supplier_rows = _get_evaluator_email_supplier_rows(doc)

	return """
		<p>{greeting}</p>
		<p>{intro}</p>

		<p>
			<a href="{evaluation_url}" style="background:#0f62fe;border-radius:4px;color:#fff;display:inline-block;font-weight:600;padding:10px 14px;text-decoration:none;">
				{open_evaluation}
			</a>
		</p>

		<table style="border-collapse:collapse;margin:16px 0;width:100%;">
			<tbody>
				{detail_rows}
			</tbody>
		</table>

		<p style="font-weight:600;margin:16px 0 8px;">{instructions_heading}</p>
		<ol style="margin-top:0;padding-left:20px;">
			<li>{instruction_open}</li>
			<li>{instruction_review}</li>
			<li>{instruction_score}</li>
			<li>{instruction_remarks}</li>
			<li>{instruction_complete}</li>
		</ol>

		<p style="font-weight:600;margin:16px 0 8px;">{supplier_heading}</p>
		<table style="border-collapse:collapse;width:100%;">
			<thead>
				<tr>
					<th style="{th_style}">{supplier_label}</th>
					<th style="{th_style}">{quotation_label}</th>
					<th style="{th_style}">{status_label}</th>
				</tr>
			</thead>
			<tbody>
				{supplier_rows}
			</tbody>
		</table>
	""".format(
		greeting=_("Hello,"),
		intro=_("You have been assigned to complete a technical evaluation for this RFQ."),
		evaluation_url=escape_html(evaluation_url),
		open_evaluation=_("Open Evaluation Form"),
		detail_rows=_get_evaluator_email_detail_rows(
			[
				(_("RFQ"), '<a href="{0}">{1}</a>'.format(escape_html(rfq_url), escape_html(rfq.name))),
				(_("Title"), escape_html(rfq_title)),
				(_("Company"), escape_html(doc.company or rfq.get("company") or "")),
				(_("Technical Evaluation Threshold"), "{0}%".format(flt(doc.technical_evaluation_threshold))),
				(_("Closing"), escape_html(closing)),
				(_("Evaluation"), escape_html(doc.name)),
			]
		),
		instructions_heading=_("Evaluation instructions"),
		instruction_open=_("Open the evaluation form from this email and confirm the RFQ details."),
		instruction_review=_("Review the technical bid documents and supplier quotation attachments before scoring."),
		instruction_score=_("Score each supplier quotation from 0 to 100 against the RFQ requirements and technical criteria."),
		instruction_remarks=_("Add clear remarks for missing documents, exceptions, or reasons a supplier should not progress."),
		instruction_complete=_("Submit the evaluation when finished. Final technical approvers will review the scores before commercial bids are opened."),
		supplier_heading=_("Supplier quotations to evaluate"),
		th_style="border:1px solid #d9e2ec;background:#f6f8fa;padding:8px;text-align:left;",
		supplier_label=_("Supplier"),
		quotation_label=_("Supplier Quotation"),
		status_label=_("Bid Status"),
		supplier_rows=supplier_rows,
	)


def _get_evaluator_email_detail_rows(rows):
	cell_label_style = "border:1px solid #d9e2ec;background:#f6f8fa;font-weight:600;padding:8px;width:220px;"
	cell_value_style = "border:1px solid #d9e2ec;padding:8px;"
	return "".join(
		'<tr><td style="{0}">{1}</td><td style="{2}">{3}</td></tr>'.format(
			cell_label_style,
			escape_html(label),
			cell_value_style,
			value or "-",
		)
		for label, value in rows
	)


def _get_evaluator_email_supplier_rows(doc):
	cell_style = "border:1px solid #d9e2ec;padding:8px;"
	rows = []
	for row in doc.get("supplier_results") or []:
		quotation = escape_html(row.supplier_quotation or "")
		if row.supplier_quotation:
			quotation = '<a href="{0}">{1}</a>'.format(
				escape_html(get_url_to_form("Supplier Quotation", row.supplier_quotation)),
				quotation,
			)
		rows.append(
			"<tr><td style=\"{style}\">{supplier}</td><td style=\"{style}\">{quotation}</td><td style=\"{style}\">{status}</td></tr>".format(
				style=cell_style,
				supplier=escape_html(row.supplier or ""),
				quotation=quotation or "-",
				status=escape_html(row.get("bid_status") or row.get("submission_status") or ""),
			)
		)
	if rows:
		return "".join(rows)
	return '<tr><td colspan="3" style="{0}">{1}</td></tr>'.format(
		cell_style,
		escape_html(_("No supplier quotation rows were found on this evaluation.")),
	)


def _format_rfq_closing(rfq):
	parts = [str(rfq.get("closing_date") or "").strip(), str(rfq.get("closing_time") or "").strip()]
	return " ".join(part for part in parts if part) or "-"


def _get_evaluation_doc(evaluation, permission_type):
	if not evaluation or not frappe.db.exists(TECHNICAL_EVALUATION_DOCTYPE, evaluation):
		frappe.throw(_("Select a valid technical evaluation."))
	if not frappe.has_permission(TECHNICAL_EVALUATION_DOCTYPE, permission_type, evaluation):
		doc = frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, evaluation)
		if _is_selected_final_approver(doc) or _is_assigned_evaluator(doc):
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
	if doc.workflow_state == EVALUATION_SUBMITTED:
		_validate_evaluator_can_complete(doc)
		_validate_scores(doc)
		doc.submitted_by = frappe.session.user
		doc.submitted_on = now_datetime()
	elif doc.workflow_state == "Draft":
		if old.workflow_state == "Pending Final Approval":
			_validate_evaluator_can_complete(doc)
			doc.approved_by = None
			doc.approved_on = None
			close_final_approval_todos(doc.name)
	elif doc.workflow_state == "Pending Final Approval":
		if not doc.flags.allow_final_approval_send:
			frappe.throw(_("Use Send for Approval from the RFQ to request final technical approval."))
		_validate_scores(doc)
		doc.submitted_by = doc.submitted_by or frappe.session.user
		doc.submitted_on = doc.submitted_on or now_datetime()
	elif doc.workflow_state in ("Approved", "Rejected"):
		_validate_final_approver(doc)
		if doc.workflow_state == "Approved":
			doc.approved_by = doc.approved_by or frappe.session.user
			doc.approved_on = doc.approved_on or now_datetime()


def _apply_approval(doc, remarks=None):
	if doc.workflow_state != "Pending Final Approval":
		frappe.throw(_("Only technical evaluations pending final approval can be approved."))
	_validate_final_approver(doc)
	_validate_scores(doc)
	doc.workflow_state = "Approved"
	doc.approved_by = frappe.session.user
	doc.approved_on = now_datetime()
	if remarks is not None:
		doc.approval_remarks = remarks
	doc.save(ignore_permissions=True)
	close_final_approval_todos(doc.name)


def _apply_rejection(doc, remarks=None):
	if doc.workflow_state != "Pending Final Approval":
		frappe.throw(_("Only technical evaluations pending final approval can be rejected."))
	_validate_final_approver(doc)
	doc.workflow_state = "Rejected"
	doc.approved_by = None
	doc.approved_on = None
	doc.approval_remarks = remarks or ""
	doc.save(ignore_permissions=True)
	close_final_approval_todos(doc.name)


def _is_selected_final_approver(doc):
	return frappe.session.user in {row.user for row in (doc.get("final_approvers") or []) if row.user}


def _is_assigned_evaluator(doc):
	return doc.get("assigned_evaluator") == frappe.session.user


def _validate_evaluator_can_complete(doc):
	if _is_assigned_evaluator(doc) or _has_role("System Manager") or _has_role("Purchase Manager"):
		return
	frappe.throw(_("Only the assigned evaluator can complete this technical evaluation."), frappe.PermissionError)


def _validate_frozen_threshold(doc):
	if doc.is_new():
		return
	old = doc.get_doc_before_save()
	if old and flt(old.technical_evaluation_threshold) != flt(doc.technical_evaluation_threshold):
		frappe.throw(_("Technical Evaluation Threshold cannot be changed after the RFQ is sent for evaluation."))


def _validate_unique_evaluator_request(doc):
	if not doc.request_for_quotation or not doc.get("assigned_evaluator"):
		return
	existing = frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{
			"request_for_quotation": doc.request_for_quotation,
			"assigned_evaluator": doc.assigned_evaluator,
			"workflow_state": ["!=", "Rejected"],
			"name": ["!=", doc.name],
		},
		"name",
	)
	if existing:
		frappe.throw(
			_("Evaluation {0} already exists for evaluator {1} on RFQ {2}. Open that draft instead.").format(
				existing, doc.assigned_evaluator, doc.request_for_quotation
			)
		)


def _build_evaluation_doc(rfq_name, threshold=None):
	rfq = frappe.get_doc("Request for Quotation", rfq_name)
	doc = frappe.new_doc(TECHNICAL_EVALUATION_DOCTYPE)
	doc.request_for_quotation = rfq.name
	doc.rfq_title = rfq.get("rfq_title") or rfq.get("title") or rfq.name
	doc.company = rfq.get("company")
	doc.technical_evaluation_threshold = flt(threshold if threshold not in (None, "") else rfq.get("technical_evaluation_threshold") or 60)
	doc.workflow_state = "Draft"
	_add_supplier_rows(doc, rfq.name)
	return doc


def _get_existing_active_evaluation(rfq_name):
	return frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{
			"request_for_quotation": rfq_name,
			"workflow_state": ["!=", "Rejected"],
			"assigned_evaluator": ["is", "set"],
		},
		"name",
		order_by="modified desc",
	)


def _get_existing_evaluation_for_evaluator(rfq_name, evaluator):
	if not evaluator:
		return None
	return frappe.db.get_value(
		TECHNICAL_EVALUATION_DOCTYPE,
		{
			"request_for_quotation": rfq_name,
			"assigned_evaluator": evaluator,
			"workflow_state": ["!=", "Rejected"],
		},
		"name",
		order_by="modified desc",
	)


def _get_active_evaluations(rfq_name):
	return frappe.db.get_all(
		TECHNICAL_EVALUATION_DOCTYPE,
		filters={
			"request_for_quotation": rfq_name,
			"workflow_state": ["!=", "Rejected"],
			"assigned_evaluator": ["is", "set"],
		},
		fields=["name", "assigned_evaluator", "workflow_state", "technical_evaluation_threshold", "submitted_on", "modified"],
		order_by="modified desc",
	)


def _get_pending_final_approval_for_approver(rfq_name, approver):
	rows = _get_pending_final_approval_names_for_approver(rfq_name, approver, limit=1)
	return rows[0] if rows else None


def _get_pending_final_approval_names_for_approver(rfq_name, approver, limit=None):
	if not approver:
		return []
	limit_clause = "LIMIT {0}".format(int(limit)) if limit else ""
	query = """
		SELECT vte.name
		FROM `tabVendor Technical Evaluation` vte
		INNER JOIN `tabVendor Technical Evaluation Approver` approver
			ON approver.parent = vte.name
		WHERE vte.request_for_quotation = %(rfq_name)s
		  AND vte.workflow_state = 'Pending Final Approval'
		  AND approver.user = %(approver)s
		ORDER BY vte.modified desc
		{limit_clause}
	""".format(limit_clause=limit_clause)
	rows = frappe.db.sql(
		query,
		{"rfq_name": rfq_name, "approver": approver},
		as_dict=True,
	)
	return [row.name for row in rows]


def _can_send_to_final_approval(rfq_name, evaluations):
	if not evaluations or not _can_manage_final_approval_request(rfq_name):
		return False
	if all(row.workflow_state == "Approved" for row in evaluations):
		return False
	if any(row.workflow_state == "Pending Final Approval" for row in evaluations):
		return False
	ready_rows = [row for row in evaluations if row.workflow_state in {"Draft", EVALUATION_SUBMITTED, "Rejected"}]
	if not ready_rows:
		return False
	return all(row.get("submitted_on") for row in evaluations if row.workflow_state != "Approved")


def _can_open_commercial_bid(evaluations):
	return bool(evaluations) and all(row.workflow_state == "Approved" for row in evaluations)


def _normalize_user_list(value):
	if isinstance(value, str):
		value = frappe.parse_json(value)
	return [user for user in (value or []) if user]


def _validate_evaluators_have_role(users):
	valid_users = {row.name for row in get_technical_evaluator_users()}
	missing = sorted(set(users) - valid_users)
	if missing:
		frappe.throw(_("These users do not have the Vendor Technical Evaluator role: {0}.").format(", ".join(missing)))


def _get_committee_user_members(committee):
	if not committee:
		return []
	if not frappe.db.exists("Committee", committee):
		frappe.throw(_("Select a valid final technical approval committee."))
	if frappe.db.has_column("Committee", "is_technical_bid_final_approval_committee") and not frappe.db.get_value(
		"Committee", committee, "is_technical_bid_final_approval_committee"
	):
		frappe.throw(_("Selected committee is not marked for final technical approval."))

	rows = frappe.db.get_all("Committee Member", filters={"parent": committee}, fields=["user_id"], order_by="idx")
	users = []
	for row in rows:
		user = frappe.db.get_value("User Signature", row.user_id, "user") or row.user_id
		if user and frappe.db.exists("User", {"name": user, "enabled": 1}):
			users.append(user)
	return users


def _can_manage_final_approval_request(rfq_name):
	if frappe.has_permission("Request for Quotation", "write", rfq_name):
		return True
	committee = frappe.db.get_value("Request for Quotation", rfq_name, "committee")
	if committee and frappe.session.user in _get_committee_user_members(committee):
		return True
	return _can_send_for_evaluation(rfq_name)


def _can_send_for_evaluation(rfq_name):
	if frappe.has_permission("Request for Quotation", "write", rfq_name):
		return True
	try:
		opening = import_module(
			"rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation"
		)
		return bool(opening.can_view_opened_technical_bids(rfq_name))
	except Exception:
		return False


def _get_average_scores(evaluations, technical_opened):
	scores_by_quotation = {quotation: [] for quotation in technical_opened}
	for evaluation in evaluations:
		doc = frappe.get_doc(TECHNICAL_EVALUATION_DOCTYPE, evaluation.name)
		evaluation_scores = {}
		for row in doc.get("supplier_results") or []:
			if row.supplier_quotation in technical_opened:
				evaluation_scores[row.supplier_quotation] = flt(row.score)
		missing = sorted(technical_opened - set(evaluation_scores))
		if missing:
			frappe.throw(
				_("Technical evaluation {0} is missing score rows for: {1}.").format(
					doc.name, ", ".join(missing)
				)
			)
		for quotation, score in evaluation_scores.items():
			scores_by_quotation[quotation].append(score)
	return {
		quotation: sum(scores) / len(scores)
		for quotation, scores in scores_by_quotation.items()
		if scores
	}


def _get_summary_threshold(rfq_name, evaluations):
	if evaluations:
		return flt(evaluations[0].technical_evaluation_threshold)
	return flt(frappe.db.get_value("Request for Quotation", rfq_name, "technical_evaluation_threshold") or 60)


def _get_rfq_request_mode(rfq_name):
	if frappe.db.has_column("Request for Quotation", "rfq_request_mode"):
		return (frappe.db.get_value("Request for Quotation", rfq_name, "rfq_request_mode") or "").strip()
	return ""


def _validate_rfq_supports_technical_evaluation(rfq_name):
	if _get_rfq_request_mode(rfq_name) == QUOTATION_ONLY_MODE:
		frappe.throw(
			_("Quotation Only RFQs do not go through technical evaluation or technical final approval.")
		)


def _get_user_display_names(users):
	users = sorted({user for user in users if user})
	if not users:
		return {}
	rows = frappe.db.get_all("User", filters={"name": ["in", users]}, fields=["name", "full_name"])
	return {row.name: row.full_name or row.name for row in rows}


def _get_opening_stage(rfq_name):
	opening = import_module(
		"rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation"
	)
	return opening.get_supplier_quotation_opening_stage(rfq_name)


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


def _get_rfq_supplier_quotation_rows_for_summary(rfq_name):
	if not frappe.db.has_column("Supplier Quotation", "submission_status"):
		return []
	return frappe.db.sql(
		"""
		SELECT DISTINCT sq.name, sq.supplier, sq.submission_status
		FROM `tabSupplier Quotation` sq
		INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
		WHERE sq.docstatus = 1
		  AND sqi.request_for_quotation = %(rfq_name)s
		  AND sq.submission_status IN (%(technical_opened)s, %(commercial_opened)s, %(technical_failed)s)
		ORDER BY sq.name
		""",
		{
			"rfq_name": rfq_name,
			"technical_opened": TECHNICAL_OPENED,
			"commercial_opened": COMMERCIAL_OPENED,
			"technical_failed": TECHNICAL_FAILED,
		},
		as_dict=True,
	)


def _has_role(role):
	return role in frappe.get_roles(frappe.session.user)
