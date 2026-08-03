// RFQ opening is owned by rfq_opening_process.
// vendor_app only keeps supplier-portal conveniences on the RFQ form.

frappe.ui.form.on("Request for Quotation", {
	refresh(frm) {
		set_technical_evaluation_defaults(frm);

		if (frm.doc.docstatus !== 1) return;

		frm.remove_custom_button(__("Send Emails to Suppliers"), __("Tools"));
		setTimeout(() => frm.remove_custom_button(__("Send Emails to Suppliers"), __("Tools")), 300);

		frm.add_custom_button(
			__("Send RFQ Emails Now"),
			() => {
				frappe.call({
					method: "vendor_app.api.console.send_rfq_supplier_emails",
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

		frm.add_custom_button(
			__("Technical Evaluation"),
			() => open_or_create_technical_evaluation(frm),
			__("View")
		);
	},
});

function set_technical_evaluation_defaults(frm) {
	if (frm.fields_dict.technical_evaluation_threshold && !frm.doc.technical_evaluation_threshold) {
		frm.set_value("technical_evaluation_threshold", 60);
	}
}

function open_or_create_technical_evaluation(frm) {
	frappe.call({
		method: "vendor_app.api.technical_evaluation.get_or_create_for_rfq",
		args: { rfq_name: frm.doc.name },
		freeze: true,
		freeze_message: __("Preparing technical evaluation"),
		callback(r) {
			const name = r.message && r.message.name;
			if (name) frappe.set_route("Form", "Vendor Technical Evaluation", name);
		},
	});
}
