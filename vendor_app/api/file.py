# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import frappe
from frappe import _
import os

@frappe.whitelist()
def upload_bid_file(**kwargs):
	"""
	Custom file upload handler for Vendor Portal.
	Allows suppliers to upload private bid documents without needing
	direct 'Create' permission on the File doctype.
	"""
	if frappe.session.user == 'Guest':
		frappe.throw(_("You must be logged in to upload files"), frappe.PermissionError)

	file_obj = frappe.request.files.get('file')
	if not file_obj:
		frappe.throw(_("No file uploaded"))

	
	# Create the File document
	# We use ignore_permissions=True to allow the supplier to create the file
	# The file is set as private so only they (owner) and System Managers can see it
	file_doc = frappe.get_doc({
		"doctype": "File",
			"file_name": os.path.basename(file_obj.filename),
		"is_private": 1,
		"content": file_obj.read()
	})
	
	file_doc.insert(ignore_permissions=True)

	return {
		"file_url": file_doc.file_url,
		"file_name": file_doc.file_name,
		"file_size": file_doc.file_size
	}