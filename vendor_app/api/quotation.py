# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import datetime
import json
import frappe
from frappe import _
from frappe.utils import get_time, getdate, nowdate, get_datetime, cint, flt
from erpnext.accounts.party import get_party_account_currency
from vendor_app.utils.supplier_portal import get_unique_supplier_for_user, validate_user_can_act_for_supplier


def _rfq_opening_app_installed():
	return frappe.db.exists("DocType", "RFQ Opening Settings") and frappe.db.has_column("Supplier Quotation", "submission_status")


def _skip_committee_opening(rfq_name):
	if not _rfq_opening_app_installed():
		return True
	return bool(cint(frappe.db.get_single_value("RFQ Opening Settings", "skip_supplier_quotation_opening_by_committee")))


def _allow_multiple_supplier_quotations():
	if not _rfq_opening_app_installed():
		return True
	return bool(cint(frappe.db.get_single_value("RFQ Opening Settings", "allow_multiple_supplier_quotations_from_portal")))


def _get_rfq_currency_context(rfq_name, fallback_currency=None):
	if not rfq_name:
		return {"currency": fallback_currency, "conversion_rate": 1.0, "plc_conversion_rate": 1.0}
	fields = ["currency", "conversion_rate"]
	if frappe.db.has_column("Request for Quotation", "rfq_readable_exchange_rate"):
		fields.append("rfq_readable_exchange_rate")
	if frappe.db.has_column("Request for Quotation", "plc_conversion_rate"):
		fields.append("plc_conversion_rate")
	values = frappe.db.get_value("Request for Quotation", rfq_name, fields, as_dict=True) or {}
	readable_rate = flt(values.get("rfq_readable_exchange_rate"))
	conversion_rate = (1 / readable_rate) if readable_rate > 0 else (flt(values.get("conversion_rate")) or 1.0)
	plc_conversion_rate = flt(values.get("plc_conversion_rate")) or conversion_rate
	return {
		"currency": values.get("currency") or fallback_currency,
		"conversion_rate": conversion_rate,
		"plc_conversion_rate": plc_conversion_rate,
	}


def _get_rfq_request_mode(rfq_name):
	if not rfq_name or not frappe.db.has_column("Request for Quotation", "rfq_request_mode"):
		return ""
	return (frappe.db.get_value("Request for Quotation", rfq_name, "rfq_request_mode") or "").strip()


def _requires_pricing_submission(request_mode):
	return request_mode in {"Quotation Only", "Double Envelope"}


def _requires_technical_docs(request_mode):
	return request_mode in {"Staged RFP", "Double Envelope"}


def _supports_commercial_doc_uploads(request_mode):
	return request_mode == "Double Envelope"


def _apply_rfq_currency_context(sq_doc, rfq_name):
	context = _get_rfq_currency_context(rfq_name, sq_doc.get("currency"))
	if context.get("currency"):
		sq_doc.currency = context.get("currency")
	sq_doc.conversion_rate = context.get("conversion_rate") or 1.0
	if sq_doc.meta.has_field("plc_conversion_rate"):
		sq_doc.plc_conversion_rate = context.get("plc_conversion_rate") or sq_doc.conversion_rate


def _normalize_bid_doc_payload(docs):
	normalized = []
	seen = set()
	for doc in (docs or []):
		if not doc or not isinstance(doc, dict):
			continue
		file_url = (doc.get("url") or "").strip()
		document_name = (doc.get("name") or "").strip()
		if not file_url:
			continue
		key = (file_url, document_name)
		if key in seen:
			continue
		seen.add(key)
		normalized.append(
			{
				"name": document_name or file_url.split("/")[-1],
				"url": file_url,
				"size": doc.get("size") or "",
			}
		)
	return normalized


def _sync_bid_docs(sq_doc, fieldname, docs):
	existing_rows = list(sq_doc.get(fieldname) or [])
	existing_by_url = {}
	for row in existing_rows:
		if row.file_url and row.file_url not in existing_by_url:
			existing_by_url[row.file_url] = row

	sq_doc.set(fieldname, [])
	for doc in _normalize_bid_doc_payload(docs):
		existing = existing_by_url.get(doc["url"])
		sq_doc.append(
			fieldname,
			{
				"document_name": doc["name"],
				"file_url": doc["url"],
				"file_size": doc["size"] or (existing.file_size if existing else ""),
				"uploaded_on": (existing.uploaded_on if existing else get_datetime()),
			},
		)


