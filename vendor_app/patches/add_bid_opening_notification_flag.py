import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field


def execute():
    fieldname = "bid_opening_notification_sent"
    custom_field = f"Request for Quotation-{fieldname}"
    field = {
        "fieldname": fieldname,
        "label": "Bid Opening Notification Sent",
        "fieldtype": "Check",
        "insert_after": "closing_time",
        "default": "0",
        "hidden": 1,
        "no_copy": 1,
        "print_hide": 1,
    }

    if frappe.db.exists("Custom Field", custom_field):
        frappe.db.set_value("Custom Field", custom_field, field)
    else:
        create_custom_field("Request for Quotation", field, ignore_validate=True)

    frappe.clear_cache(doctype="Request for Quotation")
