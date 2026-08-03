frappe.ui.form.on("Vendor Registration", {
	refresh(frm) {
		if (frm.is_new()) return;
		render_review_summary(frm);
		add_review_actions(frm);
	},

	before_workflow_action(frm) {
		if (frm.selected_workflow_action === "Approve") {
			return accept_attached_requirements_for_workflow(frm);
		}
	},
});

function render_review_summary(frm) {
	const requirements = frm.doc.requirements || [];
	const pendingRequired = requirements.filter((row) => row.is_required && !["Accepted", "Waived"].includes(row.review_status));
	const rejected = requirements.filter((row) => row.review_status === "Rejected");
	const accepted = requirements.filter((row) => row.review_status === "Accepted").length;
	const waived = requirements.filter((row) => row.review_status === "Waived").length;
	const html = `
		<div class="vendor-registration-review-box">
			<div><strong>${__("Review Status")}</strong><span>${frappe.utils.escape_html(frm.doc.status || "Pending Review")}</span></div>
			<div><strong>${__("Accepted")}</strong><span>${accepted}</span></div>
			<div><strong>${__("Waived")}</strong><span>${waived}</span></div>
			<div><strong>${__("Open Required")}</strong><span>${pendingRequired.length}</span></div>
			${rejected.length ? `<p>${__("Rejected requirements must be corrected, accepted, or waived before approval.")}</p>` : ""}
		</div>`;
	frm.dashboard.set_headline(html);
	frm.dashboard.set_indicator(__(frm.doc.status || "Pending Review"), status_color(frm.doc.status));
}

function add_review_actions(frm) {
	if (frm.doc.status !== "Approved") {
		setTimeout(() => add_registration_action_fallbacks(frm), 500);
	}
}

function add_registration_action_fallbacks(frm) {
	if (!frm || frm.is_new() || frm.doc.__unsaved) return;
	if (frm.doc.status !== "Approved") {
		frm.add_custom_button(__("Accept All Attached"), () => accept_all_attached(frm), __("Actions"));
		frm.add_custom_button(__("Resend Approval Request"), () => resend_approval_request(frm), __("Actions"));
	}
	if (frm.doc.status === "Pending Review" && can_approve_registration()) {
		frm.add_custom_button(__("Approve"), () => approve_registration(frm), __("Actions"));
		frm.add_custom_button(__("Reject"), () => reject_registration(frm), __("Actions"));
	}
}

function can_approve_registration() {
	return frappe.session.user === "Administrator"
		|| frappe.user_roles.includes("System Manager")
		|| frappe.user_roles.includes("Vendor Registration Approver");
}

function approve_registration(frm) {
	ensure_requirements_ready_for_approval(frm).then(() => {
		frappe.confirm(
			__("Approve this registration, create the Supplier if needed, and issue portal access?"),
			() => frappe.call({
				method: "vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.approve_registration",
				args: { name: frm.doc.name },
				freeze: true,
				freeze_message: __("Approving registration..."),
				callback: () => frm.reload_doc(),
			})
		);
	});
}

function accept_attached_requirements_for_workflow(frm) {
	const blockers = (frm.doc.requirements || []).filter((row) => row.is_required && !["Accepted", "Waived"].includes(row.review_status));
	if (!blockers.length) return Promise.resolve();
	const withoutAttachment = blockers.filter((row) => !row.attachment);
	if (withoutAttachment.length) {
		frappe.throw({
			title: __("Requirements Still Open"),
			message: withoutAttachment.map((row) => frappe.utils.escape_html(row.requirement)).join("<br>"),
		});
	}
	(blockers || []).forEach((row) => {
		if (row.attachment) {
			row.review_status = "Accepted";
		}
	});
	return frappe.xcall("vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.accept_attached_requirements", {
		name: frm.doc.name,
	});
}

function ensure_requirements_ready_for_approval(frm) {
	const blockers = (frm.doc.requirements || []).filter((row) => row.is_required && !["Accepted", "Waived"].includes(row.review_status));
	if (!blockers.length) return Promise.resolve();
	const withoutAttachment = blockers.filter((row) => !row.attachment);
	if (withoutAttachment.length) {
		frappe.throw({
			title: __("Requirements Still Open"),
			message: withoutAttachment.map((row) => frappe.utils.escape_html(row.requirement)).join("<br>"),
		});
	}
	return new Promise((resolve, reject) => {
		frappe.confirm(
			__("All open required items have attachments. Accept these attached requirements and continue approval?"),
			() => frappe.call({
				method: "vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.accept_attached_requirements",
				args: { name: frm.doc.name },
				freeze: true,
				freeze_message: __("Accepting attached requirements..."),
				callback: () => resolve(),
				error: reject,
			}),
			() => reject()
		);
	});
}

function reject_registration(frm) {
	frappe.prompt(
		[{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }],
		(values) => frappe.call({
			method: "vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.reject_registration",
			args: { name: frm.doc.name, reason: values.reason },
			freeze: true,
			freeze_message: __("Rejecting registration..."),
			callback: () => frm.reload_doc(),
		}),
		__("Reject Registration"),
		__("Reject")
	);
}

function accept_all_attached(frm) {
	frappe.call({
		method: "vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.accept_attached_requirements",
		args: { name: frm.doc.name },
		freeze: true,
		freeze_message: __("Accepting attached requirements..."),
		callback: () => frm.reload_doc(),
	});
}

function resend_approval_request(frm) {
	frappe.call({
		method: "vendor_app.vendor_app.doctype.vendor_registration.vendor_registration.resend_approval_request",
		args: { name: frm.doc.name },
		freeze: true,
		freeze_message: __("Sending approval request..."),
		callback: () => frappe.show_alert({ message: __("Approval request sent"), indicator: "green" }),
	});
}

function status_color(status) {
	return {
		"Approved": "green",
		"Rejected": "red",
		"Pending Review": "orange",
		"Draft": "gray",
	}[status] || "orange";
}
