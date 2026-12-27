const REQUISITION_SERIES = "REQ-.YYYY.-";

frappe.ui.form.on("Material Request", {
	onload(frm) {
		apply_requisition_form(frm);
	},
	refresh(frm) {
		apply_requisition_form(frm);
		frappe.after_ajax(() => apply_requisition_form(frm));
		setTimeout(() => apply_requisition_form(frm), 0);
		setTimeout(() => apply_requisition_form(frm), 300);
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
