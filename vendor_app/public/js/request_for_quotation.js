// RFQ opening is owned by rfq_opening_process.
// vendor_app only keeps supplier-portal conveniences on the RFQ form.

frappe.ui.form.on("Request for Quotation", {
	setup(frm) {
		disable_rfq_transaction_exchange_rate_fetch(frm);
	},
	onload(frm) {
		disable_rfq_transaction_exchange_rate_fetch(frm);
		set_technical_evaluation_defaults(frm);
		toggle_rfq_mode_fields(frm);
		hide_rfq_internal_exchange_rate_fields(frm);
		render_rfq_readable_exchange_rate(frm);
	},
	refresh(frm) {
		disable_rfq_transaction_exchange_rate_fetch(frm);
		set_technical_evaluation_defaults(frm);
		toggle_rfq_mode_fields(frm);
		hide_rfq_internal_exchange_rate_fields(frm);
		setTimeout(() => {
			hide_rfq_internal_exchange_rate_fields(frm);
			render_rfq_readable_exchange_rate(frm);
		}, 100);
		setTimeout(() => hide_rfq_internal_exchange_rate_fields(frm), 500);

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
			__("Extend Submission Deadline"),
			() => open_rfq_deadline_extension_dialog(frm),
			__("Tools")
		);

		add_technical_evaluation_button(frm);
	},
	company(frm) {
		frm.__rfq_company_currency = null;
		render_rfq_readable_exchange_rate(frm);
	},
	currency(frm) {
		handle_rfq_currency_change(frm);
		render_rfq_readable_exchange_rate(frm);
	},
	rfq_readable_exchange_rate(frm) {
		apply_rfq_readable_exchange_rate(frm);
		render_rfq_readable_exchange_rate(frm);
	},
	conversion_rate(frm) {
		hide_rfq_internal_exchange_rate_fields(frm);
		render_rfq_readable_exchange_rate(frm);
	},
	rfq_request_mode(frm) {
		toggle_rfq_mode_fields(frm);
	},
});

function disable_rfq_transaction_exchange_rate_fetch(frm) {
	frm.doc.__onload = frm.doc.__onload || {};
	frm.doc.__onload.load_after_mapping = true;
}

function set_technical_evaluation_defaults(frm) {
	if (frm.fields_dict.technical_evaluation_threshold && !frm.doc.technical_evaluation_threshold) {
		set_rfq_doc_value_without_dirtying(frm, "technical_evaluation_threshold", 60);
	}
	if (frm.fields_dict.conversion_rate && !frm.doc.conversion_rate) {
		set_rfq_doc_value_without_dirtying(frm, "conversion_rate", 1.0);
	}
	if (frm.fields_dict.plc_conversion_rate && !frm.doc.plc_conversion_rate) {
		set_rfq_doc_value_without_dirtying(frm, "plc_conversion_rate", frm.doc.conversion_rate || 1.0);
	}
}

function get_rfq_request_mode(frm) {
	return (frm.doc.rfq_request_mode || "").trim();
}

function is_quotation_only_mode(frm) {
	return get_rfq_request_mode(frm) === "Quotation Only";
}

function toggle_rfq_mode_fields(frm) {
	const quotation_only = is_quotation_only_mode(frm);
	if (frm.fields_dict.technical_evaluation_threshold) {
		frm.set_df_property("technical_evaluation_threshold", "hidden", quotation_only ? 1 : 0);
	}
	if (frm.fields_dict.technical_evaluation_section) {
		frm.set_df_property("technical_evaluation_section", "hidden", quotation_only ? 1 : 0);
	}
}

function set_rfq_doc_value_without_dirtying(frm, fieldname, value) {
	if (!frm.fields_dict[fieldname] || flt(frm.doc[fieldname]) === flt(value)) return;
	frm.doc[fieldname] = value;
	frm.refresh_field(fieldname);
}

function hide_rfq_internal_exchange_rate_fields(frm) {
	["rfq_readable_exchange_rate", "conversion_rate", "plc_conversion_rate"].forEach((fieldname) => {
		if (!frm.fields_dict[fieldname]) return;
		frm.set_df_property(fieldname, "hidden", 1);
		frm.fields_dict[fieldname].$wrapper.addClass("hide-control");
	});
}

