import frappe


def execute():
    if not frappe.db.exists("Role", "Vendor User Switcher"):
        role = frappe.new_doc("Role")
        role.role_name = "Vendor User Switcher"
        role.desk_access = 1
        role.is_custom = 1
        role.insert(ignore_permissions=True)
