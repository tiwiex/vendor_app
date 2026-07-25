# Copyright (c) 2026, Vendor App and Contributors
# License: MIT

import re
from collections import defaultdict

import frappe
from frappe.utils import validate_email_address


MULTI_EMAIL_PATTERN = re.compile(r"[,;\n\r]")
EMAIL_BOUNDARY_PATTERN = re.compile(r"[,;\s]+[^,;\s]+@")


def execute():
	create_supplier_portal_users(dry_run=False, commit=False)


def create_supplier_portal_users(dry_run=False, commit=True, cleanup_invalid=True):
	"""Create RFQ portal users from Supplier.email_id where it is safe to do so.

	Rules:
	- active suppliers are considered
	- Supplier.email_id may contain one or many comma/semicolon/newline separated emails
	- each valid unique email gets its own Website User and Supplier Portal User row
	- an email that appears on more than one active Supplier is skipped for manual review
	- existing System Users are skipped to avoid granting employee/admin accounts vendor identity
	- created users are Website Users with the Supplier role; welcome emails are not sent
	- old combined-email portal links/users created from unsplit email_id values are cleaned up
	"""
	stats = _empty_stats()
	parsed_by_supplier, email_to_suppliers = _get_supplier_email_map()

	previous_in_import = getattr(frappe.flags, "in_import", False)
	frappe.flags.in_import = True
	try:
		if cleanup_invalid:
			_cleanup_invalid_combined_portal_users(stats, dry_run=dry_run)

		for supplier, details in parsed_by_supplier.items():
			stats["suppliers_reviewed"] += 1
			if details["invalid_emails"]:
				stats["invalid_supplier_emails"].append({"supplier": supplier, "emails": details["invalid_emails"]})

			for email in details["emails"]:
				stats["email_addresses_reviewed"] += 1
				other_suppliers = sorted(item for item in email_to_suppliers[email] if item != supplier)
				if other_suppliers:
					_add_skip(stats, "duplicate_supplier_email", supplier, email, other_suppliers)
					continue

				linked_elsewhere = _get_suppliers_linked_to_user(email, exclude_supplier=supplier)
				if linked_elsewhere:
					_add_skip(stats, "user_already_linked_to_other_supplier", supplier, email, linked_elsewhere)
					continue

				if _supplier_has_portal_user(supplier, email):
					stats["already_linked"].append({"supplier": supplier, "user": email})
					continue

				if frappe.db.exists("User", email):
					user_doc = frappe.get_doc("User", email)
					if not user_doc.enabled:
						_add_skip(stats, "disabled_user", supplier, email)
						continue
					if user_doc.user_type != "Website User":
						_add_skip(stats, "existing_system_user", supplier, email)
						continue
					stats["linked_existing_users"].append({"supplier": supplier, "user": email})
					if dry_run:
						continue
				else:
					stats["created_users"].append({"supplier": supplier, "user": email})
					if dry_run:
						continue
					user_doc = _create_website_supplier_user(supplier, details["supplier_name"], email)

				_ensure_supplier_role(user_doc.name)
				_link_supplier_user(supplier, user_doc.name)
				stats["linked_suppliers"].append({"supplier": supplier, "user": user_doc.name})

		_cleanup_supplier_contacts(parsed_by_supplier, stats, dry_run=dry_run)

	finally:
		frappe.flags.in_import = previous_in_import

	if commit and not dry_run:
		frappe.db.commit()

	stats["summary"] = _summarize(stats)
	frappe.logger().info("Supplier portal user migration stats: %s", stats["summary"])
	print(stats["summary"])
	return stats