def _append_supplier_quotation_items(sq_doc, items, supplier, rfq_name, request_mode, include_zero_rate=False):
	sq_doc.items = []
	for item_data in items or []:
		qty = flt(item_data.get("qty"))
		rate = flt(item_data.get("rate"))
		if qty <= 0:
			continue
		if not include_zero_rate and _requires_pricing_submission(request_mode) and rate <= 0:
			continue
		sq_doc.append(
			"items",
			{
				"item_code": item_data.get("item_code"),
				"item_name": item_data.get("item_name"),
				"description": item_data.get("description", ""),
				"qty": qty,
				"rate": rate,
				"uom": item_data.get("uom"),
				"conversion_factor": item_data.get("conversion_factor", 1),
				"stock_qty": item_data.get("stock_qty", qty * item_data.get("conversion_factor", 1)),
				"warehouse": item_data.get("warehouse", ""),
				"material_request": item_data.get("material_request", ""),
				"material_request_item": item_data.get("material_request_item", ""),
				"request_for_quotation_item": item_data.get("name"),
				"request_for_quotation": rfq_name,
				"supplier_part_no": frappe.db.get_value(
					"Item Supplier",
					{"parent": item_data.get("item_code"), "supplier": supplier},
					"supplier_part_no",
				)
				or "",
			},
		)


def _validate_mode_specific_submission(quotation_data, rfq_name):
	request_mode = _get_rfq_request_mode(rfq_name)
	items = quotation_data.get("items") or []
	technical_docs = _normalize_bid_doc_payload(quotation_data.get("technical_bid_docs"))
	commercial_docs = _normalize_bid_doc_payload(quotation_data.get("commercial_bid_docs"))

	if _requires_pricing_submission(request_mode):
		priced_items = [item for item in items if flt(item.get("qty")) > 0 and flt(item.get("rate")) > 0]
		if not priced_items:
			frappe.throw(_("Enter a quotation rate greater than zero for at least one RFQ item before submitting."))
	else:
		scoped_items = [item for item in items if flt(item.get("qty")) > 0]
		if not scoped_items:
			frappe.throw(_("This technical submission must retain the RFQ item scope before it can be submitted."))

	if _requires_technical_docs(request_mode) and not technical_docs:
		frappe.throw(_("Upload at least one technical bid document before submitting this RFQ response."))

	if not _supports_commercial_doc_uploads(request_mode):
		quotation_data["commercial_bid_docs"] = []

	return request_mode


def _count_supplier_rfq_quotations(supplier, rfq_name, exclude_quotation=None):
	if not supplier or not rfq_name:
		return 0
	filters = {"supplier": supplier, "rfq": rfq_name, "exclude": exclude_quotation or ""}
	return frappe.db.sql("""
		SELECT COUNT(DISTINCT sq.name)
		FROM `tabSupplier Quotation` sq
		JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
		WHERE sq.supplier = %(supplier)s
		AND sq.docstatus < 2
		AND sqi.request_for_quotation = %(rfq)s
		AND (%(exclude)s = '' OR sq.name != %(exclude)s)
	""", filters)[0][0] or 0


def _validate_rfq_portal_submission(rfq_name, supplier, exclude_quotation=None):
	if not rfq_name:
		frappe.throw(_("Request for Quotation is required before supplier submission."))

	_validate_rfq_submission_window(rfq_name)

	if _rfq_opening_app_installed() and not _allow_multiple_supplier_quotations() and _count_supplier_rfq_quotations(supplier, rfq_name, exclude_quotation):
		frappe.throw(_("Supplier Quotation for Request for Quotation {0} already submitted").format(rfq_name))


