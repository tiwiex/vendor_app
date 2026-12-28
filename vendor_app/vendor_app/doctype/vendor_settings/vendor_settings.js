// Copyright (c) 2026, Vendor App and contributors
// For license information, please see license.txt

frappe.ui.form.on("Vendor Settings", {
	refresh(frm) {
		style_vendor_access_control_grids(frm);
		render_vendor_role_guide(frm);
		if (!frm.is_dirty() && !frm._vendor_console_users_synced) {
			sync_vendor_console_users(frm, true);
		}
		render_vendor_access_summary(frm);
		render_supplier_portal_access(frm);

		frm.add_custom_button(__("Create Roles & Load Console Permissions"), function() {
			frappe.call({
				method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.setup_vendor_access_control",
				freeze: true,
				freeze_message: __("Creating roles and loading console permissions..."),
				callback(r) {
					if (!r.exc) {
						frappe.msgprint((r.message && r.message.message) || __("Vendor access control setup complete."));
						frm.reload_doc();
					}
				},
			});
		});

		frm.add_custom_button(__("Refresh Vendor Console Users"), function() {
			sync_vendor_console_users(frm, false);
		});

		frm.add_custom_button(__("Restore Vendor Test Users"), function() {
			restore_vendor_test_users(frm);
		});

		frm.add_custom_button(__("Create Portal Users From Supplier Emails"), function() {
			frappe.confirm(
				__("Create or link Website Users for active suppliers that already have a usable email address?"),
				() => {
					frappe.call({
						method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.create_portal_users_from_supplier_emails",
						freeze: true,
						freeze_message: __("Creating supplier portal users..."),
						callback(r) {
							if (!r.exc) {
								frappe.msgprint(__("Supplier portal user update finished."));
								render_supplier_portal_access(frm);
								render_vendor_access_summary(frm);
							}
						},
					});
				}
			);
		});

		frm.add_custom_button(__("Clear Procurement Data"), function() {
			frappe.confirm(
				__("Are you sure you want to delete ALL Request for Quotations, Supplier Quotations, and Unseal Logs? This cannot be undone."),
				function() {
					frappe.call({
						method: "vendor_app.utils.maintenance.clear_procurement_data",
						freeze: true,
						callback(r) {
							if (!r.exc) {
								frappe.msgprint(r.message);
							}
						},
					});
				}
			);
		});
	},

	refresh_access_summary(frm) {
		render_vendor_access_summary(frm);
	},

	refresh_supplier_portal_access(frm) {
		render_supplier_portal_access(frm);
	},

	restore_vendor_test_users(frm) {
		restore_vendor_test_users(frm);
	},
});

function sync_vendor_console_users(frm, quiet) {
	if (frm.is_dirty()) {
		frappe.msgprint(__("Please save or discard your current edits before refreshing console users."));
		return;
	}
	if (frm._vendor_console_users_syncing) {
		return;
	}
	frm._vendor_console_users_syncing = true;
	return frappe.call({
		method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.sync_vendor_console_users",
		args: { add_only: 1 },
		callback(r) {
			frm._vendor_console_users_syncing = false;
			frm._vendor_console_users_synced = true;
			const data = r.message || {};
			if (data.added || data.changed) {
				frm.reload_doc();
				return;
			}
			if (!quiet) {
				frappe.show_alert({
					message: __("Vendor console user list is already up to date."),
					indicator: "green",
				});
			}
		},
		error() {
			frm._vendor_console_users_syncing = false;
		},
	});
}

function restore_vendor_test_users(frm) {
	frappe.prompt(
		[
			{
				fieldname: "password",
				fieldtype: "Password",
				label: __("Test User Password"),
				reqd: 1,
				description: __("This password is applied to the restored supplier portal and C&P console test users. It is not stored in Vendor Settings."),
			},
		],
		(values) => {
			frappe.call({
				method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.restore_vendor_test_users",
				args: { password: values.password },
				freeze: true,
				freeze_message: __("Restoring vendor test users..."),
				callback(r) {
					if (r.exc) {
						return;
					}
					const data = r.message || {};
					frappe.msgprint(
						__(
							"Vendor test users are ready.<br>Created: {0}<br>Updated: {1}",
							[(data.created || []).length, (data.updated || []).length]
						)
					);
					frm.reload_doc();
				},
			});
		},
		__("Restore Vendor Test Users"),
		__("Restore")
	);
}

function style_vendor_access_control_grids(frm) {
	if (!document.getElementById("vendor-access-control-grid-style")) {
		$(`<style id="vendor-access-control-grid-style">
			.vendor-access-grid .grid-heading-row,
			.vendor-access-grid .grid-row:nth-child(even) { background: #f2f8fb; }
			.vendor-access-grid .grid-row:hover { background: #e7f2f7; }
			.vendor-access-grid .grid-body { border: 1px solid #d7e6ef; border-radius: 8px; overflow: hidden; }
		</style>`).appendTo("head");
	}
	["console_permissions", "user_role_access"].forEach((fieldname) => {
		const grid = frm.get_field(fieldname);
		if (grid && grid.$wrapper) grid.$wrapper.addClass("vendor-access-grid");
	});
}

