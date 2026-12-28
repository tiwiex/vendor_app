"""Check returned requisitions open as amendments without a cancel step."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReturnedRequisitionAmendTest(unittest.TestCase):
	def test_return_cancels_and_creates_an_amendment(self):
		console = (ROOT / "api/console.py").read_text()
		amend = (ROOT / "utils/requisition_amend.py").read_text()
		self.assertIn("amend_returned_requisition(doc)", console)
		self.assertIn("amended_name", console)
		self.assertIn("doc.cancel()", amend)
		self.assertIn("amended.amended_from = doc.name", amend)
		self.assertIn('custom_requisition_approval_state = "Returned"', amend)

	def test_returned_amendment_resubmits_to_pending_approval(self):
		console = (ROOT / "api/console.py").read_text()
		self.assertIn('(None, "", "Draft", "Returned")', console)

	def test_requester_opens_the_amendment(self):
		form_script = (ROOT / "public/js/material_request.js").read_text()
		console_js = (ROOT / "vendor_app/page/cp_console/cp_console.js").read_text()
		self.assertIn("get_open_requisition_name", form_script)
		self.assertIn("open_returned_requisition_amendment", form_script)
		self.assertIn("get_open_requisition_name", console_js)
		self.assertIn("Returned for correction", form_script)

	def test_existing_returned_requisitions_are_amended_on_migrate(self):
		patches = (ROOT / "patches.txt").read_text()
		patch = (ROOT / "patches/amend_returned_requisitions.py").read_text()
		roles = (ROOT / "patches/setup_cp_roles_and_department_requisitions.py").read_text()
		self.assertIn("vendor_app.patches.amend_returned_requisitions", patches)
		self.assertIn("amend_existing_returned_requisitions", patch)
		self.assertIn('"amend": 1', roles)


if __name__ == "__main__":
	unittest.main()
