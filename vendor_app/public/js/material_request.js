const REQUISITION_SERIES = "REQ-.YYYY.-";

frappe.ui.form.on("Material Request", {
	onload(frm) {
		apply_requisition_form(frm);
		open_returned_requisition_amendment(frm);
	},
	refresh(frm) {
		apply_requisition_form(frm);
		frappe.after_ajax(() => apply_requisition_form(frm));
		setTimeout(() => apply_requisition_form(frm), 0);
		setTimeout(() => apply_requisition_form(frm), 300);
		set_requisition_department(frm);
		show_returned_requisition_reason(frm);
		open_returned_requisition_amendment(frm);
	},
});

function apply_requisition_form(frm) {
	if (frm.is_new() && (!frm.doc.naming_series || frm.doc.naming_series === "MAT-MR-.YYYY.-")) {
		frm.set_value("naming_series", REQUISITION_SERIES);
	}

	const title = frm.is_new() ? __("New Requisition") : `${__("Requisition")} ${frm.doc.name}`;
	frm.page.set_title(title);
	if (frm.page.set_title_sub) {
		frm.page.set_title_sub(__("Requisition"));
	}
}

function show_returned_requisition_reason(frm) {
	if (frm.doc.docstatus !== 0 || !frm.doc.custom_requisition_return_reason) return;
	frm.dashboard.set_headline(
		__("Returned for correction: {0}", [frm.doc.custom_requisition_return_reason])
	);
}

function open_returned_requisition_amendment(frm) {
	if (frm.is_new() || frm.__opening_returned_amendment) return;
	const returned = frm.doc.custom_requisition_approval_state === "Returned";
	const cancelledReturned = frm.doc.docstatus === 2 && (!frm.doc.custom_requisition_approval_state || returned);
	const submittedReturned = frm.doc.docstatus === 1 && returned;
	if (!cancelledReturned && !submittedReturned) return;
	frm.__opening_returned_amendment = true;
	frappe.call({
		method: "vendor_app.api.console.get_open_requisition_name",
		args: { name: frm.doc.name },
		callback(r) {
			const openName = r.message;
			if (openName && openName !== frm.doc.name) {
				frappe.set_route("Form", "Material Request", openName);
				return;
			}
			frm.__opening_returned_amendment = false;
		},
		error() {
			frm.__opening_returned_amendment = false;
		},
	});
}

function set_requisition_department(frm) {
	if (!frm.is_new() || frm.doc.department) return;
	frappe.call({
		method: "vendor_app.utils.requisition_access.get_employee_department",
		callback(r) {
			if (r.message) frm.set_value("department", r.message);
		},
	});
}
