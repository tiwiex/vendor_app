// Supplier Quotation List View Configuration
// This customizes the list view to show workflow state properly

frappe.listview_settings['Supplier Quotation'] = {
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
		if (doc.docstatus === 1) {
			return [__('Submitted'), 'blue', 'docstatus,=,1'];
		} else if (doc.docstatus === 0) {
			return [__('Draft'), 'gray', 'docstatus,=,0'];
		} else if (doc.docstatus === 2) {
			return [__('Cancelled'), 'red', 'docstatus,=,2'];
		}
	}
};


