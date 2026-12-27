"""Check console watching and requisition naming without a live desk session."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ConsoleWatchAndRequisitionTest(unittest.TestCase):
	def test_console_subscribes_to_doctype_rooms(self):
		script = (ROOT / "vendor_app/page/cp_console/cp_console.js").read_text()
		self.assertIn("subscribe_watched_doctypes", script)
		self.assertIn("frappe.realtime.doctype_subscribe", script)
		self.assertIn('"dashboard", "requisitions", "rfqs"', script)
		self.assertIn("Material Request", script)

	def test_requisition_form_and_list_scripts_are_registered(self):
		hooks = (ROOT / "hooks.py").read_text()
		self.assertIn("public/js/material_request.js", hooks)
		self.assertIn("public/js/material_request_list.js", hooks)
		form_script = (ROOT / "public/js/material_request.js").read_text()
		list_script = (ROOT / "public/js/material_request_list.js").read_text()
		self.assertIn("REQ-.YYYY.-", form_script)
		self.assertIn("setTimeout(() => apply_requisition_form(frm), 300)", form_script)
		self.assertIn('__("Requisition")', list_script)

	def test_requisition_translations_and_series_defaults(self):
		translations = (ROOT / "translations/en.csv").read_text()
		self.assertIn("Material Request,Requisition", translations)
		from vendor_app.patches.set_requisition_naming_and_labels import (
			DEFAULT_SERIES,
			LEGACY_SERIES,
			SERIES_OPTIONS,
		)

		self.assertEqual(DEFAULT_SERIES, "REQ-.YYYY.-")
		self.assertIn(DEFAULT_SERIES, SERIES_OPTIONS)
		self.assertIn(LEGACY_SERIES, SERIES_OPTIONS)


if __name__ == "__main__":
	unittest.main()