def audit_supplier_portal_users():
	parsed_by_supplier, email_to_suppliers = _get_supplier_email_map()
	multi_email_suppliers = []
	invalid_supplier_emails = []
	for supplier, details in parsed_by_supplier.items():
		if len(details["emails"]) > 1:
			multi_email_suppliers.append({"supplier": supplier, "supplier_name": details["supplier_name"], "emails": details["emails"]})
		if details["invalid_emails"]:
			invalid_supplier_emails.append({"supplier": supplier, "supplier_name": details["supplier_name"], "emails": details["invalid_emails"]})

	duplicate_email_groups = [
		{"email": email, "suppliers": sorted(suppliers)}
		for email, suppliers in sorted(email_to_suppliers.items())
		if len(suppliers) > 1
	]

	invalid_portal_links = frappe.db.sql(
		"""
		SELECT parent AS supplier, user
		FROM `tabPortal User`
		WHERE parenttype = 'Supplier'
		  AND user REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		ORDER BY parent, user
		""",
		as_dict=True,
	)
	invalid_users = frappe.db.sql(
		"""
		SELECT name, email, user_type, enabled, creation
		FROM `tabUser`
		WHERE name REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		   OR email REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		ORDER BY creation DESC
		""",
		as_dict=True,
	)
	combined_contacts = frappe.db.sql(
		"""
		SELECT name, email_id, user
		FROM `tabContact`
		WHERE COALESCE(email_id, '') REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		   OR COALESCE(user, '') REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		ORDER BY name
		""",
		as_dict=True,
	)
	combined_contact_email_rows = frappe.db.sql(
		"""
		SELECT parent AS contact, email_id
		FROM `tabContact Email`
		WHERE COALESCE(email_id, '') REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		ORDER BY parent, email_id
		""",
		as_dict=True,
	)

	missing_portal_users = frappe.db.sql(
		"""
		SELECT s.name, s.supplier_name, s.email_id
		FROM `tabSupplier` s
		WHERE COALESCE(s.email_id, '') != ''
		  AND COALESCE(s.disabled, 0) = 0
		  AND NOT EXISTS (
			  SELECT 1
			  FROM `tabPortal User` pu
			  WHERE pu.parenttype = 'Supplier'
				AND pu.parent = s.name
				AND COALESCE(pu.user, '') != ''
		  )
		ORDER BY s.name
		""",
		as_dict=True,
	)

	switch_enabled_users = frappe.db.sql(
		"""
		SELECT
			u.name,
			u.full_name,
			u.user_type,
			GROUP_CONCAT(DISTINCT hr.role ORDER BY hr.role SEPARATOR ', ') AS roles
		FROM `tabUser` u
		INNER JOIN `tabHas Role` hr
			ON hr.parenttype = 'User'
			AND hr.parent = u.name
		WHERE u.enabled = 1
		  AND u.name NOT IN ('Administrator', 'Guest')
		  AND hr.role IN ('Vendor User Switcher', 'Ingentia User Switcher')
		GROUP BY u.name, u.full_name, u.user_type
		ORDER BY u.user_type, u.full_name, u.name
		""",
		as_dict=True,
	)

	active_invalid_users = [row for row in invalid_users if row.enabled]
	disabled_invalid_users = [row for row in invalid_users if not row.enabled]

	return {
		"generated_on": frappe.utils.now_datetime(),
		"summary": {
			"suppliers_with_email": len(parsed_by_supplier),
			"multi_email_suppliers": len(multi_email_suppliers),
			"duplicate_email_groups": len(duplicate_email_groups),
			"invalid_portal_links": len(invalid_portal_links),
			"active_invalid_combined_users": len(active_invalid_users),
			"disabled_invalid_combined_users": len(disabled_invalid_users),
			"missing_portal_users": len(missing_portal_users),
			"switch_enabled_users": len(switch_enabled_users),
			"combined_contacts": len(combined_contacts),
			"combined_contact_email_rows": len(combined_contact_email_rows),
		},
		"multi_email_suppliers": multi_email_suppliers,
		"invalid_supplier_emails": invalid_supplier_emails,
		"duplicate_email_groups": duplicate_email_groups,
		"invalid_portal_links": invalid_portal_links,
		"invalid_users": invalid_users,
		"combined_contacts": combined_contacts,
		"combined_contact_email_rows": combined_contact_email_rows,
		"missing_portal_users": missing_portal_users,
		"switch_enabled_users": switch_enabled_users,
	}


