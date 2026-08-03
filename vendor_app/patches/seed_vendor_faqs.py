import frappe


FAQS = [
	{
		"question": "How do I know which RFQs require action?",
		"answer": """
<p>Open the <strong>Request for Quotations</strong> page from the vendor portal. RFQs marked <strong>Open</strong> are still available for response, while submitted and closed RFQs are shown with separate status labels.</p>
""".strip(),
	},
	{
		"question": "Can I submit a quotation after the RFQ closing date?",
		"answer": """
<p>No. The portal blocks draft updates and final submissions after the RFQ closing date and time. If you believe the closing date is incorrect, contact the procurement team before the deadline passes.</p>
""".strip(),
	},
	{
		"question": "Where can I view my submitted quotations?",
		"answer": """
<p>Use the <strong>Supplier Quotations</strong> page to review saved drafts, submitted quotations, amounts, linked RFQs, and bid-opening status.</p>
""".strip(),
	},
	{
		"question": "Can one portal user respond for more than one supplier?",
		"answer": """
<p>No. Portal access is managed per supplier account. A portal user must be linked to one supplier profile so RFQ invitations and quotation submissions remain unambiguous.</p>
""".strip(),
	},
	{
		"question": "Why can I see an RFQ but not submit a quotation?",
		"answer": """
<p>The RFQ may already be closed, cancelled, or already submitted by your supplier account. Check the RFQ status, closing date, and quotation status on the RFQ list before contacting support.</p>
""".strip(),
	},
	{
		"question": "What happens after I submit a quotation?",
		"answer": """
<p>Your quotation is sealed or submitted for procurement review depending on the configured bid-opening process. You can monitor the latest status from the <strong>Supplier Quotations</strong> page.</p>
""".strip(),
	},
	{
		"question": "Who should I contact for portal or RFQ support?",
		"answer": """
<p>Use the enquiry details published on the dashboard. Include the RFQ number, supplier name, and a clear description of the issue so procurement can respond quickly.</p>
""".strip(),
	},
]


def execute():
	if not frappe.db.exists("DocType", "Vendor FAQs"):
		return

	for row in FAQS:
		existing = frappe.db.exists("Vendor FAQs", {"question": row["question"]})
		doc = frappe.get_doc("Vendor FAQs", existing) if existing else frappe.new_doc("Vendor FAQs")
		doc.question = row["question"]
		doc.answer = row["answer"]
		doc.published = 1
		doc.save(ignore_permissions=True)

	frappe.db.commit()
