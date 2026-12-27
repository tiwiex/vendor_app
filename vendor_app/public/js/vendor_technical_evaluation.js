frappe.ui.form.on("Vendor Technical Evaluation", {
	refresh(frm) {
		if (frm.is_new()) return;

		hide_legacy_workflow_actions(frm);
		render_submitted_state(frm);

		if (frm.doc.workflow_state !== "Approved" && frm.doc.workflow_state !== "Pending Final Approval" && frm.doc.assigned_evaluator === frappe.session.user) {
			const label = frm.doc.submitted_on ? __("Update Submitted Evaluation") : __("Submit Evaluation");
			frm.add_custom_button(label, () => submit_technical_evaluation(frm), __("Technical Evaluation"));
		}

		if (frm.doc.workflow_state === "Pending Final Approval") {
			frm.add_custom_button(__("Approve"), () => approve_technical_evaluation(frm), __("Final Approval"));
			frm.add_custom_button(__("Reject"), () => reject_technical_evaluation(frm), __("Final Approval"));
		}
	},
});

function hide_legacy_workflow_actions(frm) {
	frm.remove_custom_button(__("Submit Evaluation"));
	frm.remove_custom_button(__("Revise"));
	frm.remove_custom_button(__("Submit Evaluation"), __("Actions"));
	frm.remove_custom_button(__("Revise"), __("Actions"));
}

function render_submitted_state(frm) {
	if (!frm.dashboard) return;
	frm.dashboard.clear_headline();
	if (frm.doc.workflow_state === "Approved") {
		frm.dashboard.set_headline_alert(__("Final technical approval completed."), "green");
		return;
	}
	if (frm.doc.workflow_state === "Pending Final Approval") {
		frm.dashboard.set_headline_alert(__("Submitted to final approvers. Evaluator changes are locked until an approver rejects it."), "orange");
		return;
	}
	if (frm.doc.workflow_state === "Evaluation Submitted") {
		const stamp = frm.doc.submitted_on ? frappe.datetime.str_to_user(frm.doc.submitted_on) : __("just now");
		frm.dashboard.set_headline_alert(__("Evaluation submitted on {0}. You can still update it until the RFQ is sent for final approval.", [stamp]), "blue");
		return;
	}
	if (frm.doc.submitted_on) {
		const stamp = frappe.datetime.str_to_user(frm.doc.submitted_on);
		frm.dashboard.set_headline_alert(__("Evaluation submitted on {0}. You can still update it until the RFQ is sent for final approval.", [stamp]), "blue");
	}
}

function submit_technical_evaluation(frm) {
	const dialog = new frappe.ui.Dialog({
		title: frm.doc.submitted_on ? __("Update Submitted Evaluation") : __("Submit Technical Evaluation"),
		fields: [{ fieldtype: "Small Text", fieldname: "remarks", label: __("Remarks") }],
		primary_action_label: frm.doc.submitted_on ? __("Update Submission") : __("Submit Evaluation"),
		primary_action(values) {
			frappe.call({
				method: "vendor_app.api.technical_evaluation.submit_evaluation",
				args: { evaluation: frm.doc.name, remarks: values.remarks },
				freeze: true,
				freeze_message: __("Submitting technical evaluation"),
				callback() {
					dialog.hide();
					frappe.show_alert({
						message: frm.doc.submitted_on ? __("Submitted evaluation updated.") : __("Technical evaluation submitted."),
						indicator: "green",
					});
					frm.reload_doc();
				},
			});
		},
	});
	dialog.show();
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
