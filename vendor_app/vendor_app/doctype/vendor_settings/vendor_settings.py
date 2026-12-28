# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint
from frappe.utils.password import update_password

from vendor_app.utils.cp_roles import CP_ROLE_FIELDS, LEGACY_ROLE_ALIASES


VENDOR_USER_ROLE_FIELDS = CP_ROLE_FIELDS

TEST_CONSOLE_USERS = [
	{
		"email": "vendor.cp@ingentia.test",
		"first_name": "Vendor",
		"last_name": "CP Officer",
		"roles": ["C&P Admin", "C&P Officer", "Vendor C&P Officer", "Purchase User"],
	},
	{
		"email": "vendor.approver@ingentia.test",
		"first_name": "Vendor",
		"last_name": "Requisition Approver",
		"roles": ["C&P Approver", "Requisition Approver", "Purchase User"],
	},
	{
		"email": "vendor.committee1@ingentia.test",
		"first_name": "Vendor",
		"last_name": "Committee One",
		"roles": ["C&P Committee", "Vendor Bid Opening Committee"],
	},
	{
		"email": "vendor.committee2@ingentia.test",
		"first_name": "Vendor",
		"last_name": "Committee Two",
		"roles": ["C&P Committee", "Vendor Bid Opening Committee"],
	},
	{
		"email": "vendor.evaluator@ingentia.test",
		"first_name": "Vendor",
		"last_name": "Evaluator",
		"roles": ["C&P Evaluator", "Vendor Evaluator"],
	},
	{
		"email": "vendor.unsealer@ingentia.test",
		"first_name": "Vendor",
		"last_name": "Unsealer",
		"roles": ["C&P Unsealer", "Vendor Bid Unsealer"],
	},
	{
		"email": "vendor.switcher@ingentia.test",
		"first_name": "Vendor",
		"last_name": "User Switcher",
		"roles": ["C&P Officer", "C&P Switcher", "Vendor C&P Officer", "Vendor User Switcher", "Purchase User"],
	},
]

TEST_SUPPLIERS = [
	{
		"supplier_name": "Vendor Test Supplier A",
		"email": "supplier.a@ingentia.test",
		"first_name": "Supplier",
		"last_name": "Test A",
	},
	{
		"supplier_name": "Vendor Test Supplier B",
		"email": "supplier.b@ingentia.test",
		"first_name": "Supplier",
		"last_name": "Test B",
	},
]


class VendorSettings(Document):
	def on_update(self):
		self._apply_user_role_access()

	def _apply_user_role_access(self):
		if not self._table_exists("Vendor User Role Access"):
			return
		for row in self.user_role_access or []:
			if not row.user or not frappe.db.exists("User", row.user):
				continue
			for role, fieldname in VENDOR_USER_ROLE_FIELDS.items():
				should_have = bool(row.get(fieldname))
				_set_user_role(row.user, role, should_have)
				legacy_role = LEGACY_ROLE_ALIASES.get(role)
				if legacy_role:
					_set_user_role(row.user, legacy_role, should_have)
			frappe.clear_cache(user=row.user)

	def _table_exists(self, doctype_name):
		try:
			return bool(frappe.db.table_exists(doctype_name))
		except Exception:
			return False


@frappe.whitelist()
def setup_vendor_access_control():
	_require_settings_manager()
	from vendor_app.patches.setup_vendor_permission_manager import execute
	from vendor_app.patches.setup_cp_roles_and_department_requisitions import execute as setup_cp_roles

	execute()
	setup_cp_roles()
	return {"status": "success", "message": "Vendor access control setup complete."}


