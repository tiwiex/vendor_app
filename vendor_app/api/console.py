import re

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, now_datetime, validate_email_address


ADMIN_ROLES = {"System Manager", "Purchase Manager"}
VENDOR_CONSOLE_ROLES = {
    "Vendor C&P Officer",
    "Vendor Evaluator",
    "Vendor Bid Opening Committee",
    "Vendor Bid Unsealer",
    "Vendor User Switcher",
}
DEFAULT_CONSOLE_PERMISSIONS = [
    {
        "view_key": "dashboard",
        "label": "Dashboard",
        "allowed_roles": "Vendor C&P Officer, Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Vendor User Switcher, Purchase Manager, System Manager",
    },
    {
        "view_key": "rfqs",
        "label": "RFQs",
        "allowed_roles": "Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase User, Purchase Manager, System Manager",
        "create_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
        "edit_roles": "Vendor C&P Officer, Purchase User, Purchase Manager, System Manager",
        "allow_create": 1,
    },
    {
        "view_key": "supplier-quotations",
        "label": "Supplier Quotations",
        "allowed_roles": "Vendor Evaluator, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
    },
    {
        "view_key": "suppliers",
        "label": "Suppliers",
        "allowed_roles": "Vendor C&P Officer, Vendor Evaluator, Purchase Manager, System Manager",
        "create_roles": "Vendor C&P Officer, Purchase Manager, System Manager",
        "edit_roles": "Vendor C&P Officer, Purchase Manager, System Manager",
        "manage_roles": "Vendor C&P Officer, Purchase Manager, System Manager",
        "allow_create": 1,
        "allow_manage": 1,
    },
    {
        "view_key": "committee",
        "label": "Committees",
        "allowed_roles": "Vendor C&P Officer, Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "manage_roles": "Vendor C&P Officer, Purchase Manager, System Manager",
        "open_bid_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "allow_manage": 1,
        "allow_open_bid": 1,
    },
    {
        "view_key": "todos",
        "label": "Opening Tasks",
        "allowed_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "open_bid_roles": "Vendor Bid Opening Committee, Vendor Bid Unsealer, Purchase Manager, System Manager",
        "allow_open_bid": 1,
    },
    {
        "view_key": "settings",
        "label": "RFQ Settings",
        "allowed_roles": "Purchase Manager, System Manager",
        "manage_roles": "Purchase Manager, System Manager",
        "switch_user_roles": "Vendor User Switcher, Ingentia User Switcher, Purchase Manager, System Manager",
        "allow_manage": 1,
        "allow_switch_user": 1,
    },
]


@frappe.whitelist()
def get_console_data(company=None):
    if not _has_console_access():
        frappe.throw(_("You do not have permission to access the C&P Console."))

    rfqs = _get_recent_rfqs(company)
    supplier_quotations = _get_recent_supplier_quotations(company)
    my_tasks = _get_opening_tasks(only_current_user=True)
    committee_tasks = _get_opening_tasks(only_current_user=False)

    permissions = _get_view_permissions()

    supplier_payload = get_suppliers(limit_start=0, limit=50)

    return {
        "can_switch_user": _can_switch_user(permissions),
        "can_manage_setup": _can_manage_setup(permissions),
        "can_create_rfq": _can_create_rfq(permissions),
        "view_permissions": permissions,
        "summary": _get_summary(company, rfqs, supplier_quotations),
        "recent_rfqs": rfqs,
        "recent_supplier_quotations": supplier_quotations,
        "recent_suppliers": supplier_payload.get("rows", []),
        "supplier_pagination": supplier_payload,
        "committees": _get_committees(),
        "my_opening_tasks": my_tasks,
        "committee_tasks": committee_tasks,
    }


