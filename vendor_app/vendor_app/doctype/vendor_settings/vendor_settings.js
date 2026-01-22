// Copyright (c) 2026, Vendor App and contributors
// For license information, please see license.txt

frappe.ui.form.on('Vendor Settings', {
	refresh: function(frm) {
		// Button added directly to the top bar (no group)
		frm.add_custom_button(__('Clear Procurement Data'), function() {
			frappe.confirm(
				__('Are you sure you want to delete ALL Request for Quotations, Supplier Quotations, and Unseal Logs? This cannot be undone.'),
				function() {
					frappe.call({
						method: 'vendor_app.utils.maintenance.clear_procurement_data',
						freeze: true,
						callback: function(r) {
							if (!r.exc) {
								frappe.msgprint(r.message);
							}
						}
					});
				}
			);
		});
	}
});