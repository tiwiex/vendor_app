// RFQ opening is owned by rfq_opening_process.
// vendor_app only keeps supplier-portal conveniences on the RFQ form.

frappe.ui.form.on("Request for Quotation", {
	refresh(frm) {
		set_technical_evaluation_defaults(frm);
		set_technical_approval_committee_filter(frm);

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

		if (!frm.fields_dict.technical_evaluation_status) return;

		if (frm.doc.technical_evaluation_status !== "Approved") {
			frm.add_custom_button(
				__("Approve Technical Evaluation"),
				() => open_technical_evaluation_approval_dialog(frm, "Approved"),
				__("Technical Evaluation")
			);
		}
		if (frm.doc.technical_evaluation_status !== "Rejected") {
			frm.add_custom_button(
				__("Reject Technical Evaluation"),
				() => open_technical_evaluation_approval_dialog(frm, "Rejected"),
				__("Technical Evaluation")
			);
		}
	},
});

function set_technical_evaluation_defaults(frm) {
	if (frm.fields_dict.technical_evaluation_threshold && !frm.doc.technical_evaluation_threshold) {
		frm.set_value("technical_evaluation_threshold", 60);
	}
	if (frm.fields_dict.technical_evaluation_status && !frm.doc.technical_evaluation_status) {
		frm.set_value("technical_evaluation_status", "Not Started");
	}
}

function set_technical_approval_committee_filter(frm) {
	if (!frm.fields_dict.technical_approval_committee) return;
	frm.set_query("technical_approval_committee", () => ({
		filters: {
			is_technical_bid_approval_committee: 1,
			disabled: 0,
		},
	}));
}

function open_technical_evaluation_approval_dialog(frm, status) {
	const dialog = new frappe.ui.Dialog({
		title: status === "Approved" ? __("Approve Technical Evaluation") : __("Reject Technical Evaluation"),
		fields: [
			{
				fieldtype: "Small Text",
				fieldname: "remarks",
				label: __("Remarks"),
			},
		],
		primary_action_label: status === "Approved" ? __("Approve") : __("Reject"),
		primary_action(values) {
			frappe.call({
				method: "vendor_app.api.rfq_opening.approve_technical_evaluation",
				args: {
					rfq_name: frm.doc.name,
					status,
					remarks: values.remarks,
				},
				freeze: true,
				freeze_message: __("Updating technical evaluation"),
				callback() {
					dialog.hide();
					frm.reload_doc();
				},
			});
		},
	});
	dialog.show();
}