@frappe.whitelist()
def sync_vendor_console_users(add_only=1):
	_require_settings_manager()
	settings = frappe.get_single("Vendor Settings")
	if not hasattr(settings, "user_role_access"):
		return {"added": 0}
	access_roles = _get_console_access_roles(settings)
	existing = {row.user: row for row in (settings.user_role_access or []) if row.user}
	users = frappe.db.sql(
		"""
		SELECT DISTINCT hr.parent AS user
		FROM `tabHas Role` hr
		JOIN `tabUser` u ON u.name = hr.parent
		WHERE hr.role IN %(roles)s
		  AND u.enabled = 1
		  AND u.user_type = 'System User'
		ORDER BY u.full_name, u.name
		""",
		{"roles": tuple(access_roles)},
		as_dict=True,
	)
	added = 0
	changed = 0
	seen = set()
	for item in users:
		user = item.user
		seen.add(user)
		row = existing.get(user)
		if not row:
			row = settings.append("user_role_access", {"user": user})
			added += 1
			changed += 1
		roles = {r.role for r in frappe.get_all("Has Role", filters={"parent": user}, fields=["role"])}
		matched_roles = ", ".join(sorted(access_roles.intersection(roles)))
		if hasattr(row, "access_roles") and (row.access_roles or "") != matched_roles:
			row.access_roles = matched_roles
			changed += 1
		for role, fieldname in VENDOR_USER_ROLE_FIELDS.items():
			legacy_role = LEGACY_ROLE_ALIASES.get(role)
			value = 1 if role in roles or (legacy_role and legacy_role in roles) else 0
			if cint(row.get(fieldname)) != value:
				row.set(fieldname, value)
				changed += 1
	if not int(add_only or 0):
		kept = [row for row in (settings.user_role_access or []) if row.user in seen]
		if len(kept) != len(settings.user_role_access or []):
			settings.set("user_role_access", kept)
			changed += 1
	if changed:
		settings.flags.ignore_version = True
		settings.save(ignore_permissions=True)
		frappe.db.commit()
	return {"added": added, "changed": changed, "roles": sorted(access_roles)}


@frappe.whitelist()
def get_vendor_access_summary():
	_require_settings_manager()
	settings = frappe.get_single("Vendor Settings")
	roles = sorted(VENDOR_USER_ROLE_FIELDS)
	users = []
	for row in settings.get("user_role_access") or []:
		if not row.user:
			continue
		user_roles = [role for role, fieldname in VENDOR_USER_ROLE_FIELDS.items() if row.get(fieldname)]
		users.append({
			"user": row.user,
			"full_name": row.full_name or frappe.db.get_value("User", row.user, "full_name") or row.user,
			"email": frappe.db.get_value("User", row.user, "email") or row.user,
			"roles": user_roles,
			"console_views": _console_views_for_roles(settings, set(user_roles) | set(frappe.get_roles(row.user))),
		})
	portal = get_supplier_portal_access()
	return {
		"roles": roles,
		"users": users,
		"portal": portal,
		"test_users": _test_user_status(),
	}


@frappe.whitelist()
def get_supplier_portal_access(search=None, limit=50):
	_require_settings_manager()
	limit = min(cint(limit) or 50, 200)
	filters = ""
	values = {"limit": limit}
	if search:
		filters = "AND (s.name LIKE %(search)s OR s.supplier_name LIKE %(search)s OR IFNULL(s.email_id, '') LIKE %(search)s)"
		values["search"] = f"%{search}%"
	rows = frappe.db.sql(
		f"""
		SELECT
			s.name AS supplier,
			s.supplier_name,
			s.email_id,
			GROUP_CONCAT(pu.user ORDER BY pu.user SEPARATOR ', ') AS portal_users
		FROM `tabSupplier` s
		LEFT JOIN `tabPortal User` pu
			ON pu.parent = s.name AND pu.parenttype = 'Supplier'
		WHERE IFNULL(s.disabled, 0) = 0
		  {filters}
		GROUP BY s.name, s.supplier_name, s.email_id
		ORDER BY s.modified DESC
		LIMIT %(limit)s
		""",
		values,
		as_dict=True,
	)
	counts = frappe.db.sql(
		"""
		SELECT
			COUNT(*) AS suppliers,
			SUM(CASE WHEN portal.user_count > 0 THEN 1 ELSE 0 END) AS with_portal,
			SUM(CASE WHEN IFNULL(portal.user_count, 0) = 0 THEN 1 ELSE 0 END) AS without_portal
		FROM `tabSupplier` s
		LEFT JOIN (
			SELECT parent, COUNT(*) AS user_count
			FROM `tabPortal User`
			WHERE parenttype = 'Supplier'
			GROUP BY parent
		) portal ON portal.parent = s.name
		WHERE IFNULL(s.disabled, 0) = 0
		""",
		as_dict=True,
	)[0]
	return {
		"suppliers": cint(counts.suppliers),
		"with_portal": cint(counts.with_portal),
		"without_portal": cint(counts.without_portal),
		"rows": rows,
	}