def _validate_rfq_submission_window(rfq_name):
	if not rfq_name:
		return

	rfq = frappe.db.get_value(
		"Request for Quotation",
		rfq_name,
		["docstatus", "status", "closing_date", "closing_time"],
		as_dict=True,
	)
	if not rfq or rfq.docstatus != 1 or rfq.status == "Cancelled":
		frappe.throw(_("This Request for Quotation is not open for supplier submission."))
	if rfq.closing_date:
		closing_datetime = _get_rfq_closing_datetime(rfq.closing_date, rfq.closing_time)
		if get_datetime() > get_datetime(closing_datetime):
			frappe.throw(_("This RFQ closed on {0}. Supplier submissions are no longer allowed.").format(closing_datetime))


def _get_rfq_closing_datetime(closing_date, closing_time=None):
	closing_date = getdate(closing_date)
	if isinstance(closing_time, datetime.timedelta):
		closing_time = (datetime.datetime.min + closing_time).time()
	elif isinstance(closing_time, str) and closing_time.strip():
		closing_time = get_time(closing_time)
	elif not closing_time:
		closing_time = datetime.time(23, 59, 59)
	return datetime.datetime.combine(closing_date, closing_time)


def _apply_rfq_opening_status(sq_doc, rfq_name):
	if rfq_name and _rfq_opening_app_installed() and not _skip_committee_opening(rfq_name):
		sq_doc.submission_status = "Pending"


def _get_supplier_quotation_valid_till(quotation_data):
	valid_till = quotation_data.get("valid_till")
	if valid_till:
		return valid_till

	rfq_name = quotation_data.get("rfq_name")
	if rfq_name:
		rfq_dates = frappe.db.get_value(
			"Request for Quotation",
			rfq_name,
			["closing_date", "schedule_date"],
			as_dict=True,
		)
		if rfq_dates:
			return rfq_dates.get("closing_date") or rfq_dates.get("schedule_date") or nowdate()

	return nowdate()


def _get_rfq_title(rfq_name):
	if not rfq_name:
		return ""
	fields = []
	if frappe.db.has_column("Request for Quotation", "rfq_title"):
		fields.append("rfq_title")
	if frappe.db.has_column("Request for Quotation", "title"):
		fields.append("title")
	if not fields:
		return ""
	values = frappe.db.get_value("Request for Quotation", rfq_name, fields, as_dict=True)
	if not values:
		return ""
	return values.get("rfq_title") or values.get("title") or ""


def _apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name):
	if not rfq_name or not frappe.db.has_column("Supplier Quotation", "title"):
		return
	rfq_title = _get_rfq_title(rfq_name)
	if rfq_title:
		sq_doc.title = rfq_title


@frappe.whitelist(allow_guest=True)
def create_and_submit_quotation(quotation_data):
	"""
	Create and submit a Supplier Quotation from RFQ
	This fixes the issue where quotations remain as draft
	"""
	try:
		if frappe.session.user == 'Guest':
			frappe.throw(_("Please login to proceed"), frappe.PermissionError)

		# Handle both dict and JSON string
		if isinstance(quotation_data, str):
			quotation_data = json.loads(quotation_data)
		
		# Validate user has unambiguous supplier access
		rfq_name = quotation_data.get("rfq_name")
		supplier = quotation_data.get("supplier")
		validate_user_can_act_for_supplier(supplier)
		_validate_rfq_submission_window(rfq_name)
		_validate_rfq_portal_submission(rfq_name, supplier)
		request_mode = _validate_mode_specific_submission(quotation_data, rfq_name)

		# Get currency if not provided
		fallback_currency = quotation_data.get("currency") or get_party_account_currency(
			"Supplier", quotation_data.get("supplier"), quotation_data.get("company")
		)
		currency_context = _get_rfq_currency_context(rfq_name, fallback_currency)
		currency = currency_context.get("currency")
		
		# Get buying price list if not provided
		buying_price_list = quotation_data.get("buying_price_list") or frappe.db.get_value(
			"Buying Settings", None, "buying_price_list"
		)
		
		# Use the RFQ closing date as the supplier quotation validity date by default.
		valid_till = _get_supplier_quotation_valid_till(quotation_data)
		
		# Create Supplier Quotation document
		sq_doc = frappe.get_doc({
			"doctype": "Supplier Quotation",
			"supplier": supplier,
			"company": quotation_data.get("company"),
			"currency": currency,
			"conversion_rate": currency_context.get("conversion_rate") or 1.0,
			"plc_conversion_rate": currency_context.get("plc_conversion_rate") or currency_context.get("conversion_rate") or 1.0,
			"buying_price_list": buying_price_list,
			"transaction_date": nowdate(),
			"valid_till": valid_till,
			"terms": quotation_data.get("terms", ""),
		})
		
		_append_supplier_quotation_items(
			sq_doc,
			quotation_data.get("items"),
			supplier,
			rfq_name,
			request_mode,
			include_zero_rate=not _requires_pricing_submission(request_mode),
		)
		_sync_bid_docs(sq_doc, "technical_bid_docs", quotation_data.get("technical_bid_docs"))
		_sync_bid_docs(
			sq_doc,
			"commercial_bid_docs",
			quotation_data.get("commercial_bid_docs") if _supports_commercial_doc_uploads(request_mode) else [],
		)
		
		_apply_rfq_opening_status(sq_doc, rfq_name)
		_apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name)

		# Set missing values
		sq_doc.flags.ignore_permissions = True
		sq_doc.run_method("set_missing_values")
		sq_doc.save()
		
		# Submit the quotation (this is the key fix!)
		sq_doc.submit()
		
		frappe.db.commit()
		
		return {
			"success": True,
			"quotation_name": sq_doc.name,
			"message": _("Quotation {0} created and submitted successfully").format(sq_doc.name)
		}
		
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Create Quotation Error")
		return {
			"success": False,
			"message": str(e) or _("Error creating quotation")
		}


