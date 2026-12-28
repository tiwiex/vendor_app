"""Check the C&P Console action log view and requisition step logging."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ConsoleActionLogTest(unittest.TestCase):
	def test_action_log_doctype_and_console_view_exist(self):
		doctype = (ROOT / "vendor_app/doctype/cp_action_log/cp_action_log.json").read_text()
		console_js = (ROOT / "vendor_app/page/cp_console/cp_console.js").read_text()
		console_py = (ROOT / "api/console.py").read_text()
		self.assertIn('"name": "CP Action Log"', doctype)
		self.assertIn('key: "action-log"', console_js)
		self.assertIn("action_logs", console_py)
		self.assertIn('"view_key": "action-log"', console_py)

	def test_requisition_lifecycle_actions_are_logged(self):
		hooks = (ROOT / "hooks.py").read_text()
		helper = (ROOT / "utils/cp_action_log.py").read_text()
		console = (ROOT / "api/console.py").read_text()
		self.assertIn("handle_material_request_insert", hooks)
		self.assertIn("handle_material_request_submit_log", hooks)
		self.assertIn("handle_material_request_cancel", hooks)
		self.assertIn('log_cp_action(\n        "Approved"', console)
		self.assertIn('log_cp_action(\n        "Returned"', console)
		self.assertIn('"Resubmitted"', helper)
		self.assertIn("backfill_requisition_action_logs", helper)

	def test_action_log_is_admin_only(self):
		console = (ROOT / "api/console.py").read_text()
		patch = (ROOT / "patches/setup_cp_action_log.py").read_text()
		self.assertIn("C&P Admin, Purchase Manager, System Manager", console)
		self.assertIn("C&P Admin, Purchase Manager, System Manager", patch)
		self.assertNotIn("C&P Requisition", patch)


if __name__ == "__main__":
	unittest.main()