@frappe.whitelist()
def create_portal_users_from_supplier_emails():
	_require_settings_manager()
	from vendor_app.patches.create_supplier_portal_users_from_supplier_email import create_supplier_portal_users

	return create_supplier_portal_users(dry_run=False, commit=True)


@frappe.whitelist()
def restore_vendor_test_users(password=None):
	_require_settings_manager()
	password = (password or "").strip()
	if len(password) < 8:
		frappe.throw(_("Enter a test password of at least 8 characters."))

	from vendor_app.patches.setup_vendor_permission_manager import execute
	from vendor_app.patches.setup_cp_roles_and_department_requisitions import execute as setup_cp_roles

	execute()
	setup_cp_roles()
	created = []
	updated = []
	for spec in TEST_CONSOLE_USERS:
		status = _ensure_console_test_user(spec, password)
		(created if status == "created" else updated).append(spec["email"])
	for spec in TEST_SUPPLIERS:
		status = _ensure_supplier_test_user(spec, password)
		(created if status == "created" else updated).append(spec["email"])

	settings = frappe.get_single("Vendor Settings")
	settings.enable_console_user_switching = 1
	settings.flags.ignore_permissions = True
	settings.save(ignore_permissions=True)
	sync_vendor_console_users(add_only=1)
	frappe.db.commit()
	return {
		"created": created,
		"updated": updated,
		"console_users": [row["email"] for row in TEST_CONSOLE_USERS],
		"supplier_users": [row["email"] for row in TEST_SUPPLIERS],
		"message": _("Vendor test users are ready."),
	}


def _ensure_console_test_user(spec, password):
	email = spec["email"]
	created = False
	if frappe.db.exists("User", email):
		user_doc = frappe.get_doc("User", email)
		if user_doc.user_type != "System User":
			frappe.throw(_("User {0} already exists and is not a System User.").format(email))
		user_doc.enabled = 1
		user_doc.first_name = spec["first_name"]
		user_doc.last_name = spec["last_name"]
	else:
		user_doc = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": spec["first_name"],
			"last_name": spec["last_name"],
			"enabled": 1,
			"user_type": "System User",
			"send_welcome_email": 0,
		})
		created = True
	existing_roles = {row.role for row in (user_doc.get("roles") or [])}
	for role in spec["roles"]:
		if role not in existing_roles and frappe.db.exists("Role", role):
			user_doc.append("roles", {"role": role})
	user_doc.save(ignore_permissions=True)
	update_password(email, password)
	return "created" if created else "updated"


def _ensure_supplier_test_user(spec, password):
	email = spec["email"]
	supplier = _ensure_test_supplier(spec)
	created = False
	if frappe.db.exists("User", email):
		user_doc = frappe.get_doc("User", email)
		if user_doc.user_type != "Website User":
			frappe.throw(_("User {0} already exists and is not a Website User.").format(email))
		user_doc.enabled = 1
		user_doc.first_name = spec["first_name"]
		user_doc.last_name = spec["last_name"]
	else:
		user_doc = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": spec["first_name"],
			"last_name": spec["last_name"],
			"enabled": 1,
			"user_type": "Website User",
			"send_welcome_email": 0,
		})
		created = True
	if "Supplier" not in {row.role for row in (user_doc.get("roles") or [])}:
		user_doc.append("roles", {"role": "Supplier"})
	user_doc.save(ignore_permissions=True)
	update_password(email, password)
	_link_supplier_portal_user(supplier, email)
	return "created" if created else "updated"