@frappe.whitelist(allow_guest=True)
def create_draft_quotation(quotation_data):
	"""
	Create or update a draft Supplier Quotation from RFQ (without submitting)
	If a draft already exists for this RFQ and supplier, it will be updated instead of creating a new one
	"""
	try:
		if frappe.session.user == 'Guest':
			frappe.throw(_("Please login to proceed"), frappe.PermissionError)

		# Handle both dict and JSON string
		if isinstance(quotation_data, str):
			quotation_data = json.loads(quotation_data)
		
		# Debug logging to trace document submission
		frappe.log_error(
			f"Tech Docs: {len(quotation_data.get('technical_bid_docs', []))}, Comm Docs: {len(quotation_data.get('commercial_bid_docs', []))}", 
			"Quotation Submission Debug"
		)
		
		# Validate user has unambiguous supplier access
		rfq_name = quotation_data.get("rfq_name")
		supplier = quotation_data.get("supplier")
		validate_user_can_act_for_supplier(supplier)
		request_mode = _get_rfq_request_mode(rfq_name)
		
		# Check if a draft quotation already exists for this RFQ and supplier
		existing_draft = None
		if rfq_name:
			existing_drafts = frappe.db.sql("""
				SELECT DISTINCT sq.name
				FROM `tabSupplier Quotation` sq
				INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
				WHERE sq.supplier = %(supplier)s
				AND sq.docstatus = 0
				AND sqi.request_for_quotation = %(rfq)s
				LIMIT 1
			""", {"supplier": supplier, "rfq": rfq_name}, as_dict=1)
			
			if existing_drafts:
				existing_draft = existing_drafts[0].name
		
		# If draft exists, update it instead of creating new
		if existing_draft:
			# Use update_draft_quotation logic
			sq_doc = frappe.get_doc("Supplier Quotation", existing_draft)
			
			if sq_doc.docstatus != 0:
				frappe.throw(_("Only draft quotations can be updated"), frappe.PermissionError)
			
			if sq_doc.supplier != supplier:
				frappe.throw(_("You don't have permission to update this draft"), frappe.PermissionError)
			
			# Update quotation fields
			sq_doc.terms = quotation_data.get("terms", "")
			_apply_rfq_currency_context(sq_doc, rfq_name)
			sq_doc.valid_till = _get_supplier_quotation_valid_till(quotation_data)
			_apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name)
			_append_supplier_quotation_items(
				sq_doc,
				quotation_data.get("items"),
				supplier,
				rfq_name,
				request_mode,
				include_zero_rate=True,
			)
			_sync_bid_docs(sq_doc, "technical_bid_docs", quotation_data.get("technical_bid_docs"))
			_sync_bid_docs(
				sq_doc,
				"commercial_bid_docs",
				quotation_data.get("commercial_bid_docs") if _supports_commercial_doc_uploads(request_mode) else [],
			)
			
			sq_doc.flags.ignore_permissions = True
			sq_doc.run_method("set_missing_values")
			sq_doc.save()
			frappe.db.commit()
			
			return {
				"success": True,
				"quotation_name": sq_doc.name,
				"message": _("Quotation {0} updated successfully").format(sq_doc.name)
			}
		
		# Create new draft if none exists
		# Get currency if not provided
		fallback_currency = quotation_data.get("currency") or get_party_account_currency(
			"Supplier", supplier, quotation_data.get("company")
		)
		currency_context = _get_rfq_currency_context(rfq_name, fallback_currency)
		currency = currency_context.get("currency")
		
		# Get buying price list if not provided
		buying_price_list = quotation_data.get("buying_price_list") or frappe.db.get_value(
			"Buying Settings", None, "buying_price_list"
		)
		
		# Create Supplier Quotation document
		sq_doc = frappe.get_doc({
			"doctype": "Supplier Quotation",
			"supplier": supplier,
			"company": quotation_data.get("company"),
			"currency": currency,
			"conversion_rate": currency_context.get("conversion_rate") or 1.0,
			"plc_conversion_rate": currency_context.get("plc_conversion_rate") or currency_context.get("conversion_rate") or 1.0,
			"buying_price_list": buying_price_list,
			"transaction_date": nowdate(),
			"valid_till": _get_supplier_quotation_valid_till(quotation_data),
			"terms": quotation_data.get("terms", ""),
		})
		_apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name)
		
		_append_supplier_quotation_items(
			sq_doc,
			quotation_data.get("items"),
			supplier,
			rfq_name,
			request_mode,
			include_zero_rate=True,
		)
		_sync_bid_docs(sq_doc, "technical_bid_docs", quotation_data.get("technical_bid_docs"))
		_sync_bid_docs(
			sq_doc,
			"commercial_bid_docs",
			quotation_data.get("commercial_bid_docs") if _supports_commercial_doc_uploads(request_mode) else [],
		)
		
		# Set missing values
		sq_doc.flags.ignore_permissions = True
		sq_doc.run_method("set_missing_values")
		sq_doc.save()  # Save as draft (don't submit)
		
		frappe.db.commit()
		
		return {
			"success": True,
			"quotation_name": sq_doc.name,
			"message": _("Quotation {0} saved as draft").format(sq_doc.name)
		}
		
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Create Draft Quotation Error")
		return {
			"success": False,
			"message": str(e) or _("Error creating draft quotation")
		}


