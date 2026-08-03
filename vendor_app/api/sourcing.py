import json
from collections import defaultdict

import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc


RFQ_SOURCE_ITEMS_FIELD = "source_requisition_items"


@frappe.whitelist()
def make_request_for_quotation(source_name, target_doc=None):
	"""Create an RFQ from a Material Request without duplicating active RFQ lines."""
	used_qty = _get_active_rfq_qty_by_mr_item(exclude_rfq=_target_rfq_name(target_doc))

	def remaining_qty(row):
		return max((row.qty or 0) - used_qty.get(row.name, 0), 0)

	def include_item(row):
		return remaining_qty(row) > 0

	def update_item(source, target, source_parent):
		target.qty = remaining_qty(source)

	doclist = get_mapped_doc(
		"Material Request",
		source_name,
		{
			"Material Request": {
				"doctype": "Request for Quotation",
				"validation": {"docstatus": ["=", 1], "material_request_type": ["=", "Purchase"]},
			},
			"Material Request Item": {
				"doctype": "Request for Quotation Item",
				"field_map": [
					["name", "material_request_item"],
					["parent", "material_request"],
					["project", "project_name"],
				],
				"condition": include_item,
				"postprocess": update_item,
			},
		},
		target_doc,
	)
	_notify_if_items_were_skipped(source_name, used_qty)
	consolidate_rfq_items(doclist)
	return doclist


@frappe.whitelist()
def get_item_from_material_requests_based_on_supplier(source_name, target_doc=None):
	"""Get supplier-linked MR items, excluding quantities already covered by active RFQs."""
	used_qty = _get_active_rfq_qty_by_mr_item(exclude_rfq=_target_rfq_name(target_doc))
	mr_items_list = frappe.db.sql(
		"""
		SELECT
			mr.name,
			mr_item.name as material_request_item,
			mr_item.item_code,
			mr_item.qty
		FROM
			`tabItem` as item,
			`tabItem Supplier` as item_supp,
			`tabMaterial Request Item` as mr_item,
			`tabMaterial Request`  as mr
		WHERE item_supp.supplier = %(supplier)s
			AND item.name = item_supp.parent
			AND mr_item.parent = mr.name
			AND mr_item.item_code = item.name
			AND mr.status != "Stopped"
			AND mr.material_request_type = "Purchase"
			AND mr.docstatus = 1
			AND mr.per_ordered < 99.99
		""",
		{"supplier": source_name},
		as_dict=1,
	)

	material_requests = defaultdict(list)
	remaining_by_item = {}
	for row in mr_items_list:
		remaining = max((row.qty or 0) - used_qty.get(row.material_request_item, 0), 0)
		if remaining <= 0:
			continue
		material_requests[row.name].append(row.material_request_item)
		remaining_by_item[row.material_request_item] = remaining

	for mr, items in material_requests.items():
		target_doc = get_mapped_doc(
			"Material Request",
			mr,
			{
				"Material Request": {
					"doctype": "Request for Quotation",
					"validation": {
						"docstatus": ["=", 1],
						"material_request_type": ["=", "Purchase"],
					},
				},
				"Material Request Item": {
					"doctype": "Request for Quotation Item",
					"condition": lambda row: row.name in items,
					"field_map": [
						["name", "material_request_item"],
						["parent", "material_request"],
						["uom", "uom"],
					],
					"postprocess": lambda source, target, source_parent: _set_remaining_qty(
						source, target, remaining_by_item
					),
				},
			},
			target_doc,
		)

	_notify_if_supplier_items_were_skipped(source_name, mr_items_list, used_qty)
	consolidate_rfq_items(target_doc)
	return target_doc


def _set_remaining_qty(source, target, remaining_by_item):
	target.qty = remaining_by_item.get(source.name, source.qty)


def consolidate_rfq_items(rfq):
	if not rfq or not rfq.get("items"):
		return rfq

	grouped = []
	groups = {}
	for row in rfq.get("items"):
		key = _rfq_item_merge_key(row)
		if key not in groups:
			groups[key] = row
			grouped.append(row)
			_set_rfq_source_items(row, _rfq_source_items(row))
			continue

		target = groups[key]
		target.qty = (target.qty or 0) + (row.qty or 0)
		target.stock_qty = (target.stock_qty or 0) + (row.stock_qty or 0)
		target.schedule_date = _earliest_date(target.get("schedule_date"), row.get("schedule_date"))
		_set_rfq_source_items(target, _rfq_source_items(target) + _rfq_source_items(row))

	rfq.set("items", grouped)
	for idx, row in enumerate(rfq.get("items"), start=1):
		row.idx = idx
	return rfq


