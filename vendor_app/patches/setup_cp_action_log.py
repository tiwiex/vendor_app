import frappe

from vendor_app.utils.cp_action_log import backfill_requisition_action_logs


ACTION_LOG_PERMISSION = {
	"view_key": "action-log",
	"label": "Action Log",
	"allowed_roles": "C&P Admin, Purchase Manager, System Manager",
}


def execute():
	ensure_console_permission()
	backfill_requisition_action_logs()
	frappe.clear_cache()


def ensure_console_permission():
	if not frappe.db.exists("DocType", "Vendor Settings"):
		return
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "console_permissions"):
		return
	for row in settings.console_permissions or []:
		if row.view_key == "action-log":
			row.label = ACTION_LOG_PERMISSION["label"]
			row.allowed_roles = ACTION_LOG_PERMISSION["allowed_roles"]
			settings.save(ignore_permissions=True)
			return
	settings.append("console_permissions", ACTION_LOG_PERMISSION)
	settings.save(ignore_permissions=True)
