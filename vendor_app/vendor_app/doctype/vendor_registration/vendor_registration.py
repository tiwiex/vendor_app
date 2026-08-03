# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import escape_html, get_url, get_url_to_form, now_datetime, validate_email_address


REQUIRED_STATUSES = ("Accepted", "Waived")
APPROVER_ROLE = "Vendor Registration Approver"


class VendorRegistration(Document):
	def validate(self):
		if self.email:
			validate_email_address(self.email, throw=True)
		self._validate_requirement_rows()
		if self.status == "Approved" and self.has_value_changed("status"):
			_ensure_registration_approver_permission()
		if self.status == "Approved":
			_validate_ready_for_approval(self)

	def _validate_requirement_rows(self):
		seen = set()
		for row in self.get("requirements") or []:
			if row.requirement_key:
				if row.requirement_key in seen:
					frappe.throw(_("Duplicate registration requirement row: {0}").format(row.requirement_key))
				seen.add(row.requirement_key)
			if row.is_required and not row.attachment and row.review_status not in ("Waived",):
				row.review_status = "Pending"

	def notify_registration_submitted(self):
		_notify_registration_reviewers(self)
		_notify_vendor_registration_received(self)

	def notify_registration_approved(self):
		_notify_vendor_registration_approved(self)

	def notify_registration_rejected(self):
		_notify_vendor_registration_rejected(self)

	def on_update(self):
		if self.status == "Approved" and (not self.supplier or not self.portal_user):
			_finalize_approval(self)
		elif self.status == "Rejected" and self.has_value_changed("status"):
			if not self.reviewed_by:
				self.db_set("reviewed_by", frappe.session.user, update_modified=False)
			if not self.reviewed_on:
				self.db_set("reviewed_on", now_datetime(), update_modified=False)
			self.notify_registration_rejected()
			_close_registration_todos(self.name)


@frappe.whitelist()
def approve_registration(name):
	doc = frappe.get_doc("Vendor Registration", name)
	doc.check_permission("write")
	_ensure_registration_approver_permission()
	_validate_ready_for_approval(doc)
	doc.status = "Approved"
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	doc.reload()
	return {"registration": doc.name, "supplier": doc.supplier, "portal_user": doc.portal_user}


@frappe.whitelist()
def reject_registration(name, reason=None):
	doc = frappe.get_doc("Vendor Registration", name)
	doc.check_permission("write")
	_ensure_registration_approver_permission()
	doc.status = "Rejected"
	doc.review_notes = reason or doc.review_notes
	doc.reviewed_by = frappe.session.user
	doc.reviewed_on = now_datetime()
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	return {"registration": doc.name, "status": doc.status}


@frappe.whitelist()
def accept_attached_requirements(name):
	doc = frappe.get_doc("Vendor Registration", name)
	doc.check_permission("write")
	_ensure_registration_approver_permission()
	accepted = []
	for row in doc.get("requirements") or []:
		if row.attachment and row.review_status == "Pending":
			row.review_status = "Accepted"
			accepted.append(row.requirement)
	if accepted:
		doc.save(ignore_permissions=True)
		frappe.db.commit()
	return {"registration": doc.name, "accepted": accepted}


@frappe.whitelist()
def resend_approval_request(name):
	doc = frappe.get_doc("Vendor Registration", name)
	doc.check_permission("write")
	if doc.status == "Approved":
		frappe.throw(_("Approved registrations do not need approval reminders."))
	_notify_registration_reviewers(doc)
	frappe.db.commit()
	return {"registration": doc.name, "status": doc.status}


def _validate_ready_for_approval(doc):
	if doc.status == "Approved" and doc.supplier and doc.portal_user:
		frappe.throw(_("This vendor registration is already approved."))
	missing = []
	for row in doc.get("requirements") or []:
		if row.is_required and row.review_status not in REQUIRED_STATUSES:
			missing.append(row.requirement)
	if missing:
		frappe.throw(_("Cannot approve until these required items are accepted or waived: {0}").format(", ".join(missing)))
	if not doc.email:
		frappe.throw(_("Email is required before approval."))


def _ensure_registration_approver_permission():
	if frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles():
		return
	if APPROVER_ROLE not in frappe.get_roles():
		frappe.throw(_("Only users with the {0} role can approve or reject vendor registrations.").format(APPROVER_ROLE), frappe.PermissionError)