function render_vendor_role_guide(frm) {
	const field = frm.get_field("role_guide_html");
	if (!field) return;
	const roles = [
		["C&P Admin", "Manages C&P setup, roles, and procurement records across departments."],
		["C&P Requisition", "Creates and follows requisitions for the employee's department only."],
		["C&P Approver", "Reviews submitted procurement requisitions before C&P converts them to RFQs."],
		["C&P Officer", "Creates and manages RFQs, suppliers, and portal-user setup where the permission matrix allows it."],
		["C&P Evaluator", "Reviews supplier quotations and supplier information without automatically getting setup powers."],
		["C&P Committee", "Receives bid-opening tasks and participates in technical/commercial opening."],
		["C&P Unsealer", "Operational bid-opening helper role for controlled bid unsealing."],
		["C&P Switcher", "Can use C&P Console switch-user testing when enabled."],
		["C&P Registration Approver", "Approves or rejects vendor registrations and issues Supplier portal access."],
	];
	field.$wrapper.html(`
		<div class="vendor-role-guide">
			<table class="table table-bordered">
				<thead><tr><th>${__("Role")}</th><th>${__("Purpose")}</th></tr></thead>
				<tbody>${roles.map(([role, purpose]) => `<tr><td><strong>${frappe.utils.escape_html(role)}</strong></td><td>${frappe.utils.escape_html(__(purpose))}</td></tr>`).join("")}</tbody>
			</table>
			<p class="text-muted small">${__("Console Permissions controls what each role can see or do in C&P Console. User Role Access assigns the supporting vendor roles to users and is applied when Vendor Settings is saved.")}</p>
		</div>
	`);
}

function render_vendor_access_summary(frm) {
	const field = frm.get_field("access_summary_html");
	if (!field) return;
	field.$wrapper.html(`<div class="text-muted small">${__("Loading access summary...")}</div>`);
	frappe.call({
		method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.get_vendor_access_summary",
		callback(r) {
			const data = r.message || {};
			const users = data.users || [];
			const test_users = data.test_users || [];
			const roles = data.roles || [];
			const user_rows = users.length
				? users.map((user) => {
					const user_roles = new Set(user.roles || []);
					const role_cells = roles.map((role) => `<td class="text-center">${user_roles.has(role) ? "&#10003;" : ""}</td>`).join("");
					return `<tr>
						<td>
							<div><b>${frappe.utils.escape_html(user.full_name || user.user)}</b></div>
							<div class="text-muted small">${frappe.utils.escape_html(user.email || user.user)}</div>
						</td>
						${role_cells}
						<td>${frappe.utils.escape_html((user.console_views || []).join(", ") || "-")}</td>
					</tr>`;
				}).join("")
				: `<tr><td colspan="${roles.length + 2}" class="text-muted">${__("No console users are listed yet. Refresh Vendor Console Users after assigning roles.")}</td></tr>`;
			const test_rows = test_users.map((row) => `<tr>
				<td>${frappe.utils.escape_html(row.email)}</td>
				<td>${frappe.utils.escape_html(row.access_type)}</td>
				<td>${frappe.utils.escape_html((row.roles || []).join(", "))}</td>
				<td>${row.exists && row.enabled ? __("Ready") : __("Missing")}</td>
			</tr>`).join("");
			field.$wrapper.html(`
				<div class="vendor-access-summary-wrap">
					<table class="table table-bordered table-sm">
						<thead>
							<tr>
								<th>${__("User")}</th>
								${roles.map((role) => `<th>${frappe.utils.escape_html(role)}</th>`).join("")}
								<th>${__("Console Views")}</th>
							</tr>
						</thead>
						<tbody>${user_rows}</tbody>
					</table>
				</div>
				<h5 class="mt-3">${__("Vendor Test Users")}</h5>
				<table class="table table-bordered table-sm">
					<thead><tr><th>${__("Email")}</th><th>${__("Access")}</th><th>${__("Roles")}</th><th>${__("Status")}</th></tr></thead>
					<tbody>${test_rows}</tbody>
				</table>
			`);
		},
		error() {
			field.$wrapper.html(`<div class="text-muted small">${__("Unable to load access summary.")}</div>`);
		},
	});
}

function render_supplier_portal_access(frm) {
	const field = frm.get_field("supplier_portal_html");
	if (!field) return;
	field.$wrapper.html(`<div class="text-muted small">${__("Loading supplier portal access...")}</div>`);
	frappe.call({
		method: "vendor_app.vendor_app.doctype.vendor_settings.vendor_settings.get_supplier_portal_access",
		args: { limit: 50 },
		callback(r) {
			const data = r.message || {};
			const rows = (data.rows || []).map((row) => `<tr>
				<td>${frappe.utils.escape_html(row.supplier_name || row.supplier)}</td>
				<td>${frappe.utils.escape_html(row.email_id || "-")}</td>
				<td>${frappe.utils.escape_html(row.portal_users || __("No portal user"))}</td>
			</tr>`).join("");
			field.$wrapper.html(`
				<div class="text-muted small mb-2">
					${__("Active suppliers")}: <b>${data.suppliers || 0}</b>
					&nbsp;|&nbsp; ${__("With portal access")}: <b>${data.with_portal || 0}</b>
					&nbsp;|&nbsp; ${__("Without portal access")}: <b>${data.without_portal || 0}</b>
				</div>
				<table class="table table-bordered table-sm">
					<thead><tr><th>${__("Supplier")}</th><th>${__("Email")}</th><th>${__("Portal Users")}</th></tr></thead>
					<tbody>${rows || `<tr><td colspan="3" class="text-muted">${__("No suppliers found.")}</td></tr>`}</tbody>
				</table>
			`);
		},
		error() {
			field.$wrapper.html(`<div class="text-muted small">${__("Unable to load supplier portal access.")}</div>`);
		},
	});
}