@frappe.whitelist()
def get_switchable_users(search=None, limit=30, only_switch_users=0):
    if not _can_switch_user():
        frappe.throw(_("You do not have permission to switch users."), frappe.PermissionError)

    limit = max(min(int(limit or 30), 100), 1)
    only_switch_users = bool(int(only_switch_users or 0))
    conditions = ["u.enabled = 1", "u.name NOT IN ('Guest', 'Administrator')"]
    values = {}
    joins = ""

    if search:
        values["search"] = f"%{search}%"
        conditions.append("(u.name LIKE %(search)s OR u.full_name LIKE %(search)s)")

    if only_switch_users:
        joins = """
            INNER JOIN `tabHas Role` hr
                ON hr.parenttype = 'User'
               AND hr.parent = u.name
               AND hr.role = 'Vendor User Switcher' 
        """

    values["limit"] = limit
    return frappe.db.sql(
        f"""
        SELECT DISTINCT u.name, u.full_name, u.user_type
        FROM `tabUser` u
        {joins}
        WHERE {' AND '.join(conditions)}
        ORDER BY u.user_type ASC, u.full_name ASC, u.name ASC
        LIMIT %(limit)s
        """,
        values,
        as_dict=True,
    )


@frappe.whitelist()
def get_suppliers(search=None, limit_start=0, limit=50, only_switch_users=0):
    if not _can_view_area("suppliers"):
        frappe.throw(_("You do not have permission to view suppliers."), frappe.PermissionError)
    limit_start = max(int(limit_start or 0), 0)
    limit = max(min(int(limit or 50), 100), 1)
    only_switch_users = bool(int(only_switch_users or 0))
    rows = _get_recent_suppliers(search=search, limit_start=limit_start, limit=limit + 1, only_switch_users=only_switch_users)
    has_more = len(rows) > limit
    rows = rows[:limit]
    return {
        "rows": rows,
        "limit": limit,
        "limit_start": limit_start,
        "next_start": limit_start + len(rows),
        "has_more": has_more,
        "search": search or "",
    }


@frappe.whitelist()
def switch_console_user(user, reason=None):
    if not _can_switch_user():
        frappe.throw(_("You do not have permission to switch users."), frappe.PermissionError)
    if not user or user in ("Guest", "Administrator"):
        frappe.throw(_("Select a valid enabled user."))
    if not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("User {0} is not an enabled user.").format(user))

    reason = reason or _("C&P Console access testing")
    frappe.get_doc(
        {
            "doctype": "Activity Log",
            "subject": _("User {0} switched to {1} from C&P Console").format(frappe.session.user, user),
            "operation": "Impersonate",
            "user": frappe.session.user,
            "status": "Success",
            "reference_doctype": "User",
            "reference_name": user,
            "content": reason,
        }
    ).insert(ignore_permissions=True)
    frappe.local.login_manager.impersonate(user)
    return {"status": "success", "user": user, "message": _("Switched to {0}").format(user)}


@frappe.whitelist()
def create_committee(committee_name, minimum_no_of_members_needed_to_open=2):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    committee_name = (committee_name or "").strip()
    if not committee_name:
        frappe.throw(_("Enter a committee name."))
    if frappe.db.exists("Committee", committee_name):
        frappe.throw(_("Committee {0} already exists.").format(committee_name))

    doc = frappe.new_doc("Committee")
    doc.committee_name = committee_name
    doc.minimum_no_of_members_needed_to_open = int(minimum_no_of_members_needed_to_open or 2)
    doc.opening_minutes = 1
    doc.committee_register = 1
    doc.evaluation_minutes = 1
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"committee": doc.name}


@frappe.whitelist()
def get_committee_setup(committee):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))

    doc = frappe.get_doc("Committee", committee)
    return {
        "committee": doc.name,
        "minimum_no_of_members_needed_to_open": doc.minimum_no_of_members_needed_to_open,
        "members": [
            {"user_signature": row.user_id, "user": row.user_id, "full_name": row.full_name, "signature": row.signature}
            for row in (doc.get("committee_members") or [])
        ],
    }


