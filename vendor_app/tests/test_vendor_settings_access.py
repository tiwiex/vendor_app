"""Check Vendor Settings access management and the documented test-user roster."""

from pathlib import Path
import unittest

from vendor_app.vendor_app.doctype.vendor_settings.vendor_settings import (
	TEST_CONSOLE_USERS,
	TEST_SUPPLIERS,
)


ROOT = Path(__file__).resolve().parents[1]


class VendorSettingsAccessTest(unittest.TestCase):
	def test_settings_page_exposes_access_and_test_user_controls(self):
		settings_json = (ROOT / "vendor_app/doctype/vendor_settings/vendor_settings.json").read_text()
		settings_js = (ROOT / "vendor_app/doctype/vendor_settings/vendor_settings.js").read_text()
		self.assertIn("access_summary_html", settings_json)
		self.assertIn("supplier_portal_html", settings_json)
		self.assertIn("restore_vendor_test_users", settings_json)
		self.assertIn("get_vendor_access_summary", settings_js)
		self.assertIn("restore_vendor_test_users", settings_js)
		self.assertIn("get_supplier_portal_access", settings_js)
		self.assertIn("frm._vendor_console_users_synced", settings_js)
		source = (ROOT / "vendor_app/doctype/vendor_settings/vendor_settings.py").read_text()
		self.assertIn("if changed:", source)
		self.assertIn('return {"added": added, "changed": changed, "roles": sorted(access_roles)}', source)

	def test_restore_roster_covers_portal_and_console_users(self):
		console_emails = {row["email"] for row in TEST_CONSOLE_USERS}
		supplier_emails = {row["email"] for row in TEST_SUPPLIERS}
		self.assertIn("vendor.cp@ingentia.test", console_emails)
		self.assertIn("vendor.committee1@ingentia.test", console_emails)
		self.assertIn("vendor.committee2@ingentia.test", console_emails)
		self.assertIn("vendor.switcher@ingentia.test", console_emails)
		self.assertEqual(supplier_emails, {"supplier.a@ingentia.test", "supplier.b@ingentia.test"})
		self.assertTrue(all(row["roles"] for row in TEST_CONSOLE_USERS))

	def test_restore_does_not_hardcode_a_password(self):
		source = (ROOT / "vendor_app/doctype/vendor_settings/vendor_settings.py").read_text()
		self.assertIn("def restore_vendor_test_users(password=None)", source)
		self.assertIn("Enter a test password of at least 8 characters.", source)
		self.assertNotIn("password = \"", source)
		self.assertNotIn("password='", source)