def _finalize_approval(doc):
	_validate_ready_for_approval(doc)
	supplier = _ensure_supplier(doc)
	portal_user = _ensure_portal_user(doc, supplier)
	doc.db_set("supplier", supplier, update_modified=False)
	doc.db_set("portal_user", portal_user, update_modified=False)
	doc.db_set("reviewed_by", frappe.session.user, update_modified=False)
	doc.db_set("reviewed_on", now_datetime(), update_modified=False)
	_send_portal_password_reset(portal_user)
	doc.notify_registration_approved()
	_close_registration_todos(doc.name)


def _ensure_supplier(doc):
	existing = doc.supplier or frappe.db.exists("Supplier", {"supplier_name": doc.company_name})
	if existing:
		supplier = frappe.get_doc("Supplier", existing)
	else:
		supplier = frappe.new_doc("Supplier")
		supplier.supplier_name = doc.company_name
		supplier.supplier_type = doc.supplier_type or "Company"
		if frappe.db.has_column("Supplier", "supplier_group"):
			supplier.supplier_group = _get_default_supplier_group()

	for fieldname, value in {
		"email_id": doc.email,
		"mobile_no": doc.phone,
		"tax_id": doc.tax_id,
		"website": doc.website,
	}.items():
		if value and frappe.db.has_column("Supplier", fieldname):
			supplier.set(fieldname, value)

	supplier.save(ignore_permissions=True)
	return supplier.name


def _get_default_supplier_group():
	return (
		frappe.db.get_value("Supplier Group", {"is_group": 0}, "name")
		or frappe.db.get_value("Supplier Group", {}, "name")
		or "All Supplier Groups"
	)


def _ensure_portal_user(doc, supplier):
	user = doc.portal_user or frappe.db.exists("User", doc.email)
	if user:
		user_doc = frappe.get_doc("User", user)
		if user_doc.user_type != "Website User":
			frappe.throw(_("User {0} already exists as a System User. Link a website user email before approving this registration.").format(doc.email))
		user_doc.enabled = 1
	else:
		full_name = doc.primary_contact_name or doc.company_name or doc.email
		user_doc = frappe.get_doc({
			"doctype": "User",
			"email": doc.email,
			"first_name": (full_name or doc.email).split(" ", 1)[0][:140],
			"full_name": full_name[:140],
			"enabled": 1,
			"user_type": "Website User",
			"send_welcome_email": 0,
		})

	roles = {row.role for row in (user_doc.get("roles") or [])}
	if "Supplier" not in roles:
		user_doc.append("roles", {"role": "Supplier"})
	user_doc.save(ignore_permissions=True)

	supplier_doc = frappe.get_doc("Supplier", supplier)
	if not any(row.user == user_doc.name for row in (supplier_doc.get("portal_users") or [])):
		supplier_doc.append("portal_users", {"user": user_doc.name})
		supplier_doc.save(ignore_permissions=True)
	return user_doc.name


def _send_portal_password_reset(user):
	try:
		frappe.get_doc("User", user).reset_password(send_email=True)
	except Exception:
		frappe.log_error(frappe.get_traceback(), _("Unable to send vendor portal password reset email"))


def _notify_registration_reviewers(doc):
	recipients = _get_registration_recipients()
	if not recipients:
		return
	_create_registration_todos(doc, recipients)
	try:
		frappe.sendmail(
			recipients=recipients,
			subject=_("Vendor registration pending review: {0}").format(doc.company_name),
			message=_registration_review_email_body(doc),
			now=False,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), _("Unable to send vendor registration review email"))


def _notify_vendor_registration_received(doc):
	if not doc.email:
		return
	try:
		frappe.sendmail(
			recipients=[doc.email],
			subject=_("Vendor registration received"),
			message=_vendor_status_email_body(
				doc,
				_("Your vendor registration has been received."),
				_("Procurement will review your company details and uploaded requirements. Supplier portal access will be issued after approval."),
			),
			now=False,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), _("Unable to send vendor registration receipt email"))


