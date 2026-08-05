frappe.listview_settings["Request for Quotation"] = {
	onload(listview) {
		listview.page.add_actions_menu_item(__("Send for Evaluation"), () => {
			const selected = listview.get_checked_items();
			if (selected.length !== 1) {
				frappe.msgprint({ message: __("Select one RFQ to send for technical evaluation."), indicator: "orange" });
				return;
			}
			open_rfq_evaluation_dispatch(selected[0].name);
		});
	},
};

function open_rfq_evaluation_dispatch(rfqName) {
	frappe.call({
		method: "vendor_app.api.technical_evaluation.get_evaluation_dispatch_context",
		args: { rfq_name: rfqName },
		freeze: true,
		freeze_message: __("Checking technical evaluation status"),
		callback(r) {
			const context = r.message || {};
			if (context.existing_evaluation) {
				frappe.set_route("Form", "Vendor Technical Evaluation", context.existing_evaluation);
				return;
			}
			if (context.pending_final_approval_evaluation) {
				frappe.set_route("Form", "Vendor Technical Evaluation", context.pending_final_approval_evaluation);
				return;
			}
			if (context.can_send_final_approval) {
				send_rfq_to_final_approval_from_list(rfqName);
				return;
			}
			if (!context.can_send) {
				const alreadySent = (context.existing_evaluations || []).length;
				frappe.msgprint({
					title: __("Technical Evaluation"),
					message: alreadySent
						? __("This RFQ has already been sent for evaluation. Only the selected evaluators can open their assigned evaluation.")
						: __("Technical bids must be opened before this RFQ can be sent for evaluation."),
					indicator: "orange",
				});
				return;
			}
			open_rfq_send_for_evaluation_dialog(rfqName, context);
		},
	});
}

function open_rfq_send_for_evaluation_dialog(rfqName, context) {
	const evaluators = context.evaluators || [];
	const dialog = new frappe.ui.Dialog({
		title: __("Send for Technical Evaluation"),
		size: "large",
		fields: [
			{
				fieldtype: "Float",
				fieldname: "threshold",
				label: __("Technical Evaluation Threshold (%)"),
				default: context.threshold || 60,
				reqd: 1,
			},
			{
				fieldtype: "Link",
				fieldname: "final_approval_committee",
				label: __("Final Technical Approval Committee"),
				options: "Committee",
				default: context.default_final_approval_committee,
				reqd: 1,
				get_query: () => ({
					filters: {
						is_technical_bid_final_approval_committee: 1,
						disabled: 0,
					},
				}),
			},
			{ fieldtype: "HTML", fieldname: "evaluators_html" },
		],
		primary_action_label: __("Send"),
		primary_action(values) {
			const selected = get_rfq_selected_evaluators(dialog);
			if (!selected.length) {
				frappe.msgprint({ message: __("Select at least one evaluator."), indicator: "orange" });
				return;
			}
			frappe.call({
				method: "vendor_app.api.technical_evaluation.send_for_evaluation_with_committee",
				args: {
					rfq_name: rfqName,
					evaluators: selected,
					threshold: values.threshold,
					final_approval_committee: values.final_approval_committee,
				},
				freeze: true,
				freeze_message: __("Sending RFQ for evaluation"),
				callback(r) {
					dialog.hide();
					const name = r.message && r.message.name;
					if (name) frappe.set_route("Form", "Vendor Technical Evaluation", name);
				},
			});
		},
	});
	dialog.show();
	dialog.fields_dict.evaluators_html.$wrapper.html(render_rfq_evaluator_checklist(evaluators));
	if (!evaluators.length) dialog.disable_primary_action();
}

function send_rfq_to_final_approval_from_list(rfqName) {
	frappe.confirm(__("Send completed technical evaluations for final approval? Evaluators will no longer revise scores unless an approver rejects the evaluation."), () => {
		frappe.call({
			method: "vendor_app.api.technical_evaluation.send_to_final_approval",
			args: { rfq_name: rfqName },
			freeze: true,
			freeze_message: __("Sending for final technical approval"),
			callback() {
				frappe.show_alert({ message: __("Technical evaluation sent for final approval."), indicator: "green" });
				cur_list && cur_list.refresh();
			},
		});
	});
}

function render_rfq_evaluator_checklist(evaluators) {
	if (!evaluators.length) {
		return `<div class="text-muted">${__("No enabled users have the Vendor Technical Evaluator role.")}</div>`;
	}
	return `
		<div class="form-group">
			<label class="control-label">${__("Evaluators")}</label>
			<div>
				${evaluators.map((user) => `
					<label class="checkbox" style="display:block; margin: 6px 0;">
						<input type="checkbox" data-evaluator-user="${frappe.utils.escape_html(user.name)}">
						<span>${frappe.utils.escape_html(user.full_name || user.name)} <span class="text-muted">${frappe.utils.escape_html(user.name)}</span></span>
					</label>
				`).join("")}
			</div>
		</div>
	`;
}

function get_rfq_selected_evaluators(dialog) {
	return dialog.fields_dict.evaluators_html.$wrapper
		.find("[data-evaluator-user]:checked")
		.map((index, element) => $(element).data("evaluator-user"))
		.get();
}
