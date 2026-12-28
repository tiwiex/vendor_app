import frappe


CP_ADMIN = "C&P Admin"
CP_REQUISITION = "C&P Requisition"
CP_APPROVER = "C&P Approver"
CP_OFFICER = "C&P Officer"
CP_EVALUATOR = "C&P Evaluator"
CP_COMMITTEE = "C&P Committee"
CP_UNSEALER = "C&P Unsealer"
CP_SWITCHER = "C&P Switcher"
CP_REGISTRATION_APPROVER = "C&P Registration Approver"

CP_ROLE_FIELDS = {
	CP_ADMIN: "cp_admin",
	CP_REQUISITION: "cp_requisition",
	CP_APPROVER: "cp_approver",
	CP_OFFICER: "cp_officer",
	CP_EVALUATOR: "evaluator",
	CP_COMMITTEE: "bid_opening_committee",
	CP_UNSEALER: "bid_unsealer",
	CP_SWITCHER: "user_switcher",
	CP_REGISTRATION_APPROVER: "registration_approver",
}

LEGACY_ROLE_ALIASES = {
	CP_OFFICER: "Vendor C&P Officer",
	CP_EVALUATOR: "Vendor Evaluator",
	CP_COMMITTEE: "Vendor Bid Opening Committee",
	CP_UNSEALER: "Vendor Bid Unsealer",
	CP_SWITCHER: "Vendor User Switcher",
	CP_APPROVER: "Requisition Approver",
	CP_REGISTRATION_APPROVER: "Vendor Registration Approver",
}

FULL_REQUISITION_ROLES = {
	"System Manager",
	"Purchase Manager",
	CP_ADMIN,
	CP_OFFICER,
	CP_APPROVER,
	"Vendor C&P Officer",
	"Requisition Approver",
}

DEPARTMENT_REQUISITION_ROLES = {
	CP_REQUISITION,
}


def roles_with_aliases(*roles):
	expanded = set()
	for role in roles:
		expanded.add(role)
		legacy = LEGACY_ROLE_ALIASES.get(role)
		if legacy:
			expanded.add(legacy)
	return expanded


def user_roles(user=None):
	return set(frappe.get_roles(user or frappe.session.user))


def has_any_role(roles, user=None):
	return bool(roles_with_aliases(*roles).intersection(user_roles(user)))


def has_full_requisition_access(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(FULL_REQUISITION_ROLES.intersection(user_roles(user)))


def has_department_requisition_access(user=None):
	return bool(DEPARTMENT_REQUISITION_ROLES.intersection(user_roles(user)))
