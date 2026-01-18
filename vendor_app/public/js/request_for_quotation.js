// Client script for Request for Quotation customizations
frappe.ui.form.on('Request for Quotation', {
	setup: function(frm) {
		// Set currency filter to only show enabled currencies
		frm.set_query("currency", function() {
			return {
				filters: {
					"enabled": 1
				}
			};
		});
	},
	
	onload: function(frm) {
		// Set default currency from company if not set
		if (!frm.doc.currency && frm.doc.company) {
			frappe.db.get_value('Company', frm.doc.company, 'default_currency', function(r) {
				if (r && r.default_currency) {
					frm.set_value('currency', r.default_currency);
					frm.set_value('conversion_rate', 1.0);
				}
			});
		}
		
		// Set default conversion_rate if not set
		if (!frm.doc.conversion_rate) {
			frm.set_value('conversion_rate', 1.0);
		}
	},
	
	company: function(frm) {
		// Update currency when company changes
		if (frm.doc.company && !frm.doc.currency) {
			frappe.db.get_value('Company', frm.doc.company, 'default_currency', function(r) {
				if (r && r.default_currency) {
					frm.set_value('currency', r.default_currency);
					frm.set_value('conversion_rate', 1.0);
				}
			});
		}
	},
	
	currency: function(frm) {
		// When currency changes, set conversion rate to 1.0
		// For RFQ, we don't need actual conversion rates
		if (frm.doc.currency && !frm.doc.conversion_rate) {
			frm.set_value('conversion_rate', 1.0);
		}
	},
	
	refresh: function(frm) {
		// Ensure conversion_rate is always set
		if (frm.doc.currency && !frm.doc.conversion_rate) {
			frm.set_value('conversion_rate', 1.0);
		}
		
		// Highlight currency field if not set
		if (!frm.doc.currency && !frm.is_new()) {
			frappe.msgprint({
				title: __('Currency Required'),
				indicator: 'orange',
				message: __('Please set a currency for this RFQ. All supplier quotations will use this currency.')
			});
			frm.scroll_to_field('currency');
		}
		
		// Show info message about currency
		if (frm.doc.currency && frm.doc.docstatus === 0) {
			frm.dashboard.add_comment(__('All suppliers will submit quotations in {0}', [frm.doc.currency]), 'blue', true);
		}
	}
});

