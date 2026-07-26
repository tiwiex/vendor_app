from collections import defaultdict

import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc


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
	return target_doc


def _set_remaining_qty(source, target, remaining_by_item):
	target.qty = remaining_by_item.get(source.name, source.qty)


def _get_active_rfq_qty_by_mr_item(exclude_rfq=None):
	conditions = [
		"rqi.material_request_item is not null",
		"rqi.material_request_item != ''",
		"rfq.docstatus < 2",
		"coalesce(rfq.status, '') != 'Cancelled'",
	]
	values = {}
	if exclude_rfq:
		conditions.append("rfq.name != %(exclude_rfq)s")
		values["exclude_rfq"] = exclude_rfq

	rows = frappe.db.sql(
		f"""
		SELECT rqi.material_request_item, sum(coalesce(rqi.qty, 0)) as qty
		FROM `tabRequest for Quotation Item` rqi
		INNER JOIN `tabRequest for Quotation` rfq ON rfq.name = rqi.parent
		WHERE {" AND ".join(conditions)}
		GROUP BY rqi.material_request_item
		""",
		values,
		as_dict=True,
	)
	return {row.material_request_item: row.qty or 0 for row in rows}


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
