# Copyright (c) 2026, Vendor App and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class VendorRequirement(Document):
	def before_validate(self):
		if not self.requirement_title:
			self.requirement_title = self.process_step or self.requirement_id
		if not self.business_requirement:
			self.business_requirement = self.description if hasattr(self, "description") else self.requirement_title