function get_rfq_company_currency(frm) {
	if (frm.__rfq_company_currency) {
		return Promise.resolve(frm.__rfq_company_currency);
	}
	if (!frm.doc.company) {
		return Promise.resolve(frappe.defaults.get_default("currency") || "");
	}
	return frappe.db.get_value("Company", frm.doc.company, "default_currency").then((r) => {
		frm.__rfq_company_currency = (r.message && r.message.default_currency) || frappe.defaults.get_default("currency") || "";
		return frm.__rfq_company_currency;
	});
}

function handle_rfq_currency_change(frm) {
	get_rfq_company_currency(frm).then((company_currency) => {
		frm.__rfq_readable_rate_override = null;
		if (!frm.doc.currency || !company_currency || frm.doc.currency === company_currency) {
			if (frm.fields_dict.rfq_readable_exchange_rate && flt(frm.doc.rfq_readable_exchange_rate) !== 1.0) {
				frm.set_value("rfq_readable_exchange_rate", 1.0);
			}
			return;
		}
		ensure_rfq_readable_exchange_rate(frm, company_currency);
	});
}

function get_rfq_readable_exchange_rate(frm) {
	if (flt(frm.__rfq_readable_rate_override) > 0) {
		return flt(frm.__rfq_readable_rate_override);
	}
	if (flt(frm.doc.rfq_readable_exchange_rate) > 0) {
		return flt(frm.doc.rfq_readable_exchange_rate);
	}
	const internal_rate = flt(frm.doc.conversion_rate);
	return internal_rate > 0 ? 1 / internal_rate : 0;
}

function apply_rfq_readable_exchange_rate(frm) {
	const readable_value = flt(frm.doc.rfq_readable_exchange_rate);
	if (!readable_value || readable_value <= 0) return;
	const internal_rate = 1 / readable_value;
	frm.__rfq_readable_rate_override = readable_value;
	if (frm.fields_dict.conversion_rate && flt(frm.doc.conversion_rate) !== flt(internal_rate)) {
		frm.set_value("conversion_rate", internal_rate);
	}
	if (frm.fields_dict.plc_conversion_rate && flt(frm.doc.plc_conversion_rate) !== flt(internal_rate)) {
		frm.set_value("plc_conversion_rate", internal_rate);
	}
}

