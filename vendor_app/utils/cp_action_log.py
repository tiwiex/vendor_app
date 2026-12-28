import frappe
from frappe.utils import now_datetime


def log_cp_action(
	action,
	reference_doctype=None,
	reference_name=None,
	details=None,
	related_name=None,
	user=None,
	company=None,
	action_time=None,
):
	"""Store one C&P action step for the admin console log."""
	if not action or not frappe.db.exists("DocType", "CP Action Log"):
		return None
	user = user or frappe.session.user
	action_time = action_time or now_datetime()
	if _action_already_logged(action, reference_doctype, reference_name, action_time, details):
		return None
	if not company and reference_doctype == "Material Request" and reference_name:
		company = frappe.db.get_value("Material Request", reference_name, "company")
	doc = frappe.get_doc(
		{
			"doctype": "CP Action Log",
			"action_time": action_time,
			"user": user,
			"action": action,
			"reference_doctype": reference_doctype,
			"reference_name": reference_name,
			"related_name": related_name,
			"company": company,
			"details": details,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def handle_material_request_insert(doc, method=None):
	log_cp_action(
		"Created",
		"Material Request",
		doc.name,
		details="Requisition created.",
		user=doc.owner,
		company=doc.get("company"),
		action_time=doc.creation,
	)
	if doc.get("amended_from"):
		log_cp_action(
			"Amended",
			"Material Request",
			doc.name,
			details="Amendment created from {0}.".format(doc.amended_from),
			related_name=doc.amended_from,
			user=doc.owner,
			company=doc.get("company"),
			action_time=doc.creation,
		)


def handle_material_request_submit_log(doc, method=None):
	action = "Resubmitted" if doc.get("amended_from") else "Submitted"
	details = "Amendment submitted for approval." if doc.get("amended_from") else "Requisition submitted for approval."
	log_cp_action(
		action,
		"Material Request",
		doc.name,
		details=details,
		related_name=doc.get("amended_from"),
		company=doc.get("company"),
	)


def handle_material_request_cancel(doc, method=None):
	log_cp_action(
		"Cancelled",
		"Material Request",
		doc.name,
		details="Requisition cancelled.",
		company=doc.get("company"),
	)


def handle_material_request_update_after_submit(doc, method=None):
	before = getattr(doc, "_doc_before_save", None)
	previous_status = before.get("status") if before else None
	if previous_status == doc.get("status"):
		return
	if doc.get("status") == "Stopped":
		log_cp_action("Stopped", "Material Request", doc.name, details="Requisition stopped.", company=doc.get("company"))
	elif previous_status == "Stopped" and doc.get("status") == "Pending":
		log_cp_action("Reopened", "Material Request", doc.name, details="Stopped requisition set back to Pending.", company=doc.get("company"))


def get_recent_action_logs(company=None, limit=100):
	if not frappe.db.exists("DocType", "CP Action Log"):
		return []
	rows = frappe.get_all(
		"CP Action Log",
		fields=[
			"name",
			"action_time",
			"user",
			"action",
			"reference_doctype",
			"reference_name",
			"related_name",
			"company",
			"details",
		],
		order_by="action_time desc",
		limit=limit * 2 if company else limit,
	)
	if company:
		rows = [row for row in rows if not row.get("company") or row.get("company") == company][:limit]
	return rows


def backfill_requisition_action_logs():
	"""Rebuild requisition action steps from existing documents, comments, and labels."""
	if not frappe.db.exists("DocType", "CP Action Log"):
		return 0
	created = 0
	for row in frappe.get_all(
		"Material Request",
		fields=["name", "owner", "creation", "modified", "docstatus", "status", "company", "amended_from"],
		order_by="creation asc",
	):
		created += _backfill_one_requisition(row)
	return created


def _backfill_one_requisition(row):
	created = 0
	created += _insert_backfill("Created", row, row.owner, row.creation, "Requisition created.")
	if row.amended_from:
		created += _insert_backfill(
			"Amended",
			row,
			row.owner,
			row.creation,
			"Amendment created from {0}.".format(row.amended_from),
			related_name=row.amended_from,
		)
	if row.docstatus >= 1:
		submit_time = _first_label_time(row.name, "Pending") or row.modified
		action = "Resubmitted" if row.amended_from else "Submitted"
		details = "Amendment submitted for approval." if row.amended_from else "Requisition submitted for approval."
		created += _insert_backfill(action, row, row.owner, submit_time, details, related_name=row.amended_from)
	for comment in frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Material Request", "reference_name": row.name},
		fields=["owner", "creation", "comment_type", "content"],
		order_by="creation asc",
	):
		created += _backfill_comment(row, comment)
	if row.docstatus == 2:
		created += _insert_backfill("Cancelled", row, "Administrator", row.modified, "Requisition cancelled.")
	return created


def _backfill_comment(row, comment):
	content = frappe.utils.strip_html(comment.content or "").strip()
	if comment.comment_type == "Label" and content == "Stopped":
		return _insert_backfill("Stopped", row, comment.owner, comment.creation, "Requisition stopped.")
	if comment.comment_type == "Label" and content == "Pending" and _has_prior_stop(row.name, comment.creation):
		return _insert_backfill("Reopened", row, comment.owner, comment.creation, "Stopped requisition set back to Pending.")
	if content.startswith("Requisition returned by "):
		return _insert_backfill("Returned", row, comment.owner, comment.creation, content)
	if content.startswith("Requisition approved by "):
		return _insert_backfill("Approved", row, comment.owner, comment.creation, content)
	if content.startswith("Requisition returned for correction"):
		return _insert_backfill("Returned", row, comment.owner, comment.creation, content)
	return 0


def _insert_backfill(action, row, user, action_time, details, related_name=None):
	if _action_already_logged(action, "Material Request", row.name, action_time, details):
		return 0
	name = log_cp_action(
		action,
		"Material Request",
		row.name,
		details=details,
		related_name=related_name or row.amended_from,
		user=user or row.owner,
		company=row.company,
		action_time=action_time,
	)
	return 1 if name else 0


def _first_label_time(name, label):
	return frappe.db.get_value(
		"Comment",
		{
			"reference_doctype": "Material Request",
			"reference_name": name,
			"comment_type": "Label",
			"content": label,
		},
		"creation",
		order_by="creation asc",
	)


def _has_prior_stop(name, before_time):
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"reference_doctype": "Material Request",
				"reference_name": name,
				"comment_type": "Label",
				"content": "Stopped",
				"creation": ["<", before_time],
			},
		)
	)


def _action_already_logged(action, reference_doctype, reference_name, action_time, details):
	if not frappe.db.exists("DocType", "CP Action Log"):
		return False
	filters = {"action": action, "reference_name": reference_name}
	if reference_doctype:
		filters["reference_doctype"] = reference_doctype
	if action_time:
		filters["action_time"] = action_time
	if details:
		filters["details"] = details
	return bool(frappe.db.exists("CP Action Log", filters))