def _empty_stats():
	return {
		"suppliers_reviewed": 0,
		"email_addresses_reviewed": 0,
		"created_users": [],
		"linked_existing_users": [],
		"linked_suppliers": [],
		"already_linked": [],
		"invalid_supplier_emails": [],
		"removed_invalid_portal_links": [],
		"disabled_invalid_users": [],
		"updated_contacts": [],
		"skipped": {},
		"summary": {},
	}


def _get_supplier_email_map():
	rows = frappe.db.sql(
		"""
		SELECT name, supplier_name, email_id
		FROM `tabSupplier`
		WHERE COALESCE(email_id, '') != ''
		  AND COALESCE(disabled, 0) = 0
		ORDER BY supplier_name, name
		""",
		as_dict=True,
	)
	parsed_by_supplier = {}
	email_to_suppliers = defaultdict(set)
	for row in rows:
		emails, invalid_emails = _split_emails(row.email_id)
		if not emails and not invalid_emails:
			continue
		parsed_by_supplier[row.name] = {
			"supplier_name": row.supplier_name or row.name,
			"raw_email_id": row.email_id,
			"emails": emails,
			"invalid_emails": invalid_emails,
		}
		for email in emails:
			email_to_suppliers[email].add(row.name)
	return parsed_by_supplier, email_to_suppliers


def _split_emails(value):
	parts = [part.strip().strip(' .') for part in MULTI_EMAIL_PATTERN.split(value or "") if part.strip()]
	emails = []
	invalid_emails = []
	for part in parts:
		email = part.lower()
		try:
			validate_email_address(email, True)
		except Exception:
			invalid_emails.append(part)
			continue
		if email not in emails:
			emails.append(email)
	return emails, invalid_emails


def _cleanup_invalid_combined_portal_users(stats, dry_run=False):
	links = frappe.db.sql(
		"""
		SELECT name, parent AS supplier, user
		FROM `tabPortal User`
		WHERE parenttype = 'Supplier'
		  AND user REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		ORDER BY parent, user
		""",
		as_dict=True,
	)
	for link in links:
		stats["removed_invalid_portal_links"].append({"supplier": link.supplier, "user": link.user})
		if not dry_run:
			frappe.delete_doc("Portal User", link.name, ignore_permissions=True, force=True)

	users = frappe.db.sql(
		"""
		SELECT name
		FROM `tabUser`
		WHERE enabled = 1
		  AND (name REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
		   OR email REGEXP '[,;[:space:]]+[^,;[:space:]]+@')
		ORDER BY name
		""",
		as_dict=True,
	)
	for row in users:
		stats["disabled_invalid_users"].append(row.name)
		if not dry_run:
			user_doc = frappe.get_doc("User", row.name)
			user_doc.enabled = 0
			user_doc.set("roles", [role for role in (user_doc.get("roles") or []) if role.role != "Supplier"])
			user_doc.save(ignore_permissions=True)



def _cleanup_supplier_contacts(parsed_by_supplier, stats, dry_run=False):
	for supplier, details in parsed_by_supplier.items():
		emails = details.get("emails") or []
		if not emails:
			continue
		contacts = _get_supplier_contacts(supplier, details.get("raw_email_id"))
		for contact_name in contacts:
			if not _contact_needs_email_cleanup(contact_name):
				continue
			primary_email = _get_first_existing_website_user(emails) or emails[0]
			stats["updated_contacts"].append(
				{"supplier": supplier, "contact": contact_name, "primary_email": primary_email, "emails": emails}
			)
			if dry_run:
				continue
			contact = frappe.get_doc("Contact", contact_name)
			contact.email_id = primary_email
			contact.user = primary_email if frappe.db.exists("User", primary_email) else None
			contact.set("email_ids", [])
			for idx, email in enumerate(emails):
				contact.append("email_ids", {"email_id": email, "is_primary": 1 if idx == 0 else 0})
			contact.save(ignore_permissions=True)


