# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import json
import datetime
import frappe
from frappe import _
from frappe.utils import formatdate, get_time, getdate, get_datetime, now_datetime
from vendor_app.utils.supplier_portal import get_unique_supplier_for_user
import frappe.sessions


def _normalize_bid_docs(doc_rows):
	"""Normalize bid document child rows for template rendering."""
	normalized = []
	for row in (doc_rows or []):
		file_url = row.get("file_url") if hasattr(row, "get") else getattr(row, "file_url", None)
		if not file_url:
			continue
		normalized.append({
			"name": row.get("document_name") if hasattr(row, "get") else getattr(row, "document_name", ""),
			"url": file_url,
			"size": row.get("file_size") if hasattr(row, "get") else getattr(row, "file_size", "")
		})
	return normalized


def _format_file_size(size):
	if not size:
		return ""
	try:
		size = float(size)
	except (TypeError, ValueError):
		return ""

	for unit in ("B", "KB", "MB", "GB"):
		if size < 1024 or unit == "GB":
			return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
		size = size / 1024
	return ""


def _get_rfq_attachments(rfq_name):
	files = frappe.get_all(
		"File",
		filters={
			"attached_to_doctype": "Request for Quotation",
			"attached_to_name": rfq_name,
		},
		fields=["file_name", "file_url", "file_size"],
		order_by="creation asc",
		ignore_permissions=True,
	)
	return [
		{
			"name": row.file_name,
			"url": row.file_url,
			"size": _format_file_size(row.file_size),
		}
		for row in files
		if row.file_url
	]


def _is_rfq_expired(rfq_doc):
	if not rfq_doc.closing_date:
		return False
	closing_time = rfq_doc.closing_time
	if isinstance(closing_time, datetime.timedelta):
		closing_time = (datetime.datetime.min + closing_time).time()
	elif isinstance(closing_time, str) and closing_time.strip():
		closing_time = get_time(closing_time)
	elif not closing_time:
		closing_time = datetime.time(23, 59, 59)
	closing_datetime = datetime.datetime.combine(getdate(rfq_doc.closing_date), closing_time)
	return now_datetime() > get_datetime(closing_datetime)