function render_rfq_readable_exchange_rate(frm) {
	if (!frm || !frm.fields_dict || !frm.fields_dict.currency) return;
	hide_rfq_internal_exchange_rate_fields(frm);
	get_rfq_company_currency(frm).then((company_currency) => {
		const rfq_currency = frm.doc.currency;
		const $wrapper = frm.fields_dict.currency.$wrapper;
		if (!$wrapper || !$wrapper.length) return;
		$wrapper.find(".vendor-rfq-readable-rate").remove();

		if (!rfq_currency || !company_currency || rfq_currency === company_currency) {
			frm.__rfq_readable_rate_override = null;
			return;
		}

		ensure_rfq_readable_exchange_rate(frm, company_currency);

		if (!document.getElementById("vendor-rfq-readable-rate-style")) {
			$(`<style id="vendor-rfq-readable-rate-style">
				.vendor-rfq-readable-rate {
					margin-top: 10px;
					background: #fff7d6;
					border: 1px solid #f1c40f;
					border-left: 5px solid #f39c12;
					border-radius: 6px;
					padding: 10px 12px;
					color: #5f4200;
				}
				.vendor-rfq-readable-rate label {
					display: block;
					font-weight: 700;
					margin-bottom: 6px;
				}
				.vendor-rfq-readable-rate input {
					max-width: 220px;
					background: #fff;
				}
				.vendor-rfq-readable-rate .guide-sub {
					display: block;
					font-size: 12px;
					color: #7a5a00;
					margin-top: 5px;
				}
			</style>`).appendTo("head");
		}

		const is_submitted = cint(frm.doc.docstatus) === 1;
		const readable_rate = get_rfq_readable_exchange_rate(frm);
		const $box = $(`
			<div class="vendor-rfq-readable-rate">
				<label>${__("Readable Exchange Rate")} (1 ${frappe.utils.escape_html(company_currency)} = ? ${frappe.utils.escape_html(rfq_currency)})</label>
				<input type="number" class="form-control readable-rate-input" step="0.000001" min="0">
				<span class="guide-sub"></span>
			</div>
		`);
		$box.find(".readable-rate-input")
			.val(readable_rate ? flt(readable_rate, 2) : "")
			.prop("disabled", is_submitted);
		$box.find(".guide-sub").text(
			__("ERPNext stores the reverse internally as 1 {0} = {1} {2}.", [
				rfq_currency,
				flt(frm.doc.conversion_rate || 0, 9),
				company_currency,
			])
		);
		$wrapper.append($box);
		$box.find(".readable-rate-input").on("change blur", function() {
			if (is_submitted) {
				render_rfq_readable_exchange_rate(frm);
				return;
			}
			const readable_value = flt($(this).val());
			if (!readable_value || readable_value <= 0) {
				frappe.msgprint(__("Enter a valid exchange rate greater than zero."));
				render_rfq_readable_exchange_rate(frm);
				return;
			}
			const internal_rate = 1 / readable_value;
			frm.__rfq_readable_rate_override = readable_value;
			const updates = [];
			if (frm.fields_dict.rfq_readable_exchange_rate) {
				updates.push(frm.set_value("rfq_readable_exchange_rate", readable_value));
			}
			if (frm.fields_dict.conversion_rate) {
				updates.push(frm.set_value("conversion_rate", internal_rate));
			}
			if (frm.fields_dict.plc_conversion_rate) {
				updates.push(frm.set_value("plc_conversion_rate", internal_rate));
			}
			Promise.all(updates).then(() => {
				render_rfq_readable_exchange_rate(frm);
			});
		});
	});
}

function ensure_rfq_readable_exchange_rate(frm, company_currency) {
	const readable_rate = flt(frm.doc.rfq_readable_exchange_rate);
	const internal_rate = flt(frm.doc.conversion_rate);
	if (!frm.doc.currency || !company_currency || frm.doc.currency === company_currency) return;
	if (readable_rate && readable_rate !== 1) return;
	if (internal_rate && internal_rate !== 1) {
		const readable_from_internal = 1 / internal_rate;
		frm.set_value("rfq_readable_exchange_rate", readable_from_internal);
		return;
	}
	fetch_rfq_readable_exchange_rate(frm, company_currency);
}

function fetch_rfq_readable_exchange_rate(frm, company_currency) {
	if (frm.__fetching_rfq_readable_exchange_rate) return;
	frm.__fetching_rfq_readable_exchange_rate = true;
	frappe.call({
		method: "erpnext.setup.utils.get_exchange_rate",
		args: {
			transaction_date: frm.doc.transaction_date || frappe.datetime.get_today(),
			from_currency: frm.doc.currency,
			to_currency: company_currency,
		},
		callback(r) {
			const internal_rate = flt(r.message);
			if (!internal_rate || internal_rate <= 0) return;
			const readable_rate = 1 / internal_rate;
			const updates = [];
			if (frm.fields_dict.rfq_readable_exchange_rate) {
				updates.push(frm.set_value("rfq_readable_exchange_rate", readable_rate));
			}
			if (frm.fields_dict.conversion_rate) {
				updates.push(frm.set_value("conversion_rate", internal_rate));
			}
			if (frm.fields_dict.plc_conversion_rate) {
				updates.push(frm.set_value("plc_conversion_rate", internal_rate));
			}
			Promise.all(updates).then(() => {
				hide_rfq_internal_exchange_rate_fields(frm);
				render_rfq_readable_exchange_rate(frm);
			});
		},
		always() {
			frm.__fetching_rfq_readable_exchange_rate = false;
		},
	});
}