def _ensure_test_supplier(spec):
	existing = frappe.db.get_value("Supplier", {"supplier_name": spec["supplier_name"]}, "name")
	if existing:
		supplier = frappe.get_doc("Supplier", existing)
		if not supplier.email_id:
			supplier.email_id = spec["email"]
			supplier.save(ignore_permissions=True)
		return supplier.name
	supplier = frappe.get_doc({
		"doctype": "Supplier",
		"supplier_name": spec["supplier_name"],
		"supplier_group": _default_supplier_group(),
		"supplier_type": "Company",
		"email_id": spec["email"],
	})
	supplier.insert(ignore_permissions=True)
	return supplier.name


def _link_supplier_portal_user(supplier, user):
	doc = frappe.get_doc("Supplier", supplier)
	if any(row.user == user for row in (doc.get("portal_users") or [])):
		return
	doc.append("portal_users", {"user": user})
	doc.save(ignore_permissions=True)


def _default_supplier_group():
	for name in ("Local", "Services", "All Supplier Groups"):
		if frappe.db.exists("Supplier Group", name):
			return name
	return frappe.db.get_value("Supplier Group", {}, "name")


def _test_user_status():
	rows = []
	for spec in TEST_CONSOLE_USERS:
		rows.append(_user_status_row(spec["email"], "C&P Console", spec["roles"]))
	for spec in TEST_SUPPLIERS:
		rows.append(_user_status_row(spec["email"], "Supplier Portal", ["Supplier"], spec["supplier_name"]))
	return rows


def _user_status_row(email, access_type, roles, supplier=None):
	exists = bool(frappe.db.exists("User", email))
	enabled = bool(exists and frappe.db.get_value("User", email, "enabled"))
	linked = False
	if supplier:
		linked = bool(frappe.db.exists("Portal User", {"parent": supplier, "parenttype": "Supplier", "user": email}))
	return {
		"email": email,
		"access_type": access_type,
		"roles": roles,
		"supplier": supplier,
		"exists": exists,
		"enabled": enabled,
		"linked": linked if supplier else None,
	}


def _set_user_role(user, role, should_have):
	if not role or not frappe.db.exists("Role", role):
		return
	existing = frappe.db.exists("Has Role", {"parent": user, "role": role})
	if should_have and not existing:
		frappe.get_doc({
			"doctype": "Has Role",
			"parent": user,
			"parenttype": "User",
			"parentfield": "roles",
			"role": role,
		}).insert(ignore_permissions=True)
	elif not should_have and existing:
		frappe.delete_doc("Has Role", existing, ignore_permissions=True, force=True)


def _console_views_for_roles(settings, roles):
	views = []
	for row in settings.get("console_permissions") or []:
		allowed = _split_roles(row.get("allowed_roles"))
		if allowed.intersection(roles):
			views.append(row.get("label") or row.get("view_key"))
	return views


def _get_console_access_roles(settings):
	roles = set(VENDOR_USER_ROLE_FIELDS)
	roles.update({"System Manager", "Purchase Manager", "Purchase User", "Ingentia User Switcher"})
	roles.update(LEGACY_ROLE_ALIASES.values())
	for row in settings.get("console_permissions") or []:
		for fieldname in (
			"allowed_roles",
			"create_roles",
			"edit_roles",
			"manage_roles",
			"switch_user_roles",
			"open_bid_roles",
		):
			roles.update(_split_roles(row.get(fieldname)))
	return {role for role in roles if role and frappe.db.exists("Role", role)}


def _split_roles(value):
	if not value:
		return set()
	return {role.strip() for role in str(value).replace("\n", ",").split(",") if role.strip()}


def _require_settings_manager():
	if frappe.session.user == "Administrator":
		return
	if not {"System Manager", "C&P Admin"}.intersection(frappe.get_roles()):
		frappe.throw(_("Only a System Manager or C&P Admin can manage vendor access."), frappe.PermissionError)