def get_context(context):
	context.no_cache = 1
	
	# Get RFQ name from URL parameter
	rfq_name = frappe.form_dict.get("name")
	if not rfq_name:
		frappe.throw(_("RFQ name is required"), frappe.PermissionError)
	
	# Ensure we have a string (in case it comes as a list)
	if isinstance(rfq_name, list):
		rfq_name = rfq_name[0]
	rfq_name = str(rfq_name).strip()
	
	# Get supplier for current user
	supplier = get_supplier()
	if not supplier:
		frappe.throw(_("No supplier found for this user"), frappe.PermissionError)
	
	# Check if supplier has access to this RFQ
	if not check_supplier_has_access(supplier, rfq_name):
		frappe.throw(_("You don't have permission to access this RFQ"), frappe.PermissionError)
	
	# Get RFQ document
	rfq_doc = frappe.get_doc("Request for Quotation", rfq_name)
	rfq_request_mode = (rfq_doc.get("rfq_request_mode") or "").strip()
	
	# Get supplier details
	supplier_doc = frappe.get_doc("Supplier", supplier)
	
	# Get currency information
	# RFQ currency takes precedence - if set, it's mandatory for all quotations
	rfq_currency = rfq_doc.get("currency") or None
	
	if rfq_currency:
		# RFQ has a specified currency - use it exclusively
		currency = rfq_currency
		currency_is_fixed = True  # Currency cannot be changed by supplier
	else:
		# Fallback to supplier or company default if RFQ currency not set
		currency = supplier_doc.default_currency or frappe.get_cached_value(
			"Company", rfq_doc.company, "default_currency"
		)
		currency_is_fixed = False  # Supplier can choose currency
	
	currency_symbol = frappe.db.get_value("Currency", currency, "symbol", cache=True) or currency
	number_format = frappe.db.get_value("Currency", currency, "number_format", cache=True) or "#,###.##"
	
	# Get list of enabled currencies for dropdown (only if currency is not fixed)
	currency_options = []
	if not currency_is_fixed:
		enabled_currencies = frappe.get_all("Currency",
			filters={"enabled": 1},
			fields=["name", "currency_name", "symbol"],
			order_by="name"
		)
		
		# Format currencies for dropdown (name: symbol format)
		for curr in enabled_currencies:
			display_name = f"{curr.name} ({curr.symbol or curr.name})"
			currency_options.append({
				"value": curr.name,
				"label": display_name,
				"symbol": curr.symbol or curr.name
			})
	else:
		# Only include the RFQ currency in options
		rfq_curr_symbol = frappe.db.get_value("Currency", currency, "symbol", cache=True) or currency
		currency_options.append({
			"value": currency,
			"label": f"{currency} ({rfq_curr_symbol})",
			"symbol": rfq_curr_symbol
		})
	
	# Get existing quotations for this RFQ
	existing_quotations = get_existing_quotations(supplier, rfq_name)
	
	# Check if there's a submitted quotation
	has_submitted_quotation = any(q.get("is_submitted") for q in existing_quotations)
	
	# Get submitted quotation details for read-only display
	submitted_quotation = None
	submitted_quotation_items_map = {}  # Map of idx -> rate for easy template access
	if has_submitted_quotation:
		submitted_quotation_dict = next((q for q in existing_quotations if q.get("is_submitted")), None)
		if submitted_quotation_dict:
			# Load full quotation document with items
			try:
				sq_doc = frappe.get_doc("Supplier Quotation", submitted_quotation_dict["name"])
				submitted_quotation = {
					"name": sq_doc.name,
					"terms": sq_doc.terms or "",
					"currency": sq_doc.currency,
					"technical_bid_docs": _normalize_bid_docs(sq_doc.get("technical_bid_docs")),
					"commercial_bid_docs": _normalize_bid_docs(sq_doc.get("commercial_bid_docs")),
					"items": []
				}

				# Build RFQ item lookup for robust submitted-item mapping
				rfq_items_by_name = {item.name: item for item in (rfq_doc.items or []) if item.name}
				rfq_items_by_code = {}
				for item in (rfq_doc.items or []):
					if item.item_code and item.item_code not in rfq_items_by_code:
						rfq_items_by_code[item.item_code] = item

				# Map quotation items to RFQ items by RFQ item link, fallback to item_code
				for sq_item in sq_doc.items:
					rfq_item = None
					if sq_item.request_for_quotation_item:
						rfq_item = rfq_items_by_name.get(sq_item.request_for_quotation_item)
					if not rfq_item and sq_item.item_code:
						rfq_item = rfq_items_by_code.get(sq_item.item_code)
					if not rfq_item:
						continue

					submitted_quotation["items"].append({
						"idx": rfq_item.idx,
						"rate": sq_item.rate,
						"qty": sq_item.qty
					})
					submitted_quotation_items_map[rfq_item.idx] = {
						"rate": sq_item.rate,
						"qty": sq_item.qty
					}
			except Exception as e:
				frappe.log_error(f"Error loading submitted quotation {submitted_quotation_dict['name']}: {e}", "RFQ Detail Page")
				pass
	
	rfq_items_by_name = {item.name: item for item in (rfq_doc.items or []) if item.name}
	rfq_items_by_code = {}
	for item in (rfq_doc.items or []):
		if item.item_code and item.item_code not in rfq_items_by_code:
			rfq_items_by_code[item.item_code] = item

	def get_rfq_item_for_quotation_item(sq_item):
		rfq_item = None
		if sq_item.request_for_quotation_item:
			rfq_item = rfq_items_by_name.get(sq_item.request_for_quotation_item)
		if not rfq_item and sq_item.item_code:
			rfq_item = rfq_items_by_code.get(sq_item.item_code)
		return rfq_item

	def add_draft_item(draft_items, draft_items_map, sq_item):
		rfq_item = get_rfq_item_for_quotation_item(sq_item)
		if not rfq_item:
			return
		item_data = {
			"idx": rfq_item.idx,
			"item_code": sq_item.item_code,
			"rate": sq_item.rate,
			"qty": sq_item.qty
		}
		draft_items.append(item_data)
		draft_items_map[rfq_item.idx] = item_data

	# Get draft quotation if exists (for editing)
	# Check if draft name is provided in URL
	draft_name = frappe.form_dict.get("draft")
	draft_quotation = None
	draft_quotation_data = None
	draft_quotation_items_map = {}
	
	if draft_name:
		# Load specific draft quotation
		try:
			draft_doc = frappe.get_doc("Supplier Quotation", draft_name)
			if draft_doc.supplier == supplier and draft_doc.docstatus == 0:
				draft_quotation = {"name": draft_doc.name}
				draft_quotation_data = {
					"name": draft_doc.name,
					"terms": draft_doc.terms or "",
					"currency": draft_doc.currency,
					"technical_bid_docs": [{"name": d.document_name, "url": d.file_url, "size": d.file_size or ""} for d in (draft_doc.get("technical_bid_docs") or [])],
					"commercial_bid_docs": [{"name": d.document_name, "url": d.file_url, "size": d.file_size or ""} for d in (draft_doc.get("commercial_bid_docs") or [])],
					"items": []
				}
				for item in draft_doc.items:
					add_draft_item(draft_quotation_data["items"], draft_quotation_items_map, item)
		except:
			pass
	
	if not draft_quotation:
		# Get first draft quotation if no specific one requested
		draft_quotation = next((q for q in existing_quotations if q.get("is_draft")), None)
		if draft_quotation:
			# Load draft quotation items for editing
			draft_doc = frappe.get_doc("Supplier Quotation", draft_quotation["name"])
			draft_quotation_data = {
				"name": draft_doc.name,
				"terms": draft_doc.terms or "",
				"currency": draft_doc.currency,
				"technical_bid_docs": [{"name": d.document_name, "url": d.file_url, "size": d.file_size or ""} for d in (draft_doc.get("technical_bid_docs") or [])],
				"commercial_bid_docs": [{"name": d.document_name, "url": d.file_url, "size": d.file_size or ""} for d in (draft_doc.get("commercial_bid_docs") or [])],
				"items": []
			}
			for item in draft_doc.items:
				add_draft_item(draft_quotation_data["items"], draft_quotation_items_map, item)
	
	context.doc = rfq_doc
	context.rfq_request_mode = rfq_request_mode
	context.show_pricing_section = rfq_request_mode in ("Quotation Only", "Double Envelope")
	context.show_technical_section = rfq_request_mode in ("Staged RFP", "Double Envelope")
	context.show_commercial_doc_section = rfq_request_mode == "Double Envelope"
	context.supplier = supplier
	context.rfq_attachments = _get_rfq_attachments(rfq_name)
	context.currency = currency
	context.currency_symbol = currency_symbol
	context.currency_is_fixed = currency_is_fixed  # Flag to indicate if currency can be changed
	context.number_format = number_format
	context.buying_price_list = supplier_doc.default_price_list or ""
	context.currency_options = currency_options
	context.existing_quotations = existing_quotations
	context.has_submitted_quotation = has_submitted_quotation
	context.is_expired = _is_rfq_expired(rfq_doc)
	context.submitted_quotation = submitted_quotation
	context.submitted_quotation_items_map = submitted_quotation_items_map
	context.draft_quotation = draft_quotation
	context.draft_quotation_data = draft_quotation_data
	context.draft_quotation_items_map = draft_quotation_items_map
	context.pathname = "rfqs"
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.title = rfq_name