@frappe.whitelist(allow_guest=True)
def update_draft_quotation(quotation_name, quotation_data):
	"""
	Update an existing draft Supplier Quotation
	"""
	try:
		if frappe.session.user == 'Guest':
			frappe.throw(_("Please login to proceed"), frappe.PermissionError)

		# Handle both dict and JSON string
		if isinstance(quotation_data, str):
			quotation_data = json.loads(quotation_data)
		
		# Get the quotation document
		sq_doc = frappe.get_doc("Supplier Quotation", quotation_name)
		
		# Validate user has unambiguous supplier access
		validate_user_can_act_for_supplier(sq_doc.supplier)
		rfq_name = quotation_data.get("rfq_name")
		if not rfq_name:
			for item in sq_doc.items:
				if item.request_for_quotation:
					rfq_name = item.request_for_quotation
					break
		request_mode = _get_rfq_request_mode(rfq_name)
		
		# Check if it's a draft
		if sq_doc.docstatus != 0:
			frappe.throw(_("Only draft quotations can be updated"), frappe.PermissionError)
		
		# Update terms
		if "terms" in quotation_data:
			sq_doc.terms = quotation_data.get("terms", "")
		
		# Update currency if provided
		if "currency" in quotation_data:
			sq_doc.currency = quotation_data.get("currency")

		sq_doc.valid_till = quotation_data.get("valid_till") or sq_doc.valid_till or _get_supplier_quotation_valid_till(quotation_data)
		_apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name)
		
		_append_supplier_quotation_items(
			sq_doc,
			quotation_data.get("items"),
			sq_doc.supplier,
			quotation_data.get("rfq_name") or rfq_name,
			request_mode,
			include_zero_rate=True,
		)
		_sync_bid_docs(sq_doc, "technical_bid_docs", quotation_data.get("technical_bid_docs"))
		_sync_bid_docs(
			sq_doc,
			"commercial_bid_docs",
			quotation_data.get("commercial_bid_docs") if _supports_commercial_doc_uploads(request_mode) else [],
		)
		
		# Set missing values and save
		sq_doc.flags.ignore_permissions = True
		sq_doc.run_method("set_missing_values")
		sq_doc.save()
		
		frappe.db.commit()
		
		return {
			"success": True,
			"quotation_name": sq_doc.name,
			"message": _("Quotation {0} updated successfully").format(sq_doc.name)
		}
		
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Update Draft Quotation Error")
		return {
			"success": False,
			"message": str(e) or _("Error updating quotation")
		}


