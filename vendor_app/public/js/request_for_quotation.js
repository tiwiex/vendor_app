frappe.ui.form.on('Request for Quotation', {
	refresh: function(frm) {
		// Show Unseal button for Vendor Bid Unsealer or System Manager
		if (!frm.doc.__islocal && (frappe.user.has_role('Vendor Bid Unsealer') || frappe.user.has_role('System Manager'))) {
			
			// Only show if not fully unsealed yet
			if (!frm.doc.unsealed) {
				
				// Check if current user has already unsealed
				let user_already_unsealed = (frm.doc.unsealed_by || []).some(row => row.unsealed_by === frappe.session.user);
				
				if (!user_already_unsealed) {
					frm.add_custom_button(__('Unseal RFQ'), function() {
						frappe.confirm(__('Are you sure you want to unseal this RFQ? This action will be logged.'), function() {
							frappe.call({
								method: 'vendor_app.api.quotation.unseal_rfq',
								args: {
									rfq_name: frm.doc.name
								},
								freeze: true,
								callback: function(r) {
									if (!r.exc) {
										frappe.msgprint(r.message);
										frm.reload_doc();
									}
								}
							});
						});
					}).addClass('btn-primary');
				}
			}
		}
	}
});