@frappe.whitelist()
def add_committee_member(committee, user):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))
    if not user or not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("Select a valid enabled User."))

    user_signature = _ensure_user_signature(user)
    doc = frappe.get_doc("Committee", committee)
    if any(row.user_id == user_signature for row in (doc.get("committee_members") or [])):
        return get_committee_setup(committee)

    doc.append("committee_members", {"user_id": user_signature})
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_committee_setup(committee)


@frappe.whitelist()
def remove_committee_member(committee, user_signature):
    if not _can_manage_view("committee"):
        frappe.throw(_("You do not have permission to manage committees."), frappe.PermissionError)
    if not committee or not frappe.db.exists("Committee", committee):
        frappe.throw(_("Select a valid Committee."))

    doc = frappe.get_doc("Committee", committee)
    doc.set("committee_members", [row for row in (doc.get("committee_members") or []) if row.user_id != user_signature])
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_committee_setup(committee)


@frappe.whitelist()
def get_supplier_portal_setup(supplier):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    doc = frappe.get_doc("Supplier", supplier)
    return {
        "supplier": doc.name,
        "supplier_name": doc.supplier_name,
        "portal_users": [{"user": row.user} for row in (doc.get("portal_users") or []) if row.user],
    }


@frappe.whitelist()
def add_supplier_portal_user(supplier, user=None, email=None, full_name=None):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    user = user or _create_supplier_portal_user(email, full_name)
    if not user or not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw(_("Select or create a valid enabled User."))

    other_suppliers = frappe.db.sql_list(
        """
        SELECT DISTINCT parent
        FROM `tabPortal User`
        WHERE parenttype = 'Supplier'
          AND user = %s
          AND parent != %s
        ORDER BY parent
        """,
        (user, supplier),
    )
    if other_suppliers:
        frappe.throw(_("Portal user {0} is already linked to Supplier(s): {1}").format(frappe.bold(user), ", ".join(other_suppliers)))

    doc = frappe.get_doc("Supplier", supplier)
    if not any(row.user == user for row in (doc.get("portal_users") or [])):
        doc.append("portal_users", {"user": user})
        doc.save(ignore_permissions=True)
        _ensure_user_role(user, "Supplier")
        frappe.db.commit()
    return get_supplier_portal_setup(supplier)


@frappe.whitelist()
def remove_supplier_portal_user(supplier, user):
    if not _can_manage_view("suppliers"):
        frappe.throw(_("You do not have permission to manage supplier portal users."), frappe.PermissionError)
    if not supplier or not frappe.db.exists("Supplier", supplier):
        frappe.throw(_("Select a valid Supplier."))

    doc = frappe.get_doc("Supplier", supplier)
    doc.set("portal_users", [row for row in (doc.get("portal_users") or []) if row.user != user])
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return get_supplier_portal_setup(supplier)


def _ensure_user_signature(user):
    if frappe.db.exists("User Signature", user):
        return user

    signature = frappe.new_doc("User Signature")
    signature.user = user
    signature.insert(ignore_permissions=True)
    return signature.name


def _create_supplier_portal_user(email, full_name=None):
    email = (email or "").strip().lower()
    if not email:
        frappe.throw(_("Enter an email address or select an existing User."))
    validate_email_address(email, True)
    if frappe.db.exists("User", email):
        return email

    full_name = (full_name or email.split("@", 1)[0]).strip()
    first_name = full_name.split(" ", 1)[0] or email
    user_doc = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": first_name,
            "full_name": full_name,
            "enabled": 1,
            "user_type": "Website User",
            "send_welcome_email": 1,
        }
    )
    user_doc.insert(ignore_permissions=True)
    _ensure_user_role(user_doc.name, "Supplier")
    return user_doc.name


def _ensure_user_role(user, role):
    user_doc = frappe.get_doc("User", user)
    if role not in {row.role for row in (user_doc.get("roles") or [])}:
        user_doc.append("roles", {"role": role})
        user_doc.save(ignore_permissions=True)


