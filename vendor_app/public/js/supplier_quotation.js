frappe.ui.form.on('Supplier Quotation', {
	refresh: function(frm) {
		handle_sealed_bid_visibility(frm);

		// Add link to RFQ for easy reference
		const rfq_item = (frm.doc.items || []).find(item => item.request_for_quotation);
		if (rfq_item && rfq_item.request_for_quotation) {
			frm.add_custom_button(__('View RFQ'), function() {
				frappe.set_route('Form', 'Request for Quotation', rfq_item.request_for_quotation);
			}, __('Request for Quotation'));
		}

		// Add direct download links to document tables for one-click download
		const grid_fields = ['technical_bid_docs', 'commercial_bid_docs'];
		grid_fields.forEach(grid_field => {
			const field = frm.get_field(grid_field);
			if (field && field.grid) {
				const grid = field.grid;
				grid.update_docfield_property('file_url', 'formatter', function(value, df, options, doc) {
					if (value) {
						const filename = doc.document_name || value.split('/').pop();
						// event.stopPropagation() is crucial to prevent the grid row click event
						return `<a href="${value}" target="_blank" download="${filename}" onclick="event.stopPropagation();">
							<i class="fa fa-download" style="margin-right: 5px;"></i> ${filename}
						</a>`;
					}
					return "";
				});
				grid.refresh();
			}
		});
	},

	workflow_state: function(frm) {
		// When workflow state changes, trigger a form refresh to update UI elements
		console.log("Vendor App: Workflow state changed to", frm.doc.workflow_state, ". Refreshing form.");
		frm.refresh();
	}
});

function handle_sealed_bid_visibility(frm) {
	// Only apply visibility rules for submitted documents with a workflow state
	if (frm.doc.docstatus !== 1 || !frm.doc.workflow_state) return;

	const state = frm.doc.workflow_state;
	
	// Default: Show everything
	let show_technical = true;
	let show_commercial = true;
	
	console.log('Vendor App: Handling visibility for state:', state);

	// Define visibility based on state
	if (state === 'Sealed') {
		show_technical = false;
		show_commercial = false;
		frm.dashboard.add_indicator(__('Sealed Bid - Contents Hidden'), 'green');
	} else if (state === 'Technical Opened') {
		show_technical = true;
		show_commercial = false;
		frm.dashboard.add_indicator(__('Technical Bid Opened - Commercial Hidden'), 'blue');
	} else if (state === 'Commercial Opened') {
		show_technical = true;
		show_commercial = true;
	}
	
	console.log('Vendor App: Show Technical:', show_technical, 'Show Commercial:', show_commercial);

	// Toggle Technical Documents
	frm.toggle_display('technical_bid_docs', show_technical);
	
	// Toggle Commercial Documents & Pricing
	// We hide the entire Items table and all financial totals
	frm.toggle_display('commercial_bid_docs', show_commercial);
	frm.toggle_display('items', show_commercial);
	frm.toggle_display('taxes_and_charges', show_commercial);
	frm.toggle_display('terms', show_commercial);
	
	// Hide standard total fields
	const total_fields = ['total', 'net_total', 'grand_total', 'base_grand_total', 
		'base_total', 'base_net_total', 'rounded_total', 'in_words', 'discount_amount',
		'taxes_and_charges_added', 'taxes_and_charges_deducted', 'total_taxes_and_charges',
		'base_taxes_and_charges_added', 'base_taxes_and_charges_deducted', 'base_total_taxes_and_charges'];
	
	total_fields.forEach(field => {
		frm.toggle_display(field, show_commercial);
	});
}