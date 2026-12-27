"""Exercise sealed-bid visibility and opening-module ownership inside vendor_app."""

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from vendor_app.vendor_app.doctype.supplier_quotation import supplier_quotation

ROOT = Path(__file__).resolve().parents[1]


class _Doc(dict):
	def get(self, key, default=None):
		return super().get(key, default)

	def __getattr__(self, key):
		try:
			return self[key]
		except KeyError as exc:
			raise AttributeError(key) from exc


class RfqOpeningOwnershipTest(unittest.TestCase):
	def test_vendor_app_no_longer_calls_rfq_opening_process(self):
		needles = []
		for path in ROOT.rglob("*"):
			if path.suffix not in {".py", ".js"}:
				continue
			if "docs-vendor" in path.parts or path.name.startswith("test_"):
				continue
			text = path.read_text(errors="ignore")
			if "rfq_opening_process" in text:
				needles.append(str(path.relative_to(ROOT)))
		self.assertEqual(needles, [])

	def test_opening_doctypes_belong_to_vendor_app(self):
		for name in ("committee", "committee_member", "committee_note", "user_signature", "rfq_opening_settings"):
			payload = (ROOT / "vendor_app/doctype" / name / f"{name}.json").read_text()
			self.assertIn('"module": "Vendor App"', payload)


class SupplierQuotationSealingTest(unittest.TestCase):
	def setUp(self):
		self.frappe = SimpleNamespace(
			db=SimpleNamespace(
				has_column=lambda doctype, field: True,
				exists=lambda doctype, name=None: True,
				get_single_value=lambda doctype, field: 0,
				get_value=lambda *args, **kwargs: SimpleNamespace(
					closing_date="2099-01-01", closing_time="17:00:00"
				),
			),
			session=SimpleNamespace(user="buyer@example.com"),
		)
		self.patch = patch.object(supplier_quotation, "frappe", self.frappe)
		self.patch.start()
		self.addCleanup(self.patch.stop)
		self.now_patch = patch.object(supplier_quotation, "now_datetime", return_value=datetime(2026, 12, 27, 12, 0, 0))
		self.now_patch.start()
		self.addCleanup(self.now_patch.stop)
		self.dt_patch = patch.object(
			supplier_quotation,
			"get_datetime",
			side_effect=lambda value: datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S")
			if len(str(value)) > 10
			else datetime.strptime(str(value)[:10] + " 23:59:59", "%Y-%m-%d %H:%M:%S"),
		)
		self.dt_patch.start()
		self.addCleanup(self.dt_patch.stop)

	def test_permission_query_hides_unopened_quotations(self):
		self.assertEqual(
			supplier_quotation.get_permission_query_conditions(),
			"`tabSupplier Quotation`.submission_status = 'Open'",
		)

	def test_unopened_quotation_is_not_readable(self):
		doc = _Doc(submission_status="Pending")
		self.assertFalse(supplier_quotation.has_permission(doc, "read"))
		doc = _Doc(submission_status="Technical Opened")
		self.assertFalse(supplier_quotation.has_permission(doc, "read"))

	def test_opened_quotation_defers_to_standard_permissions(self):
		doc = _Doc(submission_status="Open")
		self.assertIsNone(supplier_quotation.has_permission(doc, "read"))

	def test_administrator_can_read_sealed_quotations(self):
		self.frappe.session.user = "Administrator"
		doc = _Doc(submission_status="Pending")
		self.assertIsNone(supplier_quotation.has_permission(doc, "read"))

	def test_future_rfq_reseals_open_quotation(self):
		doc = _Doc(
			docstatus=1,
			submission_status="Open",
			items=[_Doc({"request_for_quotation": "RFQ-0001"})],
		)
		supplier_quotation.apply_sealed_status(doc)
		self.assertEqual(doc.submission_status, "Pending")


if __name__ == "__main__":
	unittest.main()
