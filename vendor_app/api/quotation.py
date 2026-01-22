# Copyright (c) 2024, Vendor App and Contributors
# License: MIT

import json
import frappe
from frappe import _
from frappe.utils import getdate, nowdate, get_datetime, cint
from erpnext.accounts.party import get_party_account_currency
from erpnext.controllers.website_list_for_contact import get_customers_suppliers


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
		
		# Validate user has supplier access
		customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
		if not suppliers or quotation_data.get("supplier") not in suppliers:
			frappe.throw(_("You don't have permission to create quotations for this supplier"), frappe.PermissionError)
		
		# Get currency if not provided
		currency = quotation_data.get("currency") or get_party_account_currency(
			"Supplier", quotation_data.get("supplier"), quotation_data.get("company")
		)
		
		# Get buying price list if not provided
		buying_price_list = quotation_data.get("buying_price_list") or frappe.db.get_value(
			"Buying Settings", None, "buying_price_list"
		)
		
		# Get valid_till date from RFQ schedule_date if not provided
		valid_till = quotation_data.get("valid_till")
		if not valid_till and quotation_data.get("rfq_name"):
			# Fetch schedule_date from RFQ
			rfq_schedule_date = frappe.db.get_value(
				"Request for Quotation",
				quotation_data.get("rfq_name"),
				"schedule_date"
			)
			if rfq_schedule_date:
				valid_till = rfq_schedule_date
		
		# Fallback to today if still not set
		if not valid_till:
			valid_till = nowdate()
		
		# Create Supplier Quotation document
		sq_doc = frappe.get_doc({
			"doctype": "Supplier Quotation",
			"supplier": quotation_data.get("supplier"),
			"company": quotation_data.get("company"),
			"currency": currency,
			"conversion_rate": 1.0,
			"buying_price_list": buying_price_list,
			"transaction_date": nowdate(),
			"valid_till": valid_till,
			"terms": quotation_data.get("terms", ""),
		})
		
		# Add items
		for item_data in quotation_data.get("items", []):
			if item_data.get("qty", 0) > 0:
				sq_doc.append("items", {
					"item_code": item_data.get("item_code"),
					"item_name": item_data.get("item_name"),
					"description": item_data.get("description", ""),
					"qty": item_data.get("qty"),
					"rate": item_data.get("rate"),
					"uom": item_data.get("uom"),
					"conversion_factor": item_data.get("conversion_factor", 1),
					"stock_qty": item_data.get("stock_qty", item_data.get("qty") * item_data.get("conversion_factor", 1)),
					"warehouse": item_data.get("warehouse", ""),
					"material_request": item_data.get("material_request", ""),
					"material_request_item": item_data.get("material_request_item", ""),
					"request_for_quotation_item": item_data.get("name"),
					"request_for_quotation": item_data.get("parent"),
					"supplier_part_no": frappe.db.get_value(
						"Item Supplier",
						{"parent": item_data.get("item_code"), "supplier": quotation_data.get("supplier")},
						"supplier_part_no"
					) or "",
				})
		
		# Add technical bid documents to child table
		for doc in quotation_data.get("technical_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("technical_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
		# Add commercial bid documents to child table
		for doc in quotation_data.get("commercial_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("commercial_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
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
		
		# Validate user has supplier access
		customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
		if not suppliers or quotation_data.get("supplier") not in suppliers:
			frappe.throw(_("You don't have permission to create quotations for this supplier"), frappe.PermissionError)
		
		rfq_name = quotation_data.get("rfq_name")
		supplier = quotation_data.get("supplier")
		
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
			sq_doc.currency = quotation_data.get("currency") or sq_doc.currency
			sq_doc.items = []  # Clear existing items to re-add
			sq_doc.technical_bid_docs = []  # Clear existing docs
			sq_doc.commercial_bid_docs = []  # Clear existing docs
			
			# Add/update items
			for item_data in quotation_data.get("items", []):
				# For drafts, include all items even if rate is 0
				sq_doc.append("items", {
					"item_code": item_data.get("item_code"),
					"item_name": item_data.get("item_name"),
					"description": item_data.get("description", ""),
					"qty": item_data.get("qty"),
					"rate": item_data.get("rate"),
					"uom": item_data.get("uom"),
					"conversion_factor": item_data.get("conversion_factor", 1),
					"stock_qty": item_data.get("stock_qty", item_data.get("qty") * item_data.get("conversion_factor", 1)),
					"warehouse": item_data.get("warehouse", ""),
					"material_request": item_data.get("material_request", ""),
					"material_request_item": item_data.get("material_request_item", ""),
					"request_for_quotation_item": item_data.get("name"),
					"request_for_quotation": rfq_name,
					"supplier_part_no": frappe.db.get_value(
						"Item Supplier",
						{"parent": item_data.get("item_code"), "supplier": supplier},
						"supplier_part_no"
					) or "",
				})
			
			# Add technical bid documents to child table
			for doc in quotation_data.get("technical_bid_docs", []):
				if doc and isinstance(doc, dict):
					sq_doc.append("technical_bid_docs", {
						"document_name": doc.get("name"),
						"file_url": doc.get("url"),
						"file_size": doc.get("size"),
						"uploaded_on": get_datetime()
					})
			
			# Add commercial bid documents to child table
			for doc in quotation_data.get("commercial_bid_docs", []):
				if doc and isinstance(doc, dict):
					sq_doc.append("commercial_bid_docs", {
						"document_name": doc.get("name"),
						"file_url": doc.get("url"),
						"file_size": doc.get("size"),
						"uploaded_on": get_datetime()
					})
			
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
		currency = quotation_data.get("currency") or get_party_account_currency(
			"Supplier", supplier, quotation_data.get("company")
		)
		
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
			"conversion_rate": 1.0,
			"buying_price_list": buying_price_list,
			"transaction_date": nowdate(),
			"terms": quotation_data.get("terms", ""),
		})
		
		# Add items
		for item_data in quotation_data.get("items", []):
			# For drafts, include all items even if rate is 0
			sq_doc.append("items", {
				"item_code": item_data.get("item_code"),
				"item_name": item_data.get("item_name"),
				"description": item_data.get("description", ""),
				"qty": item_data.get("qty"),
				"rate": item_data.get("rate"),
				"uom": item_data.get("uom"),
				"conversion_factor": item_data.get("conversion_factor", 1),
				"stock_qty": item_data.get("stock_qty", item_data.get("qty") * item_data.get("conversion_factor", 1)),
				"warehouse": item_data.get("warehouse", ""),
				"material_request": item_data.get("material_request", ""),
				"material_request_item": item_data.get("material_request_item", ""),
				"request_for_quotation_item": item_data.get("name"),
				"request_for_quotation": rfq_name,
				"supplier_part_no": frappe.db.get_value(
					"Item Supplier",
					{"parent": item_data.get("item_code"), "supplier": supplier},
					"supplier_part_no"
				) or "",
			})
		
		# Add technical bid documents to child table
		for doc in quotation_data.get("technical_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("technical_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
		# Add commercial bid documents to child table
		for doc in quotation_data.get("commercial_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("commercial_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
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
		
		# Validate user has supplier access
		customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
		if not suppliers or sq_doc.supplier not in suppliers:
			frappe.throw(_("You don't have permission to update this quotation"), frappe.PermissionError)
		
		# Check if it's a draft
		if sq_doc.docstatus != 0:
			frappe.throw(_("Only draft quotations can be updated"), frappe.PermissionError)
		
		# Update terms
		if "terms" in quotation_data:
			sq_doc.terms = quotation_data.get("terms", "")
		
		# Update currency if provided
		if "currency" in quotation_data:
			sq_doc.currency = quotation_data.get("currency")
		
		# Clear existing items and docs and add new ones
		sq_doc.items = []
		sq_doc.technical_bid_docs = []
		sq_doc.commercial_bid_docs = []
		
		for item_data in quotation_data.get("items", []):
			# For drafts, include all items even if rate is 0
			sq_doc.append("items", {
				"item_code": item_data.get("item_code"),
				"item_name": item_data.get("item_name"),
				"description": item_data.get("description", ""),
				"qty": item_data.get("qty"),
				"rate": item_data.get("rate"),
				"uom": item_data.get("uom"),
				"conversion_factor": item_data.get("conversion_factor", 1),
				"stock_qty": item_data.get("stock_qty", item_data.get("qty") * item_data.get("conversion_factor", 1)),
				"warehouse": item_data.get("warehouse", ""),
				"material_request": item_data.get("material_request", ""),
				"material_request_item": item_data.get("material_request_item", ""),
				"request_for_quotation_item": item_data.get("name"),
				"request_for_quotation": quotation_data.get("rfq_name") or item_data.get("parent"),
				"supplier_part_no": frappe.db.get_value(
					"Item Supplier",
					{"parent": item_data.get("item_code"), "supplier": sq_doc.supplier},
					"supplier_part_no"
				) or "",
			})
		
		# Add technical bid documents to child table
		for doc in quotation_data.get("technical_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("technical_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
		# Add commercial bid documents to child table
		for doc in quotation_data.get("commercial_bid_docs", []):
			if doc and isinstance(doc, dict):
				sq_doc.append("commercial_bid_docs", {
					"document_name": doc.get("name"),
					"file_url": doc.get("url"),
					"file_size": doc.get("size"),
					"uploaded_on": get_datetime()
				})
		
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
		
		# Validate user has supplier access
		customers, suppliers = get_customers_suppliers("Request for Quotation Supplier", frappe.session.user)
		if not suppliers or sq_doc.supplier not in suppliers:
			frappe.throw(_("You don't have permission to submit this quotation"), frappe.PermissionError)
		
		# Check if it's a draft
		if sq_doc.docstatus != 0:
			frappe.throw(_("Only draft quotations can be submitted"), frappe.PermissionError)
		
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
		customers, suppliers = get_customers_suppliers("Supplier Quotation", frappe.session.user)
		if not suppliers:
			return []
		
		supplier = suppliers[0]
		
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
	"""
	Allow a user with the 'Bid Unsealer' role to unseal an RFQ.
	This records the user who unsealed the RFQ in a child table.
	"""
	if "Vendor Bid Unsealer" not in frappe.get_roles():
		frappe.throw(_("You don't have permission to unseal RFQs"), frappe.PermissionError)

	rfq = frappe.get_doc("Request for Quotation", rfq_name)
	user = frappe.session.user

	# Check if log exists
	if frappe.db.exists("Vendor RFQ Unseal", {"rfq": rfq_name, "user": user}):
		return {"message": _("You have already unsealed this RFQ.")}

	# Create Unseal Log
	log = frappe.get_doc({
		"doctype": "Vendor RFQ Unseal",
		"rfq": rfq_name,
		"user": user,
		"unsealed_on": frappe.utils.now_datetime()
	})
	log.insert(ignore_permissions=True)

	# Count total unseals
	count = frappe.db.count("Vendor RFQ Unseal", {"rfq": rfq_name})
	
	# Get required count directly from DB to ensure accuracy
	total_required = cint(frappe.db.get_value("Request for Quotation", rfq_name, "total_unsealers"))
	if total_required < 1:
		total_required = 1
	
	# Update RFQ directly (works on submitted docs)
	frappe.db.set_value("Request for Quotation", rfq_name, "unseal_count", count)
	
	is_fully_unsealed = False
	if count >= total_required:
		frappe.db.set_value("Request for Quotation", rfq_name, {
			"unsealed": 1, 
			"status": "Opened",
			"workflow_state": "Technical Opened"
		})
		is_fully_unsealed = True

		# Update linked Supplier Quotations to 'Technical Opened'
		linked_quotations = frappe.db.sql("""
			SELECT DISTINCT sq.name
			FROM `tabSupplier Quotation` sq
			JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
			WHERE sqi.request_for_quotation = %s
			AND sq.docstatus = 1
			AND (sq.workflow_state = 'Sealed' OR sq.workflow_state IS NULL)
		""", (rfq_name,), as_dict=1)

		for qt in linked_quotations:
			frappe.db.set_value("Supplier Quotation", qt.name, "workflow_state", "Technical Opened")
			
			# Log the action
			frappe.get_doc({
				"doctype": "Comment",
				"comment_type": "Info",
				"reference_doctype": "Supplier Quotation",
				"reference_name": qt.name,
				"content": _("Workflow state changed to Technical Opened because RFQ was fully unsealed."),
				"comment_email": user,
				"comment_by": user
			}).insert(ignore_permissions=True)
	
	# Explicit commit to ensure updates are persisted immediately
	frappe.db.commit()

	msg = _("RFQ {0} has been unsealed by you ({1}/{2}).").format(rfq.name, count, total_required)
	if is_fully_unsealed:
		msg += "<br>" + _("The RFQ is now fully unsealed and quotations are opened.")

	return {"message": msg}

@frappe.whitelist()
def open_commercial_bid(rfq_name):
	"""
	Transition the RFQ and linked quotations from Technical Opened to Commercial Opened.
	"""
	# Check permissions (Committee or System Manager)
	if "Vendor Bid Opening Committee" not in frappe.get_roles() and "System Manager" not in frappe.get_roles():
		frappe.throw(_("Only the Bid Opening Committee can open commercial bids"), frappe.PermissionError)

	# Update RFQ state
	frappe.db.set_value("Request for Quotation", rfq_name, "workflow_state", "Commercial Opened")

	user = frappe.session.user

	# Update linked Supplier Quotations to 'Commercial Opened'
	linked_quotations = frappe.db.sql("""
		SELECT DISTINCT sq.name
		FROM `tabSupplier Quotation` sq
		JOIN `tabSupplier Quotation Item` sqi ON sq.name = sqi.parent
		WHERE sqi.request_for_quotation = %s
		AND sq.docstatus = 1
		AND sq.workflow_state = 'Technical Opened'
	""", (rfq_name,), as_dict=1)

	for qt in linked_quotations:
		frappe.db.set_value("Supplier Quotation", qt.name, "workflow_state", "Commercial Opened")
		
		# Log the action
		frappe.get_doc({
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Supplier Quotation",
			"reference_name": qt.name,
			"content": _("Workflow state changed to Commercial Opened."),
			"comment_email": user,
			"comment_by": user
		}).insert(ignore_permissions=True)
	
	frappe.db.commit()
	
	return {"message": _("Commercial Bids have been opened successfully.")}
