frappe.ui.form.on("Vendor Technical Evaluation", {
	refresh(frm) {
		if (frm.is_new()) return;

		if (frm.doc.workflow_state === "Draft" || frm.doc.workflow_state === "Rejected") {
			frm.add_custom_button(__("Complete Evaluation"), () => submit_technical_evaluation(frm));
		}

		if (frm.doc.workflow_state === "Pending Final Approval") {
			frm.add_custom_button(__("Approve"), () => approve_technical_evaluation(frm), __("Final Approval"));
			frm.add_custom_button(__("Reject"), () => reject_technical_evaluation(frm), __("Final Approval"));
		}
	},
});

function submit_technical_evaluation(frm) {
	frappe.call({
		method: "vendor_app.api.technical_evaluation.submit_evaluation",
		args: { evaluation: frm.doc.name },
		freeze: true,
		freeze_message: __("Completing technical evaluation"),
		callback() {
			frm.reload_doc();
		},
	});
}

function approve_technical_evaluation(frm) {
	open_technical_evaluation_action_dialog(frm, "approve_evaluation", __("Approve Technical Evaluation"), __("Approve"));
}

function reject_technical_evaluation(frm) {
	open_technical_evaluation_action_dialog(frm, "reject_evaluation", __("Reject Technical Evaluation"), __("Reject"));
}

function open_technical_evaluation_action_dialog(frm, method, title, primaryLabel) {
	const dialog = new frappe.ui.Dialog({
		title,
		fields: [{ fieldtype: "Small Text", fieldname: "remarks", label: __("Remarks") }],
		primary_action_label: primaryLabel,
		primary_action(values) {
			frappe.call({
				method: `vendor_app.api.technical_evaluation.${method}`,
				args: { evaluation: frm.doc.name, remarks: values.remarks },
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
