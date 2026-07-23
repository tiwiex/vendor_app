frappe.ui.form.on('Supplier Quotation', {
	refresh: function(frm) {
		// Add link to RFQ for easy reference.
		const rfq_item = (frm.doc.items || []).find(item => item.request_for_quotation);
		if (rfq_item && rfq_item.request_for_quotation) {
			frm.add_custom_button(__('View RFQ'), function() {
				frappe.set_route('Form', 'Request for Quotation', rfq_item.request_for_quotation);
			}, __('Request for Quotation'));
		}

		// Add direct download links to document tables for one-click download.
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
	}
});

window.vendor_app_open_file_dialog = function(url, filename) {
	const js_safe_url = url.replace(/'/g, "\\'");
	const html_safe_filename = filename.replace(/"/g, "&quot;");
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