def _get_supplier_contacts(supplier, raw_email_id=None):
	contacts = frappe.db.sql_list(
		"""
		SELECT DISTINCT parent
		FROM `tabDynamic Link`
		WHERE parenttype = 'Contact'
		  AND link_doctype = 'Supplier'
		  AND link_name = %s
		ORDER BY parent
		""",
		supplier,
	)
	more_contacts = frappe.db.sql_list(
		"""
		SELECT name
		FROM `tabContact`
		WHERE name = %s OR company_name = %s
		ORDER BY name
		""",
		(supplier, supplier),
	)
	contacts = list(dict.fromkeys((contacts or []) + (more_contacts or [])))
	if raw_email_id:
		raw_contacts = frappe.db.sql_list(
			"""
			SELECT name
			FROM `tabContact`
			WHERE email_id = %s OR user = %s
			ORDER BY name
			""",
			(raw_email_id, raw_email_id),
		)
		contacts = list(dict.fromkeys(contacts + (raw_contacts or [])))
	return contacts


def _contact_needs_email_cleanup(contact_name):
	contact = frappe.db.get_value("Contact", contact_name, ["email_id", "user"], as_dict=True)
	if not contact:
		return False
	if _has_combined_email(contact.email_id) or _has_combined_email(contact.user):
		return True
	return bool(
		frappe.db.sql(
			"""
			SELECT name
			FROM `tabContact Email`
			WHERE parenttype = 'Contact'
			  AND parent = %s
			  AND COALESCE(email_id, '') REGEXP '[,;[:space:]]+[^,;[:space:]]+@'
			LIMIT 1
			""",
			contact_name,
		)
	)


def _has_combined_email(value):
	return bool(value and EMAIL_BOUNDARY_PATTERN.search(value))


def _get_first_existing_website_user(emails):
	for email in emails:
		if frappe.db.exists("User", {"name": email, "enabled": 1, "user_type": "Website User"}):
			return email
	return None

def _get_suppliers_linked_to_user(user, exclude_supplier=None):
	return frappe.db.sql_list(
		"""
		SELECT DISTINCT parent
		FROM `tabPortal User`
		WHERE parenttype = 'Supplier'
		  AND user = %s
		  AND parent != %s
		ORDER BY parent
		""",
		(user, exclude_supplier or ""),
	)


def _supplier_has_portal_user(supplier, user):
	return bool(
		frappe.db.exists(
			"Portal User",
			{"parenttype": "Supplier", "parent": supplier, "user": user},
		)
	)


def _create_website_supplier_user(supplier, supplier_name, email):
	full_name = (supplier_name or supplier or email).strip()
	first_name = full_name.split(" ", 1)[0] or email
	user_doc = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name[:140],
			"full_name": full_name[:140],
			"enabled": 1,
			"user_type": "Website User",
			"send_welcome_email": 0,
		}
	)
	user_doc.insert(ignore_permissions=True)
	return user_doc


def _ensure_supplier_role(user):
	user_doc = frappe.get_doc("User", user)
	if "Supplier" not in {row.role for row in (user_doc.get("roles") or [])}:
		user_doc.append("roles", {"role": "Supplier"})
		user_doc.save(ignore_permissions=True)


def _link_supplier_user(supplier, user):
	doc = frappe.get_doc("Supplier", supplier)
	if any(row.user == user for row in (doc.get("portal_users") or [])):
		return
	doc.append("portal_users", {"user": user})
	doc.save(ignore_permissions=True)


def _add_skip(stats, reason, supplier, email=None, detail=None):
	stats["skipped"].setdefault(reason, [])
	stats["skipped"][reason].append({"supplier": supplier, "email": email, "detail": detail})


def _summarize(stats):
	return {
		"suppliers_reviewed": stats["suppliers_reviewed"],
		"email_addresses_reviewed": stats["email_addresses_reviewed"],
		"created_users": len(stats["created_users"]),
		"linked_existing_users": len(stats["linked_existing_users"]),
		"linked_suppliers": len(stats["linked_suppliers"]),
		"already_linked": len(stats["already_linked"]),
		"invalid_supplier_email_rows": len(stats["invalid_supplier_emails"]),
		"removed_invalid_portal_links": len(stats["removed_invalid_portal_links"]),
		"disabled_invalid_users": len(stats["disabled_invalid_users"]),
		"updated_contacts": len(stats["updated_contacts"]),
		"skipped": {key: len(value) for key, value in stats["skipped"].items()},
	}
