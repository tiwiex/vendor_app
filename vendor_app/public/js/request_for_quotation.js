// RFQ opening is owned by rfq_opening_process.
// vendor_app only keeps supplier-portal conveniences on the RFQ form.

frappe.ui.form.on("Request for Quotation", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;

		frm.add_custom_button(
			__("Send RFQ Emails Now"),
			() => {
				frappe.call({
					method: "erpnext.buying.doctype.request_for_quotation.request_for_quotation.send_supplier_emails",
					freeze: true,
					freeze_message: __("Sending RFQ emails to suppliers"),
					args: { rfq_name: frm.doc.name },
					callback: () => {
						frappe.show_alert({ message: __("RFQ supplier emails queued for sending"), indicator: "green" });
						frm.reload_doc();
					},
				});
			},
			__("Tools")
		);
	},
});