def get_rfq_qty_by_mr_item(material_request_items, docstatus=None, exclude_rfq=None):
	material_request_items = [item for item in material_request_items if item]
	if not material_request_items:
		return {}

	conditions = [
		"rfq.docstatus < 2",
		"coalesce(rfq.status, '') != 'Cancelled'",
	]
	values = {"items": tuple(material_request_items)}
	if docstatus is not None:
		conditions.append("rfq.docstatus = %(docstatus)s")
		values["docstatus"] = int(docstatus)
	if exclude_rfq:
		conditions.append("rfq.name != %(exclude_rfq)s")
		values["exclude_rfq"] = exclude_rfq

	source_select = ""
	source_filter = "rqi.material_request_item in %(items)s"
	if frappe.db.has_column("Request for Quotation Item", RFQ_SOURCE_ITEMS_FIELD):
		source_select = f", rqi.{RFQ_SOURCE_ITEMS_FIELD} as source_requisition_items"
		source_filter = f"(rqi.material_request_item in %(items)s OR coalesce(rqi.{RFQ_SOURCE_ITEMS_FIELD}, '') != '')"

	rows = frappe.db.sql(
		f"""
		SELECT rqi.material_request_item, coalesce(rqi.qty, 0) as qty{source_select}
		FROM `tabRequest for Quotation Item` rqi
		INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = rqi.parent
		WHERE {" AND ".join(conditions)}
			AND {source_filter}
		""",
		values,
		as_dict=True,
	)

	selected = set(material_request_items)
	totals = defaultdict(float)
	for row in rows:
		sources = _parse_rfq_source_items(row.get("source_requisition_items"))
		if sources:
			for source in sources:
				mr_item = source.get("material_request_item")
				if mr_item in selected:
					totals[mr_item] += float(source.get("qty") or 0)
		elif row.material_request_item in selected:
			totals[row.material_request_item] += float(row.qty or 0)
	return dict(totals)


def _rfq_item_merge_key(row):
	return tuple(row.get(field) or "" for field in (
		"item_code",
		"item_name",
		"description",
		"uom",
		"stock_uom",
		"conversion_factor",
		"warehouse",
		"project_name",
	))


def _rfq_source_items(row):
	existing = _parse_rfq_source_items(row.get(RFQ_SOURCE_ITEMS_FIELD))
	if existing:
		return existing
	if not row.get("material_request_item"):
		return []
	return [{
		"material_request": row.get("material_request"),
		"material_request_item": row.get("material_request_item"),
		"qty": row.get("qty") or 0,
		"stock_qty": row.get("stock_qty") or 0,
		"uom": row.get("uom"),
	}]


def _set_rfq_source_items(row, sources):
	if not sources:
		return
	if not row.get("material_request") and sources[0].get("material_request"):
		row.material_request = sources[0].get("material_request")
	if not row.get("material_request_item") and sources[0].get("material_request_item"):
		row.material_request_item = sources[0].get("material_request_item")
	if frappe.get_meta("Request for Quotation Item").has_field(RFQ_SOURCE_ITEMS_FIELD):
		row.set(RFQ_SOURCE_ITEMS_FIELD, json.dumps(sources, default=str))


def _parse_rfq_source_items(value):
	if not value:
		return []
	if isinstance(value, list):
		return value
	try:
		parsed = json.loads(value)
	except (TypeError, ValueError):
		return []
	return parsed if isinstance(parsed, list) else []


def _earliest_date(first, second):
	if not first:
		return second
	if not second:
		return first
	return first if first <= second else second


def _get_active_rfq_qty_by_mr_item(exclude_rfq=None):
	conditions = [
		"rfq.docstatus < 2",
		"coalesce(rfq.status, '') != 'Cancelled'",
	]
	values = {}
	if exclude_rfq:
		conditions.append("rfq.name != %(exclude_rfq)s")
		values["exclude_rfq"] = exclude_rfq

	source_select = ""
	if frappe.db.has_column("Request for Quotation Item", RFQ_SOURCE_ITEMS_FIELD):
		source_select = f", rqi.{RFQ_SOURCE_ITEMS_FIELD} as source_requisition_items"

	rows = frappe.db.sql(
		f"""
		SELECT rqi.material_request_item, coalesce(rqi.qty, 0) as qty{source_select}
		FROM `tabRequest for Quotation Item` rqi
		INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = rqi.parent
		WHERE {" AND ".join(conditions)}
			AND (
				coalesce(rqi.material_request_item, '') != ''
				{"OR coalesce(rqi." + RFQ_SOURCE_ITEMS_FIELD + ", '') != ''" if source_select else ""}
			)
		""",
		values,
		as_dict=True,
	)

	totals = defaultdict(float)
	for row in rows:
		sources = _parse_rfq_source_items(row.get("source_requisition_items"))
		if sources:
			for source in sources:
				if source.get("material_request_item"):
					totals[source.get("material_request_item")] += float(source.get("qty") or 0)
		elif row.material_request_item:
			totals[row.material_request_item] += float(row.qty or 0)
	return dict(totals)


def _target_rfq_name(target_doc):
	if not target_doc:
		return None
	if isinstance(target_doc, str):
		try:
			target_doc = frappe.parse_json(target_doc)
		except Exception:
			return None
	return target_doc.get("name") if hasattr(target_doc, "get") else None


def _notify_if_items_were_skipped(material_request, used_qty):
	skipped = frappe.get_all(
		"Material Request Item",
		filters={"parent": material_request, "name": ["in", list(used_qty.keys())]},
		fields=["item_code", "qty", "name"],
	)
	fully_skipped = [row.item_code for row in skipped if used_qty.get(row.name, 0) >= (row.qty or 0)]
	if fully_skipped:
		frappe.msgprint(
			_("Some Material Request items were skipped because they are already included in active RFQs: {0}").format(
				", ".join(fully_skipped)
			),
			indicator="orange",
		)


def _notify_if_supplier_items_were_skipped(supplier, mr_items_list, used_qty):
	fully_skipped = [
		row.item_code
		for row in mr_items_list
		if used_qty.get(row.material_request_item, 0) >= (row.qty or 0)
	]
	if fully_skipped:
		frappe.msgprint(
			_("Some items for supplier {0} were skipped because they are already included in active RFQs: {1}").format(
				supplier, ", ".join(sorted(set(fully_skipped)))
			),
			indicator="orange",
		)
