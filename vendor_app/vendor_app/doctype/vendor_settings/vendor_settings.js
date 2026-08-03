// Copyright (c) 2026, Vendor App and contributors
// For license information, please see license.txt

frappe.ui.form.on('Vendor Settings', {
	refresh: function(frm) {
		style_vendor_access_control_grids(frm);
		render_vendor_role_guide(frm);

		frm.add_custom_button(__('Create Roles & Load Console Permissions'), function() {
			frappe.call({
				method: 'vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.setup_vendor_access_control',
				freeze: true,
				freeze_message: __('Creating roles and loading console permissions...'),
				callback: function(r) {
					if (!r.exc) {
						frappe.msgprint((r.message && r.message.message) || __('Vendor access control setup complete.'));
						frm.reload_doc();
					}
				}
			});
		});

		frm.add_custom_button(__('Refresh Vendor Console Users'), function() {
			if (frm.is_dirty()) {
				frappe.msgprint(__('Please save or discard your current edits before refreshing console users.'));
				return;
			}
			frappe.call({
				method: 'vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.sync_vendor_console_users',
				args: { add_only: 1 },
				freeze: true,
				freeze_message: __('Refreshing vendor console users...'),
				callback: function(r) {
					const added = (r.message || {}).added || 0;
					frappe.show_alert({ message: added ? __('Vendor console users refreshed.') : __('Vendor console user list is already up to date.'), indicator: 'green' });
					frm.reload_doc();
				}
			});
		});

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

function style_vendor_access_control_grids(frm) {
	if (!document.getElementById('vendor-access-control-grid-style')) {
		$(`<style id="vendor-access-control-grid-style">
			.vendor-access-grid .grid-heading-row,
			.vendor-access-grid .grid-row:nth-child(even) { background: #f2f8fb; }
			.vendor-access-grid .grid-row:hover { background: #e7f2f7; }
			.vendor-access-grid .grid-body { border: 1px solid #d7e6ef; border-radius: 8px; overflow: hidden; }
		</style>`).appendTo('head');
	}
	['console_permissions', 'user_role_access'].forEach((fieldname) => {
		const grid = frm.get_field(fieldname);
		if (grid && grid.$wrapper) grid.$wrapper.addClass('vendor-access-grid');
	});
}

function render_vendor_role_guide(frm) {
	const field = frm.get_field('role_guide_html');
	if (!field) return;
	const roles = [
		['Vendor C&P Officer', 'Creates and manages RFQs, suppliers, and portal-user setup where the permission matrix allows it.'],
		['Vendor Evaluator', 'Reviews supplier quotations and supplier information without automatically getting setup powers.'],
		['Vendor Bid Opening Committee', 'Receives bid-opening tasks and participates in technical/commercial opening.'],
		['Vendor Bid Unsealer', 'Operational bid-opening helper role for controlled bid unsealing.'],
		['Vendor User Switcher', 'Can use C&P Console switch-user testing when enabled.'],
		['Requisition Approver', 'Reviews submitted procurement requisitions before C&P converts them to RFQs.'],
		['Vendor Registration Approver', 'Approves or rejects vendor registrations and issues Supplier portal access.']
	];
	field.$wrapper.html(`
		<div class="vendor-role-guide">
			<table class="table table-bordered">
				<thead><tr><th>${__('Role')}</th><th>${__('Purpose')}</th></tr></thead>
				<tbody>${roles.map(([role, purpose]) => `<tr><td><strong>${frappe.utils.escape_html(role)}</strong></td><td>${frappe.utils.escape_html(__(purpose))}</td></tr>`).join('')}</tbody>
			</table>
			<p class="text-muted small">${__('Console Permissions controls what each role can see or do in C&P Console. User Role Access assigns the supporting vendor roles to users and is applied when Vendor Settings is saved.')}</p>
		</div>
	`);
}
