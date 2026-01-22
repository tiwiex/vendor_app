import frappe

def execute():
    old_roles = [
        "Bid Opening Committee",
        "C&P Officer",
        "Evaluator",
        "Bid Unsealer"
    ]
    for role_name in old_roles:
        if frappe.db.exists("Role", role_name):
            frappe.delete_doc("Role", role_name, ignore_permissions=True, force=True)