function add_technical_evaluation_button(frm) {
	if (is_quotation_only_mode(frm)) {
		return;
	}
	frappe.call({
		method: "vendor_app.api.technical_evaluation.get_evaluation_dispatch_context",
		args: { rfq_name: frm.doc.name },
		callback(r) {
			const context = r.message || {};
			suppress_commercial_open_button_until_approved(frm, context);
			if (context.existing_evaluation) {
				frm.add_custom_button(__("Open My Evaluation"), () => {
					frappe.set_route("Form", "Vendor Technical Evaluation", context.existing_evaluation);
				}, __("Technical Evaluation"));
			}
			if (context.can_send_final_approval) {
				frm.add_custom_button(__("Send for Approval"), () => send_rfq_to_final_approval(frm), __("Technical Evaluation"));
			}
			if (context.pending_final_approval_evaluation) {
				frm.add_custom_button(__("Approve Technical Evaluation"), () => {
					open_rfq_final_approval_dialog(frm);
				}, __("Technical Evaluation"));
			}
			if (context.can_send) {
				frm.add_custom_button(__("Send for Evaluation"), () => open_send_for_evaluation_dialog(frm, context), __("Technical Evaluation"));
			}
		},
	});
}

function open_rfq_deadline_extension_dialog(frm) {
	const dialog = new frappe.ui.Dialog({
		title: __("Extend Submission Deadline"),
		fields: [
			{
				fieldname: "closing_date",
				fieldtype: "Date",
				label: __("New Closing Date"),
				reqd: 1,
				default: frm.doc.closing_date || frappe.datetime.get_today(),
			},
			{
				fieldname: "closing_time",
				fieldtype: "Time",
				label: __("New Closing Time"),
				reqd: 1,
				default: frm.doc.closing_time || "23:59:59",
			},
			{
				fieldname: "reason",
				fieldtype: "Small Text",
				label: __("Reason for Extension"),
				reqd: 1,
				description: __("This is written to the RFQ timeline for auditability."),
			},
		],
		primary_action_label: __("Update Deadline"),
		primary_action(values) {
			frappe.call({
				method: "vendor_app.api.rfq.extend_rfq_deadline",
				args: {
					rfq_name: frm.doc.name,
					closing_date: values.closing_date,
					closing_time: values.closing_time,
					reason: values.reason,
				},
				freeze: true,
				freeze_message: __("Updating RFQ submission deadline"),
				callback() {
					dialog.hide();
					frappe.show_alert({
						message: __("RFQ submission deadline updated"),
						indicator: "green",
					});
					frm.reload_doc();
				},
			});
		},
	});
	dialog.show();
}

function suppress_commercial_open_button_until_approved(frm, context) {
	if (context.can_open_commercial_bid) return;
	[0, 300, 800].forEach((delay) => {
		setTimeout(() => frm.remove_custom_button(__("Open Commercial Bids")), delay);
	});
}

function send_rfq_to_final_approval(frm) {
	frappe.confirm(__("Send completed technical evaluations for final approval? Evaluators will no longer revise scores unless an approver rejects the evaluation."), () => {
		frappe.call({
			method: "vendor_app.api.technical_evaluation.send_to_final_approval",
			args: { rfq_name: frm.doc.name },
			freeze: true,
			freeze_message: __("Sending for final technical approval"),
			callback() {
				frm.reload_doc();
			},
		});
	});
}

function open_rfq_final_approval_dialog(frm) {
	frappe.call({
		method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
		args: { rfq_name: frm.doc.name },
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
			render_rfq_final_approval_dialog(dialog, summary, frm);
		},
	});
}

