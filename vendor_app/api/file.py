# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
from frappe.utils import clean_filename

@frappe.whitelist(allow_guest=True)
def upload_bid_file(**kwargs):
	"""
	Custom file upload handler for Vendor Portal.
	Allows suppliers to upload private bid documents without needing
	direct 'Create' permission on the File doctype.
	"""
	if frappe.session.user == 'Guest':
		frappe.throw(_("You must be logged in to upload files"), frappe.PermissionError)

	try:
		file_obj = frappe.request.files.get('file')
		
		# Fallback: sometimes files are sent as 'file[]'
		if not file_obj and 'file[]' in frappe.request.files:
			file_obj = frappe.request.files.get('file[]')

		if not file_obj:
			frappe.throw(_("No file uploaded. Debug keys: {0}").format(", ".join(frappe.request.files.keys())))

		# Create the File document
		file_doc = frappe.get_doc({
			"doctype": "File",
			"file_name": clean_filename(file_obj.filename),
			"is_private": 1,
			"content": file_obj.read()
		})
		
		file_doc.insert(ignore_permissions=True)

		return {
			"file_url": file_doc.file_url,
			"file_name": file_doc.file_name,
			"file_size": file_doc.file_size
		}
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Vendor Upload Error")
		raise e