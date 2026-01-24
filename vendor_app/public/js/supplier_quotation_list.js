// Supplier Quotation List View Configuration
// This customizes the list view to show workflow state properly

console.log("Vendor App: Loading Supplier Quotation List Settings");

frappe.listview_settings['Supplier Quotation'] = {
	add_fields: ['workflow_state', 'docstatus', 'currency', 'grand_total', 'base_grand_total'],
	
	refresh: function(listview) {
		// Ensure we unbind previous events to avoid duplicates
		if (listview.page && listview.page.wrapper) {
			listview.page.wrapper.off('render-complete.vendor_app');
			
			// Bind to render-complete to handle pagination and filters
			listview.page.wrapper.on('render-complete.vendor_app', function() {
				mask_sealed_bids(listview);
			});
		}
		
		// Also run immediately in case render is already done
		mask_sealed_bids(listview);
	},

	onload: function(listview) {
		mask_sealed_bids(listview);
	},
	
	get_indicator: function(doc) {
		// Use workflow_state for status indication
		if (doc.workflow_state) {
			if (doc.workflow_state === 'Draft') {
				return [__('Draft'), 'gray', 'workflow_state,=,Draft'];
			} else if (doc.workflow_state === 'Sealed') {
				return [__('Sealed'), 'green', 'workflow_state,=,Sealed'];
			} else if (doc.workflow_state === 'Technical Opened') {
				return [__('Technical Opened'), 'blue', 'workflow_state,=,Technical Opened'];
			} else if (doc.workflow_state === 'Commercial Opened') {
				return [__('Commercial Opened'), 'orange', 'workflow_state,=,Commercial Opened'];
			}
		}
		
		// Fall back to docstatus if no workflow_state
		if (doc.docstatus == 1) {
			return [__('Submitted'), 'blue', 'docstatus,=,1'];
		} else if (doc.docstatus == 2) {
			return [__('Cancelled'), 'red', 'docstatus,=,2'];
		}
		
		// Default fallback to ensure a valid return value
		return [__('Draft'), 'gray', 'docstatus,=,0'];
	}
};

function mask_sealed_bids(listview) {
	if (!listview || !listview.$result || !listview.data) return;

	listview.$result.find('.list-row').each(function() {
		var $row = $(this);
		var name = $row.attr('data-name');
		var doc = listview.data.find(d => d.name === name);
		
		// If submitted and not Commercial Opened, mask the totals
		if (doc && doc.docstatus == 1 && ['Sealed', 'Technical Opened'].includes(doc.workflow_state)) {
			const sealed_html = `<span style="color: #8d99a6; font-style: italic;">${__('Sealed')}</span>`;
			
			// Mask Grand Total and Base Grand Total
			$row.find('[data-fieldname="grand_total"]').html(sealed_html);
			$row.find('[data-fieldname="base_grand_total"]').html(sealed_html);
		}
	});
}
