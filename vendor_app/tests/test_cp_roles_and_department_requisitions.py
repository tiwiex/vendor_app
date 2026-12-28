"""Check C&P role setup and department requisition access helpers."""

from pathlib import Path
import unittest

from vendor_app.utils.cp_roles import CP_ROLE_FIELDS, LEGACY_ROLE_ALIASES


ROOT = Path(__file__).resolve().parents[1]


class CPRolesAndDepartmentRequisitionsTest(unittest.TestCase):
	def test_cp_roles_are_managed_in_vendor_settings(self):
		settings_py = (ROOT / "vendor_app/doctype/vendor_settings/vendor_settings.py").read_text()
		role_json = (ROOT / "vendor_app/doctype/vendor_user_role_access/vendor_user_role_access.json").read_text()
		self.assertIn("CP_ROLE_FIELDS", settings_py)
		self.assertIn("C&P Admin", role_json)
		self.assertIn("C&P Requisition", role_json)
		self.assertEqual(
			set(CP_ROLE_FIELDS),
			{
				"C&P Admin",
				"C&P Requisition",
				"C&P Approver",
				"C&P Officer",
				"C&P Evaluator",
				"C&P Committee",
				"C&P Unsealer",
				"C&P Switcher",
				"C&P Registration Approver",
			},
		)
		self.assertEqual(LEGACY_ROLE_ALIASES["C&P Officer"], "Vendor C&P Officer")

	def test_requisition_access_hooks_and_department_field_exist(self):
		hooks = (ROOT / "hooks.py").read_text()
		access = (ROOT / "utils/requisition_access.py").read_text()
		patch = (ROOT / "patches/setup_cp_roles_and_department_requisitions.py").read_text()
		console = (ROOT / "api/console.py").read_text()
		self.assertIn("vendor_app.utils.requisition_access.get_permission_query_conditions", hooks)
		self.assertIn("vendor_app.utils.requisition_access.has_permission", hooks)
		self.assertIn("set_requisition_department", hooks)
		self.assertIn("tabMaterial Request`.department", access)
		self.assertIn('"fieldname": "department"', patch)
		self.assertIn('if _can_view_area("suppliers", permissions):', console)
		self.assertIn('{"C&P Switcher", "Vendor User Switcher"}', console)
		self.assertNotIn("Ingentia User Switcher", console.split("def _can_switch_user", 1)[1].split("def _can_create_rfq", 1)[0])

	def test_console_skips_supplier_load_without_permission(self):
		console_js = (ROOT / "vendor_app/page/cp_console/cp_console.js").read_text()
		self.assertIn('if (!this.can_view("suppliers")) return;', console_js)
		self.assertIn('permission_key: "rfqs"', console_js)