def _notify_vendor_registration_approved(doc):
	if not doc.email:
		return
	try:
		frappe.sendmail(
			recipients=[doc.email],
			subject=_("Vendor registration approved"),
			message=_vendor_status_email_body(
				doc,
				_("Your vendor registration has been approved."),
				_("Your supplier profile has been created and linked to portal access. A password setup email has been sent separately so you can sign in securely."),
				include_portal_link=True,
			),
			now=False,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), _("Unable to send vendor registration approval email"))


def _notify_vendor_registration_rejected(doc):
	if not doc.email:
		return
	try:
		frappe.sendmail(
			recipients=[doc.email],
			subject=_("Vendor registration update"),
			message=_vendor_status_email_body(
				doc,
				_("Your vendor registration could not be approved yet."),
				doc.review_notes or _("Procurement will contact you if additional information is required."),
			),
			now=False,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), _("Unable to send vendor registration rejection email"))


def _get_registration_recipients():
	recipients = []
	if frappe.db.exists("DocType", "Vendor Settings") and frappe.get_meta("Vendor Settings").has_field("registration_email"):
		email = frappe.db.get_single_value("Vendor Settings", "registration_email")
		recipients.extend(_split_emails(email))
	if recipients:
		return sorted(set(recipients))
	users = set()
	for role in (APPROVER_ROLE, "Vendor C&P Officer", "Purchase Manager"):
		users.update(_get_role_users(role))
	return sorted({frappe.db.get_value("User", user, "email") or user for user in users if user})


def _split_emails(value):
	if not value:
		return []
	return [email.strip() for email in str(value).replace("\n", ",").split(",") if email.strip()]


def _get_role_users(role):
	if not frappe.db.exists("Role", role):
		return []
	return frappe.db.sql(
		"""
		SELECT DISTINCT hr.parent
		FROM `tabHas Role` hr
		JOIN `tabUser` u ON u.name = hr.parent
		WHERE hr.role = %(role)s
		  AND hr.parenttype = 'User'
		  AND u.enabled = 1
		""",
		{"role": role},
		pluck=True,
	)


def _create_registration_todos(doc, recipients):
	description = _("Review vendor registration {0} for {1}").format(doc.name, doc.company_name)
	for recipient in recipients:
		user = frappe.db.get_value("User", {"email": recipient}, "name") or frappe.db.exists("User", recipient)
		if not user:
			continue
		if frappe.db.exists("ToDo", {"reference_type": "Vendor Registration", "reference_name": doc.name, "allocated_to": user, "status": "Open"}):
			continue
		frappe.get_doc({
			"doctype": "ToDo",
			"allocated_to": user,
			"reference_type": "Vendor Registration",
			"reference_name": doc.name,
			"description": description,
			"priority": "Medium",
			"status": "Open",
		}).insert(ignore_permissions=True)


def _close_registration_todos(name):
	for todo in frappe.get_all("ToDo", filters={"reference_type": "Vendor Registration", "reference_name": name, "status": "Open"}, pluck="name"):
		frappe.db.set_value("ToDo", todo, "status", "Closed", update_modified=True)


def _registration_review_email_body(doc):
	requirements = "".join(
		f"<li>{escape_html(row.requirement or row.requirement_key or '')}: {escape_html(row.review_status or 'Pending')}</li>"
		for row in (doc.get("requirements") or [])
	)
	return f"""
		<p>{escape_html(_('A new vendor registration is awaiting procurement review.'))}</p>
		<p><strong>{escape_html(doc.company_name or '')}</strong><br>{escape_html(doc.primary_contact_name or '')}<br>{escape_html(doc.email or '')}</p>
		<ul>{requirements}</ul>
		<p><a href=\"{escape_html(get_url_to_form('Vendor Registration', doc.name))}\">{escape_html(_('Open Vendor Registration'))}</a></p>
	"""


def _vendor_status_email_body(doc, heading, message, include_portal_link=False):
	portal_link = ""
	if include_portal_link:
		portal_link = f"<p><a href=\"{escape_html(get_url('/vendor_portal'))}\">{escape_html(_('Open Vendor Portal'))}</a></p>"
	return f"""
		<p>{escape_html(heading)}</p>
		<p>{escape_html(message)}</p>
		<p>{escape_html(_('Registration reference'))}: <strong>{escape_html(doc.name)}</strong></p>
		{portal_link}
	"""

