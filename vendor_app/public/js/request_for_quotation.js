frappe.ui.form.on('Request for Quotation', {
	onload: function(frm) {
		if (frm.is_new() && !frm.doc.total_unsealers) {
			frappe.db.get_single_value('Vendor Settings', 'number_of_unsealers').then(val => {
				if (val) frm.set_value('total_unsealers', val);
			});
		}
	},

	refresh: function(frm) {
		// Status Indicator
		if (frm.doc.workflow_state) {
			let color = frm.doc.workflow_state === 'Technical Opened' ? 'blue' : 'green';
			if (frm.doc.workflow_state === 'Commercial Opened') color = 'orange';
			frm.dashboard.add_indicator(__(frm.doc.workflow_state), color);
		} else if (frm.doc.unsealed) {
			frm.dashboard.add_indicator(__('Unsealed'), 'green');
		} else if (frm.doc.unseal_count > 0) {
			let msg = __('Partially Unsealed ({0}/{1})', [frm.doc.unseal_count, frm.doc.total_unsealers || 1]);
			frm.dashboard.add_indicator(msg, 'orange');
		} else {
			frm.dashboard.add_indicator(__('Sealed'), 'red');
		}

		// Show Unseal button for Vendor Bid Unsealer or System Manager
		if (!frm.doc.__islocal && (frappe.user.has_role('Vendor Bid Unsealer') || frappe.user.has_role('System Manager'))) {
			
			// Only show if not fully unsealed yet
			if (!frm.doc.unsealed) {
				
				// Check if current user has already unsealed (via API check or local check if we loaded logs)
				// Since we moved to a separate doctype, we can't easily check child table.
				// We will rely on the API to throw a message if they try again, 
				// OR we can do a quick call. For now, let's show the button and let API handle duplicate check.
				// Ideally, we could fetch this status, but to keep it simple:
				
				// We can check if the button should be visible by calling a check method, 
				// but standard practice is to let them click and see "Already unsealed".
				// However, to be cleaner, we can check db.exists in python or just let it be.
					frm.add_custom_button(__('Technical Bid Opening'), function() {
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
			} else if (frm.doc.workflow_state === 'Technical Opened') {
				// Show Commercial Bid Opening button
				frm.add_custom_button(__('Commercial Bid Opening'), function() {
					frappe.confirm(__('Are you sure you want to open the Commercial Bids? This will make pricing visible to evaluators.'), function() {
						frappe.call({
							method: 'vendor_app.api.quotation.open_commercial_bid',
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
});