@frappe.whitelist(allow_guest=True)
def submit_draft_quotation(quotation_name):
	"""
	Submit an existing draft Supplier Quotation
	"""
	try:
		if frappe.session.user == 'Guest':
			frappe.throw(_("Please login to proceed"), frappe.PermissionError)

		# Get the quotation document
		sq_doc = frappe.get_doc("Supplier Quotation", quotation_name)
		
		# Validate user has unambiguous supplier access
		validate_user_can_act_for_supplier(sq_doc.supplier)
		
		# Check if it's a draft
		if sq_doc.docstatus != 0:
			frappe.throw(_("Only draft quotations can be submitted"), frappe.PermissionError)
		
		rfq_name = None
		for item in sq_doc.items:
			if item.request_for_quotation:
				rfq_name = item.request_for_quotation
				break

		_validate_rfq_portal_submission(rfq_name, sq_doc.supplier, exclude_quotation=sq_doc.name)
		request_mode = _validate_mode_specific_submission(
			{
				"items": [
					{"qty": item.qty, "rate": item.rate}
					for item in (sq_doc.items or [])
				],
				"technical_bid_docs": [
					{"name": row.document_name, "url": row.file_url, "size": row.file_size}
					for row in (sq_doc.get("technical_bid_docs") or [])
				],
				"commercial_bid_docs": [
					{"name": row.document_name, "url": row.file_url, "size": row.file_size}
					for row in (sq_doc.get("commercial_bid_docs") or [])
				],
			},
			rfq_name,
		)
		_apply_rfq_opening_status(sq_doc, rfq_name)
		_apply_rfq_title_to_supplier_quotation(sq_doc, rfq_name)
		_apply_rfq_currency_context(sq_doc, rfq_name)
		if not _supports_commercial_doc_uploads(request_mode):
			_sync_bid_docs(sq_doc, "commercial_bid_docs", [])

		# Submit the quotation
		sq_doc.flags.ignore_permissions = True
		sq_doc.submit()
		
		frappe.db.commit()
		
		return {
			"success": True,
			"quotation_name": sq_doc.name,
			"message": _("Quotation {0} submitted successfully").format(sq_doc.name)
		}
		
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Submit Draft Quotation Error")
		return {
			"success": False,
			"message": str(e) or _("Error submitting quotation")
		}


@frappe.whitelist()
def get_quotations_for_supplier():
	"""Get all quotations for the current supplier"""
	try:
		supplier = get_unique_supplier_for_user()
		if not supplier:
			return []
		
		quotations = frappe.db.sql("""
			SELECT 
				name,
				status,
				transaction_date,
				grand_total,
				currency,
				company,
				docstatus
			FROM 
				`tabSupplier Quotation`
			WHERE 
				supplier = %(supplier)s
				AND docstatus < 2
			ORDER BY 
				transaction_date DESC, creation DESC
			LIMIT 100
		""", {"supplier": supplier}, as_dict=1)
		
		return quotations
		
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Get Quotations Error")
		return []

@frappe.whitelist()
def unseal_rfq(rfq_name):
	frappe.throw(_("RFQ opening is managed by RFQ Opening Process. Use the committee ToDo opening flow."), frappe.PermissionError)


@frappe.whitelist()
def open_commercial_bid(rfq_name):
	frappe.throw(_("Commercial bid opening is managed by RFQ Opening Process."), frappe.PermissionError)