def _can_manage_setup(permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    return any(
        permission.get("can_view") and permission.get("allow_manage")
        for permission in permissions.values()
    )


def _can_manage_view(view_key, permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    permission = permissions.get(view_key) or {}
    return bool(permission.get("can_view") and permission.get("allow_manage"))


def _can_switch_user(permissions=None):
    if _is_admin():
        return True
    if not _vendor_setting_enabled("enable_console_user_switching", True):
        return False
    roles = set(frappe.get_roles())
    if {"Vendor User Switcher", "Ingentia User Switcher"}.intersection(roles):
        return True
    permissions = permissions or _get_view_permissions()
    return any(
        permission.get("can_view") and permission.get("allow_switch_user")
        for permission in permissions.values()
    )


def _can_create_rfq(permissions=None):
    permissions = permissions or _get_view_permissions()
    rfq_permission = permissions.get("rfqs", {})
    return bool(rfq_permission.get("can_view") and rfq_permission.get("allow_create") and frappe.has_permission("Request for Quotation", "create"))


def _can_view_area(view_key, permissions=None):
    if _is_admin():
        return True
    permissions = permissions or _get_view_permissions()
    permission = permissions.get(view_key) or {}
    return bool(permission.get("can_view"))


def _has_console_access():
    if _is_admin():
        return True
    if not _vendor_setting_enabled("enable_console_permissions", True):
        roles = set(frappe.get_roles())
        return bool(_console_access_roles().intersection(roles))
    return any(permission.get("can_view") for permission in _get_view_permissions().values())


def _is_admin():
    return frappe.session.user == "Administrator" or bool(ADMIN_ROLES.intersection(set(frappe.get_roles())))


def _vendor_setting_enabled(fieldname, default=True):
    if not frappe.db.exists("DocType", "Vendor Settings"):
        return default
    try:
        if not frappe.get_meta("Vendor Settings").has_field(fieldname):
            return default
    except Exception:
        return default
    value = frappe.db.get_single_value("Vendor Settings", fieldname)
    if value is None:
        return default
    return bool(cint(value))


def _get_view_permissions():
    roles = set(frappe.get_roles())
    if _is_admin():
        return {row["view_key"]: _permission_payload(row, True) for row in _get_console_permission_rows()}
    if not _vendor_setting_enabled("enable_console_permissions", True):
        return {row["view_key"]: _permission_payload(row, bool(_split_roles(row.get("allowed_roles")).intersection(roles))) for row in _get_console_permission_rows()}
    return {
        row["view_key"]: _permission_payload(row, bool(_split_roles(row.get("allowed_roles")).intersection(roles)) and not cint(row.get("hidden")))
        for row in _get_console_permission_rows()
    }


def _permission_payload(row, can_view):
    roles = set(frappe.get_roles())
    return {
        "label": row.get("label"),
        "can_view": bool(can_view),
        "hidden": bool(cint(row.get("hidden"))),
        "allow_create": _action_allowed(row, "create_roles", "allow_create", roles),
        "allow_edit": _action_allowed(row, "edit_roles", None, roles),
        "allow_manage": _action_allowed(row, "manage_roles", "allow_manage", roles),
        "allow_switch_user": _action_allowed(row, "switch_user_roles", "allow_switch_user", roles),
        "allow_open_bid": _action_allowed(row, "open_bid_roles", "allow_open_bid", roles),
    }


def _action_allowed(row, role_field, legacy_flag, roles):
    configured_roles = _split_roles(row.get(role_field))
    if configured_roles:
        return bool(configured_roles.intersection(roles))
    return bool(legacy_flag and cint(row.get(legacy_flag)))


def _get_console_permission_rows():
    rows = []
    if frappe.db.exists("DocType", "Vendor Settings"):
        try:
            if frappe.get_meta("Vendor Settings").has_field("console_permissions"):
                settings = frappe.get_single("Vendor Settings")
                rows = [row.as_dict() for row in (settings.get("console_permissions") or []) if row.view_key]
        except Exception:
            rows = []
    by_key = {row.get("view_key"): row for row in rows if row.get("view_key")}
    for default in DEFAULT_CONSOLE_PERMISSIONS:
        current = by_key.get(default["view_key"])
        if not current:
            by_key[default["view_key"]] = default.copy()
            continue
        for fieldname, value in default.items():
            if not current.get(fieldname):
                current[fieldname] = value
    return [by_key[row["view_key"]] for row in DEFAULT_CONSOLE_PERMISSIONS if row["view_key"] in by_key]


def _split_roles(value):
    if not value:
        return set()
    return {role.strip() for role in str(value).replace("\n", ",").split(",") if role.strip()}


def _console_access_roles():
    roles = {"System Manager", "Purchase Manager", "Purchase User", "Ingentia User Switcher"}
    roles.update(VENDOR_CONSOLE_ROLES)
    for row in _get_console_permission_rows():
        roles.update(_split_roles(row.get("allowed_roles")))
    return roles


def _get_recent_rfqs(company=None):
    fields = ["name", "company", "status", "docstatus", "closing_date", "closing_time", "committee", "modified"]
    if frappe.db.has_column("Request for Quotation", "rfq_title"):
        fields.append("rfq_title")
    elif frappe.db.has_column("Request for Quotation", "title"):
        fields.append("title")

    filters = {}
    if company and frappe.db.has_column("Request for Quotation", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Request for Quotation",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=20,
    )
    rows = [row for row in rows if frappe.has_permission("Request for Quotation", "read", row.name)]
    status_map = _get_bid_statuses([row.name for row in rows])
    supplier_counts = _get_supplier_counts([row.name for row in rows])

    for row in rows:
        status = status_map.get(row.name) or {}
        row["title"] = row.get("rfq_title") or row.get("title") or row.name
        row["bid_status_label"] = status.get("label") or row.get("status") or _("Unknown")
        row["bid_status_color"] = status.get("color") or "gray"
        row["supplier_count"] = supplier_counts.get(row.name, 0)
    return rows


def _get_recent_supplier_quotations(company=None):
    fields = ["name", "supplier", "company", "status", "valid_till", "docstatus", "grand_total", "currency", "modified"]
    if frappe.db.has_column("Supplier Quotation", "submission_status"):
        fields.append("submission_status")

    filters = {}
    if company and frappe.db.has_column("Supplier Quotation", "company"):
        filters["company"] = company

    rows = frappe.db.get_all(
        "Supplier Quotation",
        filters=filters,
        fields=fields,
        order_by="modified desc",
        limit=20,
    )
    rows = [row for row in rows if frappe.has_permission("Supplier Quotation", "read", row.name)]
    rfq_map = _get_supplier_quotation_rfq_map([row.name for row in rows])
    for row in rows:
        row["request_for_quotation"] = rfq_map.get(row.name)
        row["status_color"] = _quotation_status_color(row.get("submission_status") or row.get("status"))
    return rows


def _get_committees():
    if not frappe.db.exists("DocType", "Committee"):
        return []
    rows = frappe.db.get_all(
        "Committee",
        fields=["name", "committee_name", "minimum_no_of_members_needed_to_open", "disabled", "modified"],
        order_by="modified desc",
        limit=50,
    )
    member_counts = _get_committee_member_counts([row.name for row in rows])
    for row in rows:
        row["member_count"] = member_counts.get(row.name, 0)
    return rows


def _get_committee_member_counts(committees):
    if not committees:
        return {}
    rows = frappe.db.sql(
        """
        SELECT parent, COUNT(*) AS count
        FROM `tabCommittee Member`
        WHERE parent IN %(committees)s
        GROUP BY parent
        """,
        {"committees": tuple(committees)},
        as_dict=True,
    )
    return {row.parent: row.count for row in rows}


def _get_recent_suppliers(search=None, limit_start=0, limit=50, only_switch_users=False):
    if only_switch_users:
        conditions = [
            "COALESCE(s.disabled, 0) = 0",
            "hr.role = 'Vendor User Switcher' ",
        ]
        params = {
            "limit_start": int(limit_start or 0),
            "limit": int(limit or 50),
        }
        if search:
            params["search"] = f"%{search}%"
            conditions.append("(s.name LIKE %(search)s OR s.supplier_name LIKE %(search)s)")
        rows = frappe.db.sql(
            f"""
            SELECT DISTINCT
                s.name,
                s.supplier_name,
                s.supplier_group,
                s.country,
                s.modified,
                s.supplier_primary_contact,
                s.email_id
            FROM `tabSupplier` s
            INNER JOIN `tabPortal User` pu
                ON pu.parenttype = 'Supplier'
                AND pu.parent = s.name
                AND COALESCE(pu.user, '') != ''
            INNER JOIN `tabHas Role` hr
                ON hr.parenttype = 'User'
                AND hr.parent = pu.user
            WHERE {' AND '.join(conditions)}
            ORDER BY s.modified DESC
            LIMIT %(limit_start)s, %(limit)s
            """,
            params,
            as_dict=True,
        )
    else:
        filters = {}
        or_filters = None
        if search:
            term = f"%{search}%"
            or_filters = {"name": ["like", term], "supplier_name": ["like", term]}
        rows = frappe.db.get_all(
            "Supplier",
            filters=filters,
            or_filters=or_filters,
            fields=["name", "supplier_name", "supplier_group", "country", "modified", "supplier_primary_contact", "email_id"],
            order_by="modified desc",
            limit_start=int(limit_start or 0),
            limit_page_length=int(limit or 50),
        )
    rows = [row for row in rows if frappe.has_permission("Supplier", "read", row.name)]
    supplier_names = [row.name for row in rows]
    portal_map = _get_supplier_portal_users(supplier_names)
    primary_email_map = _get_supplier_primary_emails(rows)
    for row in rows:
        row["portal_users"] = portal_map.get(row.name, [])
        row["portal_user_count"] = len(row["portal_users"])
        row["primary_email"] = primary_email_map.get(row.name)
    return rows


def _get_supplier_primary_emails(suppliers):
    if not suppliers:
        return {}

    contact_names = [row.supplier_primary_contact for row in suppliers if row.get("supplier_primary_contact")]
    contact_email_map = {}
    if contact_names:
        contacts = frappe.db.get_all(
            "Contact",
            filters={"name": ["in", contact_names]},
            fields=["name", "email_id"],
        )
        contact_email_map = {row.name: _first_valid_email(row.email_id) for row in contacts if _first_valid_email(row.email_id)}

    primary_map = {}
    for supplier in suppliers:
        primary_map[supplier.name] = (
            contact_email_map.get(supplier.get("supplier_primary_contact"))
            or _first_valid_email(supplier.get("email_id"))
        )
    return primary_map


def _first_valid_email(value):
    for part in re.split(r"[,;\n\r]+", value or ""):
        email = (part or "").strip().strip(" .").lower()
        if not email:
            continue
        try:
            validate_email_address(email, True)
        except Exception:
            continue
        return email
    return None


def _get_supplier_portal_users(suppliers):
    if not suppliers:
        return {}
    rows = frappe.db.sql(
        """
        SELECT
            pu.parent AS supplier,
            pu.user,
            MAX(CASE
                WHEN hr.role = 'Vendor User Switcher'  THEN 1
                ELSE 0
            END) AS can_switch
        FROM `tabPortal User` pu
        LEFT JOIN `tabHas Role` hr
            ON hr.parenttype = 'User'
            AND hr.parent = pu.user
        WHERE pu.parenttype = 'Supplier'
          AND pu.parent IN %(suppliers)s
          AND IFNULL(pu.user, '') != ''
        GROUP BY pu.parent, pu.user, pu.idx
        ORDER BY pu.idx asc, pu.user asc
        """,
        {"suppliers": tuple(suppliers)},
        as_dict=True,
    )
    portal_map = {}
    for row in rows:
        portal_map.setdefault(row.supplier, []).append({"user": row.user, "can_switch": bool(row.can_switch)})
    return portal_map


def _get_opening_tasks(only_current_user=False):
    filters = {"reference_type": "Request for Quotation"}
    if only_current_user:
        filters["allocated_to"] = frappe.session.user
        filters["status"] = "Open"
    fields = ["name", "status", "date", "allocated_to", "reference_name", "description", "modified"]
    if frappe.db.has_column("ToDo", "due_time"):
        fields.append("due_time")
    rows = frappe.db.get_all(
        "ToDo",
        filters=filters,
        fields=fields,
        order_by="date asc, modified desc",
        limit=30,
    )
    rows = [row for row in rows if row.reference_name and frappe.has_permission("Request for Quotation", "read", row.reference_name)]
    _enrich_opening_tasks(rows)
    return rows


def _enrich_opening_tasks(rows):
    if not rows:
        return
    rfq_names = [row.reference_name for row in rows if row.reference_name]
    rfq_meta = {
        row.name: row
        for row in frappe.db.get_all(
            "Request for Quotation",
            filters={"name": ["in", rfq_names]},
            fields=["name", "closing_date", "closing_time"],
        )
    }
    try:
        from rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation import get_supplier_quotation_opening_stage
    except Exception:
        get_supplier_quotation_opening_stage = None

    for row in rows:
        rfq = rfq_meta.get(row.reference_name) or {}
        row["closing_date"] = rfq.get("closing_date") or row.get("date")
        row["closing_time"] = rfq.get("closing_time") or row.get("due_time")
        row["opening_stage"] = get_supplier_quotation_opening_stage(row.reference_name) if get_supplier_quotation_opening_stage else None


def _get_summary(company, rfqs, supplier_quotations):
    submitted_rfqs = sum(1 for row in rfqs if row.docstatus == 1)
    due_for_opening = sum(1 for row in rfqs if row.docstatus == 1 and _is_due_for_opening(row))
    return {
        "submitted_rfqs": submitted_rfqs,
        "rfqs_due_for_opening": due_for_opening,
        "sealed_supplier_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Pending"),
        "technical_opened_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Technical Opened"),
        "commercial_opened_quotations": sum(1 for row in supplier_quotations if row.get("submission_status") == "Open"),
        "suppliers": frappe.db.count("Supplier"),
    }


