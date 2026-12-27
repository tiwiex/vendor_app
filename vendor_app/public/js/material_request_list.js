(() => {
	const existing = frappe.listview_settings["Material Request"] || {};
	const previousOnload = existing.onload;

	frappe.listview_settings["Material Request"] = Object.assign(existing, {
		onload(listview) {
			if (previousOnload) previousOnload(listview);
			listview.page.set_title(__("Requisition"));
		},
	});
})();