def get_supplier():
	"""Get the single supplier linked to current portal user."""
	return get_unique_supplier_for_user()


def check_supplier_has_access(supplier, rfq_name):
	"""Check if supplier has access to this RFQ"""
	return rfq_name in frappe.db.sql_list(
		"""SELECT parent FROM `tabRequest for Quotation Supplier`
		WHERE supplier = %s""",
		(supplier,)
	)


def get_existing_quotations(supplier, rfq_name):
	"""Get existing quotations for this RFQ"""
	workflow_state_select = ", sq.workflow_state" if frappe.db.has_column("Supplier Quotation", "workflow_state") else ", NULL AS workflow_state"
	submission_status_select = ", sq.submission_status" if frappe.db.has_column("Supplier Quotation", "submission_status") else ", NULL AS submission_status"

	quotations = frappe.db.sql(f"""
		SELECT DISTINCT
			sq.name,
			sq.status,
			sq.transaction_date,
			sq.grand_total,
			sq.currency,
			sq.docstatus{workflow_state_select}{submission_status_select}
		FROM
			`tabSupplier Quotation Item` sqi,
			`tabSupplier Quotation` sq
		WHERE
			sq.supplier = %(supplier)s
			AND sqi.request_for_quotation = %(rfq)s
			AND sqi.parent = sq.name
			AND sq.docstatus < 2
		ORDER BY
			sq.creation DESC
	""", {"supplier": supplier, "rfq": rfq_name}, as_dict=1)
	
	for q in quotations:
		q.formatted_date = formatdate(q.transaction_date)
		q.formatted_amount = frappe.format_value(
			q.grand_total,
			{"fieldtype": "Currency", "options": q.currency},
			currency=q.currency
		)
		q.is_submitted = q.docstatus == 1
		q.is_draft = q.docstatus == 0
		q.display_status = q.submission_status or q.workflow_state or ("Draft" if q.docstatus == 0 else "Submitted")
	
	return quotations
