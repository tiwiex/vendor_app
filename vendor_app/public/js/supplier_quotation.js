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
						const encoded_url = encodeURIComponent(value);
						const encoded_filename = encodeURIComponent(filename);
						return `<a href="#" onclick="event.preventDefault(); event.stopPropagation(); window.vendor_app_open_file_dialog(decodeURIComponent('${encoded_url}'), decodeURIComponent('${encoded_filename}'));" style="text-decoration: none;">
							<i class="fa fa-file" style="margin-right: 5px;"></i> ${filename}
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
		'base_taxes_and_charges_added', 'base_taxes_and_charges_deducted', 'base_total_taxes_and_charges',
		'total_qty', 'total_net_weight', 'base_discount_amount', 'additional_discount_percentage', 'apply_discount_on',
		'rounding_adjustment', 'base_rounding_adjustment'];
	
	total_fields.forEach(field => {
		frm.toggle_display(field, show_commercial);
	});
}

window.vendor_app_open_file_dialog = function(url, filename) {
	// Escape for JS string context (single quotes)
	const js_safe_url = url.replace(/'/g, "\\'");
	// Escape for HTML attribute context (double quotes)
	const html_safe_filename = filename.replace(/"/g, "&quot;");
	// Escape for HTML content (tags)
	const display_filename = filename.replace(/</g, "&lt;").replace(/>/g, "&gt;");

	let d = new frappe.ui.Dialog({
		title: __('File Actions'),
		size: 'small',
		fields: [
			{
				fieldtype: 'HTML',
				fieldname: 'actions',
				options: `
					<div style="text-align: center; padding: 10px;">
						<div style="margin-bottom: 15px; font-weight: 500;">${display_filename}</div>
						<div class="row" style="margin: 0;">
							<div class="col-xs-6" style="padding-right: 5px;">
								<button class="btn btn-default btn-block" onclick="window.open('${js_safe_url}', '_blank'); cur_dialog.hide();">
									<i class="fa fa-external-link"></i> ${__('Open')}
								</button>
							</div>
							<div class="col-xs-6" style="padding-left: 5px;">
								<a href="${url}" download="${html_safe_filename}" class="btn btn-primary btn-block" onclick="cur_dialog.hide();">
									<i class="fa fa-download"></i> ${__('Download')}
								</a>
							</div>
						</div>
					</div>
				`
			}
		]
	});
	d.show();
};