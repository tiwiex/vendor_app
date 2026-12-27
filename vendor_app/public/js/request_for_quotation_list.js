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

		const original_after_render = listview.after_render.bind(listview);
		listview.after_render = function() {
			original_after_render();
			render_rfq_bid_statuses(listview);
		};
	},
};

function render_rfq_bid_statuses(listview) {
	const docs = listview.data || [];
	const rfqNames = docs.map((doc) => doc.name).filter(Boolean);
	if (!rfqNames.length) {
		return;
	}

	frappe.call({
		method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_rfq_bid_opening_statuses",
		args: {
			rfq_names: rfqNames,
		},
		callback(response) {
			const statuses = response.message || {};
			const $rows = listview.$result.find(".list-row-container");

			docs.forEach((doc, index) => {
				const status = statuses[doc.name];
				const $row = $rows.eq(index);
				if (!status || !$row.length) {
					return;
				}

				const $right = $row.find(".level-right").first();
				$right.find(".rfq-bid-opening-status").remove();
				$(`
					<span class="level-item rfq-bid-opening-status hidden-xs" title="${frappe.utils.escape_html(status.title || "")}">
						<span class="indicator-pill ${frappe.utils.escape_html(status.color || "gray")} ellipsis">
							${frappe.utils.escape_html(status.label || "")}
						</span>
					</span>
				`).prependTo($right);
			});
		},
	});
}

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
				open_rfq_list_final_approval_dialog(rfqName);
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

function open_rfq_list_final_approval_dialog(rfqName) {
	frappe.call({
		method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
		args: { rfq_name: rfqName },
		freeze: true,
		freeze_message: __("Loading final technical approval"),
		callback(r) {
			const summary = r.message || {};
			const dialog = new frappe.ui.Dialog({
				title: __("Technical Final Approval"),
				size: "large",
				fields: [{ fieldtype: "HTML", fieldname: "body" }],
			});
			dialog.show();
			render_rfq_list_final_approval_dialog(dialog, summary, rfqName);
		},
	});
}

function render_rfq_list_final_approval_dialog(dialog, summary, rfqName) {
	const evaluations = summary.evaluations || [];
	const actionButtons = cint(summary.can_current_user_approve_any) ? `
		<div style="margin: 12px 0;">
			<button class="btn btn-primary" type="button" data-rfq-list-approval-action="approve">${__("Approve All")}</button>
			<button class="btn btn-default" type="button" data-rfq-list-approval-action="reject">${__("Reject All")}</button>
		</div>
	` : "";
	dialog.fields_dict.body.$wrapper.html(`
		<div style="margin-bottom: 12px;"><strong>${frappe.utils.escape_html(summary.rfq_name || rfqName)}</strong></div>
		${actionButtons}
		<div class="table-responsive">
			<table class="table table-bordered">
				<thead>
					<tr>
						<th>${__("Evaluation")}</th>
						<th>${__("Evaluator")}</th>
						<th>${__("Status")}</th>
						<th>${__("Summary")}</th>
						<th>${__("Approval Remarks")}</th>
					</tr>
				</thead>
				<tbody>
					${evaluations.map((row) => `
						<tr>
							<td>${frappe.utils.escape_html(row.name || "")}</td>
							<td>${frappe.utils.escape_html(row.evaluator_name || row.assigned_evaluator || "")}</td>
							<td>${frappe.utils.escape_html(row.workflow_state || "")}</td>
							<td>${frappe.utils.escape_html(row.evaluation_summary || "")}</td>
							<td>${frappe.utils.escape_html(row.approval_remarks || "")}</td>
						</tr>
					`).join("") || `<tr><td colspan="5" class="text-muted">${__("No evaluations found.")}</td></tr>`}
				</tbody>
			</table>
		</div>
	`);
	dialog.$wrapper.off("click.rfq-list-final-approval");
	dialog.$wrapper.on("click.rfq-list-final-approval", "[data-rfq-list-approval-action]", (event) => {
		event.preventDefault();
		const $target = $(event.currentTarget);
		const action = $target.data("rfq-list-approval-action");
		open_rfq_list_technical_approval_action_dialog(dialog, rfqName, action);
	});
}

function open_rfq_list_technical_approval_action_dialog(parentDialog, rfqName, action) {
	if (!action) return;
	const isApprove = action === "approve";
	const dialog = new frappe.ui.Dialog({
		title: isApprove ? __("Approve Technical Final Approval") : __("Reject Technical Final Approval"),
		fields: [{ fieldtype: "Small Text", fieldname: "remarks", label: __("Remarks") }],
		primary_action_label: isApprove ? __("Approve All") : __("Reject All"),
		primary_action(values) {
			frappe.call({
				method: `vendor_app.api.technical_evaluation.${isApprove ? "approve_final_approval" : "reject_final_approval"}`,
				args: { rfq_name: rfqName, remarks: values.remarks },
				freeze: true,
				freeze_message: __("Updating final technical approval"),
				callback() {
					dialog.hide();
					frappe.show_alert({
						message: isApprove ? __("Technical evaluations approved.") : __("Technical evaluations rejected."),
						indicator: isApprove ? "green" : "orange",
					});
					frappe.call({
						method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
						args: { rfq_name: rfqName },
						callback(r) {
							render_rfq_list_final_approval_dialog(parentDialog, r.message || {}, rfqName);
							cur_list && cur_list.refresh();
						},
					});
				},
			});
		},
	});
	dialog.show();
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
