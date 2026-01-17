# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import get_url_to_form, get_formatted_email, get_url


def send_bid_notifications(doc, method=None):
	"""
	Send email notifications when a Supplier Quotation is submitted.
	Sends technical bid documents to technical email and commercial bid documents to commercial email.
	"""
	# Only process on submit
	if doc.docstatus != 1:
		return
	
	# Get vendor settings
	settings = frappe.get_single("Vendor Settings")
	
	if not settings:
		return
	
	# Send technical bid email
	if settings.technical_bid_email and settings.send_technical_on_submit:
		send_technical_bid_email(doc, settings.technical_bid_email)
	
	# Send commercial bid email
	if settings.commercial_bid_email and settings.send_commercial_on_submit:
		send_commercial_bid_email(doc, settings.commercial_bid_email)


def send_technical_bid_email(doc, email):
	"""Send technical bid documents to technical email"""
	try:
		technical_docs = doc.get("technical_bid_docs") or []
		
		if not technical_docs:
			frappe.log_error(
				f"No technical bid documents found for {doc.name}",
				"Technical Bid Email - No Documents"
			)
			return
		
		# Build document list HTML
		docs_html = "<ul>"
		for doc_row in technical_docs:
			file_url = get_url(doc_row.file_url) if doc_row.file_url else "#"
			docs_html += f'<li><a href="{file_url}">{doc_row.document_name}</a> ({doc_row.file_size or "N/A"})</li>'
		docs_html += "</ul>"
		
		# Email subject
		subject = f"Technical Bid Documents - {doc.name}"
		
		# Email message
		message = f"""
		<h3>Technical Bid Documents</h3>
		<p>Technical bid documents have been submitted for Supplier Quotation: <strong>{doc.name}</strong></p>
		
		<h4>Details:</h4>
		<ul>
			<li><strong>Supplier:</strong> {doc.supplier}</li>
			<li><strong>Date:</strong> {doc.get_formatted("transaction_date")}</li>
		</ul>
		
		<h4>Technical Bid Documents:</h4>
		{docs_html}
		
		<p style="margin-top: 20px;">
			<a href="{get_url_to_form(doc.doctype, doc.name)}" style="background-color: #5e64ff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">
				View in System
			</a>
		</p>
		"""
		
		# Send email
		frappe.sendmail(
			recipients=[email],
			subject=subject,
			message=message,
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			delayed=False
		)
		
		frappe.msgprint(
			f"Technical bid documents sent to {email}",
			title="Email Sent",
			indicator="green"
		)
		
	except Exception as e:
		frappe.log_error(
			f"Error sending technical bid email for {doc.name}: {str(e)}",
			"Technical Bid Email Error"
		)


def send_commercial_bid_email(doc, email):
	"""Send quotation and commercial bid documents to commercial email"""
	try:
		commercial_docs = doc.get("commercial_bid_docs") or []
		
		# Build document list HTML (if any commercial docs)
		docs_html = ""
		if commercial_docs:
			docs_html = "<h4>Commercial Bid Documents:</h4><ul>"
			for doc_row in commercial_docs:
				file_url = get_url(doc_row.file_url) if doc_row.file_url else "#"
				docs_html += f'<li><a href="{file_url}">{doc_row.document_name}</a> ({doc_row.file_size or "N/A"})</li>'
			docs_html += "</ul>"
		
		# Build items table
		items_html = """
		<table style="width: 100%; border-collapse: collapse; margin-top: 10px;">
			<thead>
				<tr style="background-color: #f5f7fa; border-bottom: 2px solid #d1d8e0;">
					<th style="padding: 8px; text-align: left; border: 1px solid #d1d8e0;">Item</th>
					<th style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">Qty</th>
					<th style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">Rate</th>
					<th style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">Amount</th>
				</tr>
			</thead>
			<tbody>
		"""
		
		for item in doc.items:
			items_html += f"""
				<tr style="border-bottom: 1px solid #d1d8e0;">
					<td style="padding: 8px; border: 1px solid #d1d8e0;">{item.item_name}</td>
					<td style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">{item.qty} {item.uom or ""}</td>
					<td style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">{item.get_formatted("rate")}</td>
					<td style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">{item.get_formatted("amount")}</td>
				</tr>
			"""
		
		items_html += f"""
			</tbody>
			<tfoot>
				<tr style="background-color: #f5f7fa; font-weight: bold;">
					<td colspan="3" style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">Grand Total:</td>
					<td style="padding: 8px; text-align: right; border: 1px solid #d1d8e0;">{doc.get_formatted("grand_total")}</td>
				</tr>
			</tfoot>
		</table>
		"""
		
		# Email subject
		subject = f"Supplier Quotation Submitted - {doc.name}"
		
		# Email message
		message = f"""
		<h3>Supplier Quotation Submitted</h3>
		<p>A new supplier quotation has been submitted: <strong>{doc.name}</strong></p>
		
		<h4>Details:</h4>
		<ul>
			<li><strong>Supplier:</strong> {doc.supplier}</li>
			<li><strong>Company:</strong> {doc.company}</li>
			<li><strong>Date:</strong> {doc.get_formatted("transaction_date")}</li>
			<li><strong>Currency:</strong> {doc.currency}</li>
		</ul>
		
		<h4>Items:</h4>
		{items_html}
		
		{docs_html}
		
		{f'<h4>Terms:</h4><p>{doc.terms}</p>' if doc.terms else ''}
		
		<p>
			<a href="{get_url_to_form(doc.doctype, doc.name)}" style="background-color: #5e64ff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block; margin-top: 10px;">
				View Full Quotation
			</a>
		</p>
		"""
		
		# Send email
		frappe.sendmail(
			recipients=[email],
			subject=subject,
			message=message,
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			delayed=False
		)
		
		frappe.msgprint(
			f"Quotation and commercial documents sent to {email}",
			title="Email Sent",
			indicator="green"
		)
		
	except Exception as e:
		frappe.log_error(
			f"Error sending commercial bid email for {doc.name}: {str(e)}",
			"Commercial Bid Email Error"
		)