function render_rfq_final_approval_dialog(dialog, summary, frm) {
	const evaluations = summary.evaluations || [];
	const actionRows = evaluations.map((row) => `
		<tr>
			<td>${frappe.utils.escape_html(row.name || "")}</td>
			<td>${frappe.utils.escape_html(row.evaluator_name || row.assigned_evaluator || "")}</td>
			<td>${frappe.utils.escape_html(row.workflow_state || "")}</td>
			<td>${frappe.utils.escape_html(row.evaluation_summary || "")}</td>
			<td>${frappe.utils.escape_html(row.approval_remarks || "")}</td>
		</tr>
	`).join("");
	const actionButtons = cint(summary.can_current_user_approve_any) ? `
		<div class="cp-console-modal-actions cp-console-modal-actions-left" style="margin-bottom: 12px;">
			<button class="btn btn-primary" type="button" data-rfq-technical-approval-action="approve">${__("Approve All")}</button>
			<button class="btn btn-default" type="button" data-rfq-technical-approval-action="reject">${__("Reject All")}</button>
		</div>
	` : "";

	dialog.fields_dict.body.$wrapper.html(`
		<div class="cp-console-kv" style="margin-bottom: 16px;">
			<div><dt>${__("RFQ")}</dt><dd>${frappe.utils.escape_html(summary.rfq_name || frm.doc.name)}</dd></div>
			<div><dt>${__("Threshold")}</dt><dd>${frappe.utils.escape_html(format_rfq_threshold(summary.threshold))}</dd></div>
			<div><dt>${__("Final Approval")}</dt><dd>${frappe.utils.escape_html(summary.all_approved ? __("Approved") : __("Pending"))}</dd></div>
		</div>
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
				<tbody>${actionRows || `<tr><td colspan="5" class="text-muted">${__("No evaluations found.")}</td></tr>`}</tbody>
			</table>
		</div>
	`);

	dialog.$wrapper.off("click.rfq-final-approval");
	dialog.$wrapper.on("click.rfq-final-approval", "[data-rfq-technical-approval-action]", (event) => {
		event.preventDefault();
		const $target = $(event.currentTarget);
		const action = $target.data("rfq-technical-approval-action");
		open_rfq_technical_approval_action_dialog(dialog, action, frm);
	});
}

function open_rfq_technical_approval_action_dialog(parentDialog, action, frm) {
	if (!action) return;
	const isApprove = action === "approve";
	const dialog = new frappe.ui.Dialog({
		title: isApprove ? __("Approve Technical Final Approval") : __("Reject Technical Final Approval"),
		fields: [{ fieldtype: "Small Text", fieldname: "remarks", label: __("Remarks") }],
		primary_action_label: isApprove ? __("Approve All") : __("Reject All"),
		primary_action(values) {
			frappe.call({
				method: `vendor_app.api.technical_evaluation.${isApprove ? "approve_final_approval" : "reject_final_approval"}`,
				args: { rfq_name: frm.doc.name, remarks: values.remarks },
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
						args: { rfq_name: frm.doc.name },
						callback(r) {
							render_rfq_final_approval_dialog(parentDialog, r.message || {}, frm);
							frm.reload_doc();
						},
					});
				},
			});
		},
	});
	dialog.show();
}

function format_rfq_threshold(value) {
	const number = Number(value || 0);
	return `${number.toFixed(number % 1 ? 2 : 0)}%`;
}

function open_send_for_evaluation_dialog(frm, context) {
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
			const selected = get_selected_evaluators(dialog);
			if (!selected.length) {
				frappe.msgprint({ message: __("Select at least one evaluator."), indicator: "orange" });
				return;
			}
			frappe.call({
				method: "vendor_app.api.technical_evaluation.send_for_evaluation_with_committee",
				args: {
					rfq_name: frm.doc.name,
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
	dialog.fields_dict.evaluators_html.$wrapper.html(render_evaluator_checklist(evaluators));
	if (!evaluators.length) {
		dialog.disable_primary_action();
	}
}

function render_evaluator_checklist(evaluators) {
	if (!evaluators.length) {
		return `<div class="text-muted">${__("No enabled users have the Vendor Technical Evaluator role.")}</div>`;
	}
	return `
		<div class="form-group">
			<label class="control-label">${__("Evaluators")}</label>
			<div class="rfq-evaluator-list">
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

function get_selected_evaluators(dialog) {
	return dialog.fields_dict.evaluators_html.$wrapper
		.find("[data-evaluator-user]:checked")
		.map((index, element) => $(element).data("evaluator-user"))
		.get();
}
