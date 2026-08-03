import base64
import binascii
import json
import os

import frappe
from frappe import _
from frappe.utils import cstr, validate_email_address
from frappe.utils.file_manager import save_file


DEFAULT_REQUIREMENTS = [
	{"key": "company_profile", "label": "Company Profile", "required": 1},
	{"key": "business_registration", "label": "Certificate of Incorporation / Business Registration", "required": 1},
	{"key": "tax_certificate", "label": "Tax Identification / VAT Certificate", "required": 1},
	{"key": "bank_reference", "label": "Bank Reference or Account Letter", "required": 1},
	{"key": "authorization_letter", "label": "Authorized Contact Letter", "required": 1},
]

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_FILE_BYTES = 5 * 1024 * 1024


@frappe.whitelist(allow_guest=True)
def get_registration_requirements():
	return DEFAULT_REQUIREMENTS


@frappe.whitelist(allow_guest=True)
def submit_vendor_registration(data=None):
	payload = _coerce_payload(data)
	_validate_payload(payload)
	_validate_required_files(payload)

	existing = frappe.db.exists(
		"Vendor Registration",
		{"email": payload["email"], "status": ["in", ["Draft", "Pending Review", "Approved"]]},
	)
	if existing:
		frappe.throw(_("A vendor registration already exists for this email: {0}").format(existing))

	doc = frappe.new_doc("Vendor Registration")
	for fieldname in (
		"company_name", "supplier_type", "country", "tax_id", "website", "primary_contact_name", "email", "phone", "designation", "business_category", "goods_services", "years_in_business", "employee_count", "address_line_1", "city", "state", "postal_code", "bank_name", "bank_account_name", "bank_account_no",
	):
		doc.set(fieldname, payload.get(fieldname))
	doc.status = "Pending Review"

	for item in DEFAULT_REQUIREMENTS:
		doc.append("requirements", {
			"requirement_key": item["key"],
			"requirement": item["label"],
			"is_required": item["required"],
			"review_status": "Pending",
		})

	doc.insert(ignore_permissions=True)
	_files_by_key = {item.get("requirement_key"): item for item in payload.get("files") or [] if item.get("requirement_key")}
	for row in doc.requirements:
		file_payload = _files_by_key.get(row.requirement_key)
		if not file_payload:
			continue
		row.attachment = _save_registration_file(file_payload, doc.name)
	doc.save(ignore_permissions=True)
	doc.notify_registration_submitted()
	frappe.db.commit()
	return {"registration": doc.name, "status": doc.status}


def _coerce_payload(data):
	if isinstance(data, str):
		return json.loads(data)
	return data or {}


def _validate_payload(payload):
	required = ["company_name", "primary_contact_name", "email", "phone", "goods_services", "address_line_1"]
	missing = [field for field in required if not cstr(payload.get(field)).strip()]
	if missing:
		frappe.throw(_("Missing required fields: {0}").format(", ".join(missing)))
	validate_email_address(payload.get("email"), throw=True)


def _validate_required_files(payload):
	files_by_key = {
		item.get("requirement_key"): item
		for item in payload.get("files") or []
		if item.get("requirement_key") and cstr(item.get("content")).strip()
	}
	missing = [
		item["label"]
		for item in DEFAULT_REQUIREMENTS
		if item.get("required") and not files_by_key.get(item["key"])
	]
	if missing:
		frappe.throw(_("Missing required documents: {0}").format(", ".join(missing)))


def _save_registration_file(file_payload, registration_name):
	file_name = os.path.basename(cstr(file_payload.get("file_name") or "registration-file"))
	ext = os.path.splitext(file_name)[1].lower()
	if ext not in ALLOWED_EXTENSIONS:
		frappe.throw(_("Unsupported file type for {0}. Upload PDF, PNG, JPG, or JPEG files.").format(file_name))
	content = _decode_file_content(file_payload.get("content"))
	if not content:
		frappe.throw(_("{0} is empty. Upload a valid PDF, PNG, JPG, or JPEG file.").format(file_name))
	if len(content) > MAX_FILE_BYTES:
		frappe.throw(_("{0} is larger than the 5 MB upload limit.").format(file_name))
	file_doc = save_file(file_name, content, "Vendor Registration", registration_name, is_private=1)
	return file_doc.file_url


def _decode_file_content(content):
	content = cstr(content)
	if "," in content and content.split(",", 1)[0].startswith("data:"):
		content = content.split(",", 1)[1]
	try:
		return base64.b64decode(content, validate=True)
	except (binascii.Error, ValueError):
		frappe.throw(_("Could not read one of the uploaded files."))