def _is_due_for_opening(row):
    if not row.get("closing_date"):
        return False
    closing_time = row.get("closing_time") or "23:59:59"
    try:
        if now_datetime() < get_datetime(f"{row.closing_date} {closing_time}"):
            return False
    except Exception:
        return False
    return (row.get("bid_status_label") or "").startswith("Sealed")


def _get_bid_statuses(rfq_names):
    if not rfq_names:
        return {}
    try:
        from rfq_opening_process.rfq_opening_process.doctype.request_for_quotation.request_for_quotation import get_rfq_bid_opening_statuses

        return get_rfq_bid_opening_statuses(rfq_names) or {}
    except Exception:
        return {}


def _get_supplier_counts(rfq_names):
    if not rfq_names:
        return {}
    rows = frappe.db.sql(
        """
            SELECT parent, COUNT(*) AS count
            FROM `tabRequest for Quotation Supplier`
            WHERE parent IN %(rfq_names)s
            GROUP BY parent
        """,
        {"rfq_names": tuple(rfq_names)},
        as_dict=True,
    )
    return {row.parent: row.count for row in rows}


def _get_supplier_quotation_rfq_map(quotation_names):
    if not quotation_names:
        return {}
    rows = frappe.db.sql(
        """
            SELECT parent, MAX(request_for_quotation) AS request_for_quotation
            FROM `tabSupplier Quotation Item`
            WHERE parent IN %(quotation_names)s
            GROUP BY parent
        """,
        {"quotation_names": tuple(quotation_names)},
        as_dict=True,
    )
    return {row.parent: row.request_for_quotation for row in rows}


def _quotation_status_color(status):
    if status == "Open":
        return "green"
    if status == "Technical Opened":
        return "blue"
    if status == "Pending":
        return "orange"
    if status in {"Cancelled", "Stopped"}:
        return "red"
    return "gray"
