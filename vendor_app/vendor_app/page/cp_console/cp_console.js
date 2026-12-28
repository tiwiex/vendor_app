frappe.pages["cp-console"].on_page_load = function(wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("C&P Console"),
		single_column: true,
	});
	wrapper.cp_console = new CPConsole(wrapper, page);
};

frappe.pages["cp-console"].on_page_show = function(wrapper) {
	if (wrapper.cp_console) {
		wrapper.cp_console.bind_realtime_events();
		wrapper.cp_console.start_auto_refresh();
		wrapper.cp_console.refresh();
	}
};

frappe.pages["cp-console"].on_page_hide = function(wrapper) {
	if (wrapper.cp_console) wrapper.cp_console.stop_auto_refresh();
};

class CPConsole {
	constructor(wrapper, page) {
		this.wrapper = $(wrapper);
		this.page = page;
		this.company = frappe.defaults.get_user_default("Company") || "";
		this.currentView = this.get_saved_view() || "dashboard";
		this.searchText = "";
		this.onlySwitchSuppliers = false;
		this.rfqSummaryFilter = "all";
		this.includeFullySourcedItems = true;
		this.selectedRequisitionItems = new Set();
		this.requisitionItemPayload = null;
		this.navSearch = "";
		this.navGroupsCollapsed = {};
		this.requirementFilters = {};
		this.requirementSearch = "";
		this.requirementColumnVisibility = { creation: true, modified: true };
		this.requirementsPayload = null;
		this.developmentToolsPayload = null;
		this.data = null;
		this.rfqPayload = null;
		this.rfqLoadInFlight = false;
		this.supplierPayload = null;
		this.supplierLoadInFlight = false;
		this.backgroundPrefetchStarted = false;
		this.backgroundPrefetchInFlight = false;
		this.backgroundPrefetchTimers = [];
		this.prefetchCache = {};
		this.autoRefreshTimers = {};
		this.autoRefreshInterval = null;
		this.realtimeBound = false;
		this.views = this.get_views();
		this.render();
		this.bind_events();
		this.bind_realtime_events();
		this.start_auto_refresh();
		this.refresh();
	}

	get_views() {
		return [
			{ key: "dashboard", group: "Overview", label: __("Dashboard") },
			{ key: "requisitions", group: "Procurement", label: __("Requisition"), route: ["List", "Material Request"] },
			{ key: "requisition-items", group: "Procurement", label: __("Source Items"), permission_key: "rfqs" },
			{ key: "rfqs", group: "Procurement", label: __("RFQs"), route: ["List", "Request for Quotation"] },
			{ key: "supplier-quotations", group: "Procurement", label: __("Supplier Quotations"), route: ["List", "Supplier Quotation"] },
			{ key: "purchase-orders", group: "Procurement", label: __("Purchase Orders"), route: ["List", "Purchase Order"] },
			{ key: "vendor-registrations", group: "Vendors", label: __("Vendor Registrations"), route: ["List", "Vendor Registration"] },
			{ key: "suppliers", group: "Vendors", label: __("Suppliers"), route: ["List", "Supplier"] },
			{ key: "committee", group: "Bid Opening", label: __("Committees"), route: ["List", "Committee"] },
			{ key: "todos", group: "Bid Opening", label: __("Opening Tasks"), route: ["List", "ToDo"] },
			{ key: "settings", group: "Setup", label: __("Setup Hub"), permission_key: "settings" },
			{ key: "documents", group: "Admin", label: __("Documents"), permission_key: "requirements" },
			{ key: "development-tools", group: "Admin", label: __("Development Tools"), permission_key: "requirements" },
			{ key: "requirements", group: "Admin", label: __("Requirements"), route: ["List", "Vendor Requirement"] },
			{ key: "action-log", group: "Admin", label: __("Action Log"), route: ["List", "CP Action Log"] },
			{ key: "setup-rfq", group: "Setup", label: __("RFQ Opening Settings"), permission_key: "settings", modal: { type: "form", doctype: "RFQ Opening Settings", name: "RFQ Opening Settings" } },
			{ key: "setup-vendor", group: "Setup", label: __("Vendor Settings"), permission_key: "settings", modal: { type: "form", doctype: "Vendor Settings", name: "Vendor Settings" } },
			{ key: "setup-committees", group: "Setup", label: __("Committees"), permission_key: "committee", modal: { type: "list", doctype: "Committee" } },
			{ key: "setup-suppliers", group: "Setup", label: __("Supplier Master"), permission_key: "suppliers", modal: { type: "list", doctype: "Supplier" } },
		];
	}

	get_allowed_views() {
		if (!this.data || !this.data.view_permissions) return this.views;
		return this.views.filter((view) => this.can_view(view.key));
	}

	can_view(key) {
		if (!this.data || !this.data.view_permissions) return true;
		const permission = this.get_view_permission(key);
		return !!(permission && permission.can_view);
	}

	can_action(key, action) {
		if (!this.data || !this.data.view_permissions) return false;
		const permission = this.get_view_permission(key) || {};
		return !!(permission.can_view && permission[action]);
	}

	get_view_permission(key) {
		const view = this.views.find((item) => item.key === key);
		const permissionKey = (view && view.permission_key) || key;
		return this.data && this.data.view_permissions ? this.data.view_permissions[permissionKey] : null;
	}

	get_storage_key() {
		return `cp_console:last_view:${frappe.session.user || "guest"}`;
	}

	get_saved_view() {
		try {
			return window.localStorage.getItem(this.get_storage_key());
		} catch (error) {
			return null;
		}
	}

	save_view() {
		try {
			window.localStorage.setItem(this.get_storage_key(), this.currentView);
		} catch (error) {}
	}

	render() {
		this.page.clear_primary_action();
		this.page.set_primary_action(__("Refresh"), () => this.refresh_current_view({ force: true }));
		this.page.add_inner_button(__("Supplier Portal"), () => this.open_url("/rfqs"));
		this.page.page_form.addClass("hide");

		$(this.page.body).html(`
			<div class="cp-console-page">
				<aside class="cp-console-sidebar">
					<div class="cp-console-brand">
						<div class="cp-console-kicker">${__("Vendor Management")}</div>
						<div class="cp-console-title">${__("C&P Console")}</div>
					</div>
					<div class="cp-console-status">
						<div class="cp-console-status-title">${this.escape(this.company || __("Current Company"))}</div>
						<div class="cp-console-status-row"><span>${__("Mode")}</span><strong>${__("Procurement")}</strong></div>
						<div class="cp-console-status-row"><span>${__("Updated")}</span><strong class="cp-console-updated">-</strong></div>
					</div>
					<div class="cp-console-nav-title">${__("Navigation")}</div>
					<div class="cp-console-nav-tools">
						<input class="form-control cp-console-nav-search" type="search" placeholder="${__("Find menu")}">
					</div>
					<div class="cp-console-nav-groups">${this.render_nav()}</div>
				</aside>
				<main class="cp-console-main">
					<div class="cp-console-topbar">
						<div>
							<h2 class="cp-console-view-title"></h2>
							<p class="cp-console-view-subtitle"></p>
						</div>
						<div class="cp-console-toolbar">
							<div class="cp-console-notification-slot"></div>
							<input class="form-control cp-console-search" type="search" placeholder="${__("Search current view")}">
							<label class="cp-console-toolbar-check cp-console-switch-suppliers-filter hide">
								<input type="checkbox" class="cp-console-only-switch-suppliers">
								<span>${__("With switch access")}</span>
							</label>
							<button class="btn btn-primary cp-console-new-requisition hide" type="button">${__("New Requisition")}</button>
							<button class="btn btn-primary cp-console-new-rfq hide" type="button">${__("New RFQ")}</button>
							<button class="btn btn-primary cp-console-new-po hide" type="button">${__("New PO")}</button>
							<button class="btn btn-primary cp-console-new-supplier hide" type="button">${__("New Supplier")}</button>
							<button class="btn btn-default cp-console-switch-user hide" type="button">${__("Switch User")}</button>
							<button class="btn btn-default cp-console-open-full" type="button">${__("Open List")}</button>
							<button class="btn btn-default cp-console-refresh" type="button">${__("Refresh")}</button>
						</div>
					</div>
					<section class="cp-console-content"></section>
				</main>
			</div>
		`);
		this.render_current_view();
	}

	render_nav() {
		const groups = [];
		const search = (this.navSearch || "").trim().toLowerCase();
		this.get_allowed_views()
			.filter((view) => !search || String(view.label || "").toLowerCase().includes(search) || String(view.group || "").toLowerCase().includes(search))
			.forEach((view) => {
			let group = groups.find((item) => item.label === view.group);
			if (!group) {
				group = { label: view.group, items: [] };
				groups.push(group);
			}
			group.items.push(view);
		});
		if (!groups.length) {
			return `<div class="cp-console-nav-empty">${__("No menu items match this search.")}</div>`;
		}
		return groups.map((group) => {
			const activeInGroup = group.items.some((view) => view.key === this.currentView);
			const isCollapsed = !search && Object.prototype.hasOwnProperty.call(this.navGroupsCollapsed, group.label)
				? !!this.navGroupsCollapsed[group.label]
				: !activeInGroup;
			return `
			<div class="cp-console-nav-group">
				<button class="cp-console-nav-group-toggle" type="button" data-nav-group="${this.escape(group.label)}" aria-expanded="${isCollapsed ? "false" : "true"}">
					<span class="cp-console-nav-group-title">${this.escape(group.label)}</span>
					<strong>${isCollapsed ? "+" : "−"}</strong>
				</button>
				<div class="cp-console-nav-items ${isCollapsed ? "hide" : ""}">
					${group.items.map((view) => `<button class="cp-console-nav-item ${view.key === this.currentView ? "is-active" : ""}" type="button" data-view="${this.escape(view.key)}"><span>${this.escape(view.label)}</span>${this.nav_badge(view.key)}</button>`).join("")}
				</div>
			</div>
		`;
		}).join("");
	}

	nav_badge(key) {
		if (!this.data || !this.data.summary) return "";
		const summary = this.data.summary || {};
		const map = {
			requisitions: summary.pending_requisition_approvals || summary.pending_requisitions,
			rfqs: (this.data.recent_rfqs || []).length,
			"supplier-quotations": (this.data.recent_supplier_quotations || []).length,
			"purchase-orders": summary.purchase_orders || (this.data.recent_purchase_orders || []).length,
			"vendor-registrations": summary.pending_vendor_registrations || (this.data.recent_vendor_registrations || []).filter((row) => row.status === "Pending Review").length,
			suppliers: summary.suppliers || (this.data.recent_suppliers || []).length,
			committee: (this.data.committees || []).length,
			todos: (this.data.my_opening_tasks || []).length,
			"setup-committees": (this.data.committees || []).length,
			"setup-suppliers": summary.suppliers || (this.data.recent_suppliers || []).length,
		};
		const value = Number(map[key] || 0);
		if (!value) return "";
		return `<strong class="cp-console-nav-badge">${this.escape(String(this.int(value)))}</strong>`;
	}

	bind_events() {
		this.wrapper.on("click", ".cp-console-nav-item", (event) => {
			const viewKey = $(event.currentTarget).data("view");
			const view = this.views.find((item) => item.key === viewKey);
			if (view && view.modal) {
				this.open_setup_modal(view);
				return;
			}
			this.currentView = viewKey;
			this.save_view();
			this.render_current_view();
		});
		this.wrapper.on("click", ".cp-console-nav-group-toggle", (event) => {
			const group = $(event.currentTarget).data("nav-group");
			if (!group || this.navSearch) return;
			this.navGroupsCollapsed[group] = !this.navGroupsCollapsed[group];
			this.wrapper.find(".cp-console-nav-groups").html(this.render_nav());
		});
		this.wrapper.on("input", ".cp-console-nav-search", frappe.utils.debounce((event) => {
			this.navSearch = ($(event.currentTarget).val() || "").trim();
			this.wrapper.find(".cp-console-nav-groups").html(this.render_nav());
		}, 120));
		this.wrapper.on("click", ".cp-console-refresh", () => this.refresh_current_view({ force: true }));
		this.wrapper.on("click", ".cp-console-load-more-suppliers", () => this.load_more_suppliers());
		this.wrapper.on("click", ".cp-console-load-more-rfqs", () => this.load_more_rfqs());
		this.wrapper.on("scroll", ".cp-console-table-wrap", frappe.utils.debounce((event) => this.maybe_auto_load_more_suppliers(event.currentTarget), 120));
		this.wrapper.on("click", ".cp-console-new-requisition", () => this.open_new_requisition());
		this.wrapper.on("click", ".cp-console-new-rfq", () => this.open_new_rfq());
		this.wrapper.on("click", ".cp-console-new-po", () => this.open_new_purchase_order());
		this.wrapper.on("click", ".cp-console-new-supplier", () => this.open_new_supplier());
		this.wrapper.on("click", ".cp-console-switch-user", () => this.open_switch_user_dialog());
		this.wrapper.on("click", ".cp-console-notification-toggle", (event) => {
			event.preventDefault();
			event.stopPropagation();
			const $card = $(event.currentTarget).closest(".cp-console-notification");
			this.wrapper.find(".cp-console-notification").not($card).removeClass("is-open");
			$card.toggleClass("is-open");
		});
		this.wrapper.on("click", ".cp-console-notification-panel [data-modal]", () => {
			this.wrapper.find(".cp-console-notification").removeClass("is-open");
		});
		this.wrapper.on("click", ".cp-console-open-task-view", () => {
			this.wrapper.find(".cp-console-notification").removeClass("is-open");
			this.currentView = "dashboard";
			this.save_view();
			this.render_current_view();
		});
		this.wrapper.on("click", "[data-open-console-view]", (event) => {
			const viewKey = $(event.currentTarget).data("open-console-view");
			const rfqFilter = $(event.currentTarget).data("rfqFilter");
			this.wrapper.find(".cp-console-notification").removeClass("is-open");
			if (!viewKey || !this.can_view(viewKey)) return;
			if (viewKey === "rfqs") {
				this.rfqSummaryFilter = rfqFilter || "all";
			}
			this.currentView = viewKey;
			this.save_view();
			this.render_current_view();
		});
		this.wrapper.on("click", "[data-rfq-summary-filter]", (event) => {
			const filter = $(event.currentTarget).data("rfq-summary-filter") || "all";
			this.rfqSummaryFilter = filter;
			this.load_rfqs({ reset: true });
		});
		this.wrapper.on("change", ".cp-console-only-switch-suppliers", (event) => {
			this.onlySwitchSuppliers = $(event.currentTarget).is(":checked");
			if (this.currentView === "suppliers") this.load_suppliers({ reset: true });
		});
		this.wrapper.on("click", ".cp-console-open-full", () => this.open_current_route());
		this.wrapper.on("click", "[data-modal]", (event) => {
			const $target = $(event.currentTarget);
			this.open_modal($target.data("modal"), $target.data("name"));
		});
		this.wrapper.on("click", "[data-form-modal]", (event) => {
			const $target = $(event.currentTarget);
			this.open_backend_form_modal($target.data("form-modal"), $target.data("name"));
		});
		this.wrapper.on("click", "[data-list-modal]", (event) => {
			this.open_backend_list_modal($(event.currentTarget).data("list-modal"));
		});
		this.wrapper.on("click", "[data-committee-setup]", (event) => this.open_committee_setup_dialog($(event.currentTarget).data("committee-setup")));
		this.wrapper.on("click", "[data-supplier-portal-setup]", (event) => this.open_supplier_portal_setup_dialog($(event.currentTarget).data("supplier-portal-setup")));
		this.wrapper.on("click", ".cp-console-new-committee", () => this.open_new_committee_dialog());
		this.wrapper.on("click", "[data-summary]", (event) => this.open_summary_modal($(event.currentTarget).data("summary")));
		this.wrapper.on("click", "[data-requisition-items]", (event) => this.open_requisition_items_modal($(event.currentTarget).data("requisition-items")));
		this.wrapper.on("click", "[data-open-requisition-rfqs]", (event) => this.open_requisition_rfqs_modal($(event.currentTarget).data("open-requisition-rfqs")));
		this.wrapper.on("click", "[data-generate-rfq]", (event) => this.generate_rfq_from_requisition($(event.currentTarget).data("generate-rfq")));
		this.wrapper.on("click", ".cp-console-generate-selected-rfq", () => this.generate_rfq_from_selected_items());
		this.wrapper.on("change", ".cp-console-source-item-select", (event) => this.toggle_requisition_item_selection(event.currentTarget));
		this.wrapper.on("change", ".cp-console-source-group-select", (event) => this.toggle_requisition_group_selection(event.currentTarget));
		this.wrapper.on("change", ".cp-console-source-select-all", (event) => this.toggle_all_requisition_item_selection($(event.currentTarget).is(":checked")));
		this.wrapper.on("change", ".cp-console-include-sourced", (event) => {
			this.includeFullySourcedItems = !$(event.currentTarget).is(":checked");
			this.load_requisition_items({ reset: true });
		});
		this.wrapper.on("click", ".cp-console-open-bid", (event) => this.handle_open_bid_action(event));
		this.wrapper.on("click", "[data-rfq-evaluation]", (event) => this.handle_rfq_evaluation_action($(event.currentTarget).data("rfq-evaluation")));
		this.wrapper.on("click", "[data-rfq-final-approval]", (event) => this.handle_rfq_final_approval_action($(event.currentTarget).data("rfq-final-approval")));
		this.wrapper.on("click", "[data-rfq-approval-review]", (event) => this.open_rfq_final_approval_dialog($(event.currentTarget).data("rfq-approval-review")));
		this.wrapper.on("click", "[data-technical-approval-action]", (event) => this.handle_technical_approval_action(event));
		this.wrapper.on("click", "[data-technical-approval-task]", (event) => this.handle_technical_approval_task(event));
		this.wrapper.on("click", "[data-requisition-approve]", (event) => this.approve_requisition($(event.currentTarget).data("requisition-approve")));
		this.wrapper.on("click", "[data-requisition-return]", (event) => this.return_requisition($(event.currentTarget).data("requisition-return")));
		this.wrapper.on("click", "[data-vendor-registration-accept]", (event) => this.accept_vendor_registration_requirements($(event.currentTarget).data("vendor-registration-accept")));
		this.wrapper.on("click", "[data-vendor-registration-approve]", (event) => this.approve_vendor_registration($(event.currentTarget).data("vendor-registration-approve")));
		this.wrapper.on("click", "[data-vendor-registration-reject]", (event) => this.reject_vendor_registration($(event.currentTarget).data("vendor-registration-reject")));
		this.wrapper.on("input", ".cp-console-search", frappe.utils.debounce((event) => {
			this.searchText = ($(event.currentTarget).val() || "").toLowerCase();
			if (this.currentView === "suppliers") {
				this.load_suppliers({ reset: true });
				return;
			}
			if (this.currentView === "rfqs") {
				this.load_rfqs({ reset: true });
				return;
			}
			if (this.currentView === "requisition-items") {
				this.load_requisition_items({ reset: true });
				return;
			}
			if (this.currentView === "requirements") {
				this.requirementSearch = $(event.currentTarget).val() || "";
				this.load_requirements();
				return;
			}
			this.render_current_view();
		}, 180));
		this.wrapper.on("click", "[data-route]", (event) => this.open_route_string($(event.currentTarget).data("route")));
		this.wrapper.on("change", "[data-requirement-filter]", () => {
			this.capture_requirement_filters();
			this.load_requirements();
		});
		this.wrapper.on("click", ".cp-console-requirement-clear", () => {
			this.requirementFilters = {};
			this.requirementSearch = "";
			this.wrapper.find(".cp-console-search").val("");
			this.load_requirements();
		});
		this.wrapper.on("click", ".cp-console-requirement-sync", () => this.sync_requirements_from_source());
		this.wrapper.on("change", "[data-requirement-column]", (event) => this.toggle_requirement_column(event.currentTarget));
		this.wrapper.on("click", "[data-requirement-open]", (event) => this.open_requirement_modal($(event.currentTarget).data("requirement-open")));
		this.wrapper.on("click", "[data-doc-modal]", (event) => {
			const $target = $(event.currentTarget);
			this.open_document_modal($target.data("doc-modal"), $target.data("title"));
		});
		this.wrapper.on("click", "[data-docs-markdown]", (event) => {
			event.preventDefault();
			this.open_docs_markdown_modal($(event.currentTarget).data("docs-markdown"));
		});
		this.wrapper.on("change", "[data-requirement-inline]", (event) => this.update_requirement_inline(event.currentTarget));
		this.wrapper.on("click", ".cp-console-main", (event) => {
			if ($(event.target).closest(".cp-console-notification").length) return;
			this.wrapper.find(".cp-console-notification").removeClass("is-open");
		});
	}

	get_watched_doctypes() {
		return [
			"Material Request",
			"Request for Quotation",
			"Supplier Quotation",
			"Purchase Order",
			"Committee",
			"ToDo",
			"RFQ Opening Settings",
			"Vendor Settings",
			"Vendor Requirement",
			"Vendor Registration",
			"Supplier",
			"CP Action Log",
		];
	}

	subscribe_watched_doctypes() {
		if (!(frappe.realtime && frappe.realtime.doctype_subscribe)) return;
		this.get_watched_doctypes().forEach((doctype) => frappe.realtime.doctype_subscribe(doctype));
	}

	bind_realtime_events() {
		if (!(frappe.realtime && frappe.realtime.on)) return;
		this.subscribe_watched_doctypes();
		if (!this._handleRealtimeUpdate) {
			this._handleRealtimeUpdate = (payload) => this.handle_realtime_update(payload);
		}

		["doc_update", "list_update"].forEach((eventName) => {
			frappe.realtime.off(eventName, this._handleRealtimeUpdate);
			frappe.realtime.on(eventName, this._handleRealtimeUpdate);
		});
		this.realtimeBound = true;
	}

	handle_realtime_update(payload = {}) {
		const doctype = this.get_realtime_doctype(payload);
		if (!doctype) return;

		const supplierDoctypes = ["Supplier", "Portal User", "User"];
		const consoleDoctypes = [
			"Material Request",
			"Request for Quotation",
			"Supplier Quotation",
			"Purchase Order",
			"Committee",
			"ToDo",
			"RFQ Opening Settings",
			"Vendor Settings",
			"Vendor Requirement",
			"Vendor Registration",
			"CP Action Log",
		];

		if (supplierDoctypes.includes(doctype)) {
			this.schedule_auto_refresh("suppliers", () => {
				if (this.currentView === "suppliers") {
					this.load_suppliers({ reset: true, silent: true });
				} else {
					this.refresh({ silent: true });
				}
			});
			return;
		}

		if (doctype === "Material Request") {
			this.schedule_auto_refresh("requisitions", () => {
				if (this.currentView === "requisition-items") {
					this.load_requisition_items({ reset: true, silent: true });
				} else {
					this.refresh({ silent: true });
				}
			});
			return;
		}

		if (consoleDoctypes.includes(doctype)) {
			this.schedule_auto_refresh("console", () => this.refresh({ silent: true }));
		}
	}

	get_realtime_doctype(payload = {}) {
		return payload.doctype
			|| payload.doc_type
			|| payload.reference_doctype
			|| (payload.doc && payload.doc.doctype)
			|| (payload.message && payload.message.doctype)
			|| "";
	}

	schedule_auto_refresh(key, callback) {
		clearTimeout(this.autoRefreshTimers[key]);
		this.autoRefreshTimers[key] = setTimeout(() => {
			delete this.autoRefreshTimers[key];
			callback();
		}, 750);
	}

	start_auto_refresh() {
		if (this.autoRefreshInterval) return;
		this.autoRefreshInterval = setInterval(() => this.run_auto_refresh(), 10000);
	}

	stop_auto_refresh() {
		if (!this.autoRefreshInterval) return;
		clearInterval(this.autoRefreshInterval);
		this.autoRefreshInterval = null;
	}

	run_auto_refresh() {
		if (document.hidden || !this.data) return;
		const view = this.views.find((item) => item.key === this.currentView);
		if (view && view.modal) return;

		if (this.currentView === "suppliers") {
			this.load_suppliers({ reset: true, silent: true });
			return;
		}
		if (this.currentView === "rfqs") {
			this.load_rfqs({ reset: true, silent: true });
			return;
		}

		if (this.currentView === "requisition-items") {
			this.load_requisition_items({ reset: false, silent: true, preserveSelections: true });
			return;
		}

		const activeViews = ["dashboard", "requisitions", "rfqs", "supplier-quotations", "purchase-orders", "vendor-registrations", "committee", "todos", "settings", "action-log"];
		if (activeViews.includes(this.currentView)) {
			this.refresh({ silent: true });
		}
	}

	refresh_current_view(options = {}) {
		if (this.currentView === "requirements") {
			this.load_requirements(options);
			return;
		}
		if (this.currentView === "suppliers") {
			this.load_suppliers({ reset: true, silent: !!options.silent, force: !!options.force });
			return;
		}
		if (this.currentView === "rfqs") {
			this.load_rfqs({ reset: true, silent: !!options.silent, force: !!options.force });
			return;
		}
		if (this.currentView === "requisition-items") {
			this.load_requisition_items({ reset: false, silent: !!options.silent, force: !!options.force, preserveSelections: true });
			return;
		}
		this.refresh(options);
	}

	refresh(options = {}) {
		if (!options.silent) {
			this.wrapper.find(".cp-console-content").html(`<div class="cp-console-loading">${__("Loading procurement data...")}</div>`);
		}
		frappe.call({
			method: "vendor_app.api.console.get_console_data",
			args: { company: this.company },
			callback: (r) => {
				this.data = r.message || {};
				this.supplierPayload = this.data.supplier_pagination || { rows: this.data.recent_suppliers || [], has_more: false, next_start: (this.data.recent_suppliers || []).length };
				this.wrapper.find(".cp-console-new-rfq").toggleClass("hide", !this.data.can_create_rfq);
				this.wrapper.find(".cp-console-new-po").toggleClass("hide", true);
				this.wrapper.find(".cp-console-new-requisition").toggleClass("hide", true);
				this.wrapper.find(".cp-console-switch-user").toggleClass("hide", !this.data.can_switch_user);
				this.wrapper.find(".cp-console-updated").text((frappe.datetime.now_datetime && frappe.datetime.now_datetime()) || frappe.datetime.nowdate());
				this.wrapper.find(".cp-console-nav-groups").html(this.render_nav());
				if (!this.can_view(this.currentView)) {
					const firstView = this.get_allowed_views()[0];
					this.currentView = firstView ? firstView.key : "dashboard";
				}
				this.render_current_view();
				this.schedule_background_prefetch();
			},
			error: () => {
				this.wrapper.find(".cp-console-content").html(`<div class="cp-console-empty text-danger">${__("Unable to load vendor console data.")}</div>`);
			},
		});
	}

	schedule_background_prefetch() {
		if (this.backgroundPrefetchStarted || !this.data) return;
		this.backgroundPrefetchStarted = true;
		const run = () => this.run_background_prefetch_queue();
		if (window.requestIdleCallback) {
			window.requestIdleCallback(run, { timeout: 2500 });
			return;
		}
		this.backgroundPrefetchTimers.push(window.setTimeout(run, 900));
	}

	run_background_prefetch_queue() {
		if (this.backgroundPrefetchInFlight || !this.data) return;
		const tasks = [
			() => this.prefetch_requisition_items(),
			() => this.prefetch_requirements(),
			() => this.prefetch_supplier_next_page(),
		].filter(Boolean);
		const runNext = () => {
			const task = tasks.shift();
			if (!task) {
				this.backgroundPrefetchInFlight = false;
				return;
			}
			this.backgroundPrefetchInFlight = true;
			task(() => {
				this.backgroundPrefetchTimers.push(window.setTimeout(runNext, 450));
			});
		};
		runNext();
	}

	prefetch_requisition_items(done) {
		if (!this.can_view("requisition-items")) return done();
		const cacheKey = this.get_requisition_items_cache_key("", 1);
		if (this.prefetchCache[cacheKey]) return done();
		frappe.call({
			method: "vendor_app.api.console.get_requisition_item_pool",
			args: { company: this.company, search: "", limit_start: 0, limit: 150, include_fully_sourced: 1 },
			callback: (r) => {
				this.prefetchCache[cacheKey] = r.message || { rows: [] };
				done();
			},
			error: done,
		});
	}

	prefetch_requirements(done) {
		if (!this.can_view("requirements")) return done();
		const cacheKey = this.get_requirements_cache_key({}, "");
		if (this.prefetchCache[cacheKey]) return done();
		frappe.call({
			method: "vendor_app.api.console.get_vendor_requirements",
			args: { filters: {}, search: "", limit: 500 },
			callback: (r) => {
				this.prefetchCache[cacheKey] = r.message || {};
				done();
			},
			error: done,
		});
	}

	prefetch_supplier_next_page(done) {
		if (!this.can_view("suppliers") || this.onlySwitchSuppliers || this.searchText) return done();
		const current = this.supplierPayload || {};
		if (!current.has_more) return done();
		const start = current.next_start || (current.rows || []).length;
		const cacheKey = this.get_suppliers_cache_key(start, "", 0);
		if (this.prefetchCache[cacheKey]) return done();
		frappe.call({
			method: "vendor_app.api.console.get_suppliers",
			args: { search: "", limit_start: start, limit: 50, only_switch_users: 0 },
			callback: (r) => {
				this.prefetchCache[cacheKey] = r.message || { rows: [], has_more: false };
				done();
			},
			error: done,
		});
	}

	get_requisition_items_cache_key(search = this.searchText || "", includeFullySourced = this.includeFullySourcedItems ? 1 : 0) {
		return `requisition-items:${search || ""}:${includeFullySourced ? 1 : 0}`;
	}

	get_requirements_cache_key(filters = this.requirementFilters || {}, search = this.requirementSearch || this.searchText || "") {
		return `requirements:${JSON.stringify(filters || {})}:${search || ""}`;
	}

	get_suppliers_cache_key(start = 0, search = this.searchText || "", onlySwitchUsers = this.onlySwitchSuppliers ? 1 : 0) {
		return `suppliers:${start || 0}:${search || ""}:${onlySwitchUsers ? 1 : 0}`;
	}

	get_rfqs_cache_key(start = 0, search = this.searchText || "", summaryFilter = this.rfqSummaryFilter || "all") {
		return `rfqs:${start || 0}:${search || ""}:${summaryFilter || "all"}`;
	}

	render_current_view() {
		this.wrapper.find(".cp-console-nav-item").removeClass("is-active");
		this.wrapper.find(`.cp-console-nav-item[data-view='${this.currentView}']`).addClass("is-active");
		if (this.data && !this.can_view(this.currentView)) {
			const firstView = this.get_allowed_views()[0];
			if (!firstView) {
				this.set_content(`<div class="cp-console-empty text-muted">${__("No C&P Console views are available for your roles.")}</div>`);
				return;
			}
			this.currentView = firstView.key;
		}
		const view = this.views.find((item) => item.key === this.currentView) || this.views[0];
		this.wrapper.find(".cp-console-view-title").text(view.label);
		this.wrapper.find(".cp-console-view-subtitle").text(this.get_subtitle(view.key));
		this.wrapper.find(".cp-console-notification-slot").html(this.render_notification_button());
		this.wrapper.find(".cp-console-open-full").toggleClass("hide", !view.route);
		this.wrapper.find(".cp-console-new-requisition").toggleClass("hide", !(this.data && view.key === "requisitions" && this.data.can_create_requisition));
		this.wrapper.find(".cp-console-new-rfq").toggleClass("hide", !(this.data && view.key === "rfqs" && this.data.can_create_rfq));
		this.wrapper.find(".cp-console-new-po").toggleClass("hide", !(this.data && view.key === "purchase-orders" && this.data.can_create_purchase_order));
		this.wrapper.find(".cp-console-new-supplier").toggleClass("hide", !(this.data && view.key === "suppliers" && this.can_action("suppliers", "allow_create")));
		this.wrapper.find(".cp-console-switch-suppliers-filter").toggleClass("hide", view.key !== "suppliers");
		this.wrapper.find(".cp-console-only-switch-suppliers").prop("checked", !!this.onlySwitchSuppliers);
		if (!this.data) return;
		if (view.key === "dashboard") return this.render_dashboard();
		if (view.key === "requisitions") return this.render_table(this.get_filtered(this.data.recent_requisitions || []), this.requisition_columns());
		if (view.key === "requisition-items") return this.load_requisition_items({ reset: !this.requisitionItemPayload });
		if (view.key === "rfqs") return this.load_rfqs({ reset: true });
		if (view.key === "supplier-quotations") return this.render_table(this.get_filtered(this.data.recent_supplier_quotations || []), this.sq_columns());
		if (view.key === "purchase-orders") return this.render_table(this.get_filtered(this.data.recent_purchase_orders || []), this.purchase_order_columns());
		if (view.key === "vendor-registrations") return this.render_table(this.get_filtered(this.data.recent_vendor_registrations || []), this.vendor_registration_columns());
		if (view.key === "suppliers") return this.render_suppliers_view();
		if (view.key === "documents") return this.render_documentation_hub();
		if (view.key === "development-tools") return this.load_development_tools();
		if (view.key === "requirements") return this.load_requirements();
		if (view.key === "action-log") return this.render_table(this.get_filtered(this.data.action_logs || []), this.action_log_columns());
		if (view.key === "committee") return this.render_committees_view();
		if (view.key === "todos") return this.render_table(this.get_filtered(this.data.my_opening_tasks || []), this.todo_columns());
		this.render_setup();
	}

	get_subtitle(key) {
		const map = {
			dashboard: __("RFQ pipeline, sealed bids, opening work, and vendor activity."),
			requisitions: __("Recent requisitions raised by departments for C&P sourcing."),
			"requisition-items": __("Open requisition lines across departments. Select items to bundle into one RFQ."),
			rfqs: __("Recent Request for Quotation records and bid-opening state."),
			"supplier-quotations": __("Recent supplier responses and sealed/opened status."),
			"purchase-orders": __("Recent Purchase Orders, fulfilment status, and downstream procurement consolidation."),
			"vendor-registrations": __("Vendor onboarding requests, requirement review, and approval actions."),
			suppliers: __("Recently updated supplier records."),
			committee: __("Create and maintain bid-opening committees and member counts."),
			todos: __("Your assigned bid-opening actions."),
			settings: __("Open setup records without leaving the C&P Console."),
			documents: __("Reference documents, process maps, and implementation logs."),
			"development-tools": __("Product documents, epics, stories, and delivery evidence for the vendor app."),
			requirements: __("C&P requirements tracker, coverage status, scope decisions, and implementation notes."),
			"action-log": __("Requisition and console action steps, including who acted and when."),
			"setup-rfq": __("Open RFQ opening rules and bid process settings in a modal."),
			"setup-vendor": __("Open C&P permissions, user role access, portal copy, and notifications in a modal."),
			"setup-committees": __("Open committee records in a modal list."),
			"setup-suppliers": __("Open supplier master records in a modal list."),
		};
		return map[key] || "";
	}

	render_dashboard() {
		const summary = this.data.summary || {};
		const cards = [
			["pending-requisition-approvals", __("Requisition Approvals"), summary.pending_requisition_approvals || 0, __("Submitted requests awaiting approver action"), "requisitions"],
			["submitted-rfqs", __("Submitted RFQs"), summary.submitted_rfqs || 0, __("Active procurement documents"), "rfqs"],
			["due-opening", __("Due for Opening"), summary.rfqs_due_for_opening || 0, __("Closed RFQs awaiting committee action"), "rfqs"],
			["sealed-quotations", __("Sealed Quotations"), summary.sealed_supplier_quotations || 0, __("Submitted bids still protected"), "supplier-quotations"],
			["technical-opened", __("Technical Opened"), summary.technical_opened_quotations || 0, __("Commercial values remain sealed"), "supplier-quotations"],
			["commercial-opened", __("Commercial Opened"), summary.commercial_opened_quotations || 0, __("Ready for comparison and evaluation"), "supplier-quotations"],
			["open-purchase-orders", __("Open POs"), summary.open_purchase_orders || 0, __("Submitted purchase orders not fully closed"), "purchase-orders"],
			["pending-vendor-registrations", __("Vendor Registrations"), summary.pending_vendor_registrations || 0, __("Onboarding requests awaiting review"), "vendor-registrations"],
			["suppliers", __("Suppliers"), summary.suppliers || 0, __("Supplier master records"), "suppliers"],
		].filter((card) => this.can_view(card[4]));
		this.set_content(`
			<div class="cp-console-dashboard">
				<div class="cp-console-cards">
					${cards.map(([key, label, value, detail]) => `<button class="cp-console-card" type="button" data-summary="${this.escape(key)}"><span>${this.escape(label)}</span><strong>${this.int(value)}</strong><em>${this.escape(detail)}</em></button>`).join("")}
				</div>
				${this.can_view("rfqs") || this.can_view("todos") ? `<div class="cp-console-grid two">
					${this.can_view("rfqs") ? `<section class="cp-console-panel">
						<div class="cp-console-panel-head"><strong>${__("RFQ Pipeline")}</strong><button class="btn btn-xs btn-default" data-summary="submitted-rfqs">${__("View")}</button></div>
						${this.render_mini_rfqs(this.data.recent_rfqs || [])}
					</section>` : ""}
					${this.can_view("todos") ? `<section class="cp-console-panel">
						<div class="cp-console-panel-head"><strong>${__("Opening Tasks")}</strong><button class="btn btn-xs btn-default" data-summary="opening-tasks">${__("View")}</button></div>
						${this.render_mini_tasks((this.data.my_opening_tasks || []).length ? this.data.my_opening_tasks : (this.data.committee_tasks || []))}
					</section>` : ""}
				</div>` : ""}
			</div>
		`);
	}

	render_mini_rfqs(rows) {
		if (!rows.length) return `<div class="cp-console-empty">${__("No recent RFQs found.")}</div>`;
		return `<div class="cp-console-mini-list">${rows.slice(0, 6).map((row) => `
			<button type="button" data-modal="rfq" data-name="${this.escape(row.name)}">
				<span><strong>${this.escape(row.title || row.name)}</strong><em>${this.escape(row.name)}</em></span>
				${this.status_pill(row.bid_status_label, row.bid_status_color)}
			</button>
		`).join("")}</div>`;
	}

	render_mini_tasks(rows) {
		if (!rows.length) return `<div class="cp-console-empty">${__("No open bid-opening task assigned to you.")}</div>`;
		return `<div class="cp-console-mini-list">${rows.slice(0, 6).map((row) => `
			<button type="button" data-modal="todo" data-name="${this.escape(row.name)}">
				<span><strong>${this.escape(row.reference_name || row.name)}</strong><em>${this.escape(row.date || "")}</em></span>
				${this.status_pill(this.opening_action_label(row.status), row.status === "Closed" ? "green" : "blue")}
			</button>
		`).join("")}</div>`;
	}

	render_notification_button() {
		const sections = this.get_notification_sections();
		const count = sections.reduce((total, section) => total + ((section.items || []).length), 0);
		return `
			<div class="cp-console-notification ${count ? "has-items" : ""}">
				<button class="btn btn-default cp-console-notification-toggle" type="button" title="${__("Outstanding Work")}">
					<span class="cp-console-notification-icon" aria-hidden="true">&#128276;</span>
					${count ? `<strong class="cp-console-notification-badge">${this.int(count)}</strong>` : ""}
				</button>
				<div class="cp-console-notification-panel">
					<div class="cp-console-notification-head">
						<strong>${__("Outstanding Work")}</strong>
						<button class="btn btn-xs btn-default cp-console-open-task-view" type="button">${__("Open Dashboard")}</button>
					</div>
					${count ? sections.map((section) => `
						<div class="cp-console-notification-section">
							<div class="cp-console-notification-section-title">${this.escape(section.label)}</div>
							<div class="cp-console-notification-list">
								${(section.items || []).slice(0, 8).map((item) => this.render_notification_item(item)).join("")}
							</div>
						</div>
					`).join("") : `<div class="cp-console-empty">${__("No outstanding work found for your current access.")}</div>`}
				</div>
			</div>
		`;
	}

	render_notification_item(item) {
		if (!item) return "";
		if (item.type === "view") {
			return `
				<button class="cp-console-notification-item" type="button" data-open-console-view="${this.escape(item.view || "")}" ${item.rfqFilter ? `data-rfq-filter="${this.escape(item.rfqFilter)}"` : ""}>
					<span>
						<strong>${this.escape(item.title || "")}</strong>
						<em>${this.escape(item.detail || "")}</em>
					</span>
					${this.status_pill(item.status || __("Pending"), item.color || "gray")}
				</button>
			`;
		}
		return `
			<button class="cp-console-notification-item" type="button" data-modal="rfq" data-name="${this.escape(item.reference_name || "")}">
				<span>
					<strong>${this.escape(item.reference_name || item.name || "")}</strong>
					<em>${this.escape(this.notification_task_detail(item))}</em>
				</span>
				${this.status_pill(this.notification_task_status(item), this.notification_task_color(item))}
			</button>
		`;
	}

	get_notification_sections() {
		if (!this.data) return [];
		const summary = this.data.summary || {};
		const sections = [];
		const assignedTasks = (this.data.my_opening_tasks || []).slice(0, 6);
		if (assignedTasks.length) {
			sections.push({
				label: __("Assigned to You"),
				items: assignedTasks,
			});
		}

		const queues = [];
		if (this.can_view("requisitions") && this.data.can_approve_requisition && Number(summary.pending_requisition_approvals || 0) > 0) {
			queues.push({
				type: "view",
				view: "requisitions",
				title: __("Requisition Approvals"),
				detail: __("{0} requisitions awaiting approval action", [this.int(summary.pending_requisition_approvals || 0)]),
				status: __("Approval Queue"),
				color: "orange",
			});
		}
		if (this.can_view("vendor-registrations") && this.data.can_approve_vendor_registration && Number(summary.pending_vendor_registrations || 0) > 0) {
			queues.push({
				type: "view",
				view: "vendor-registrations",
				title: __("Vendor Registrations"),
				detail: __("{0} registrations awaiting review", [this.int(summary.pending_vendor_registrations || 0)]),
				status: __("Review Queue"),
				color: "blue",
			});
		}
		if (this.can_view("rfqs") && Number(summary.rfqs_due_for_opening || 0) > 0) {
			queues.push({
				type: "view",
				view: "rfqs",
				rfqFilter: "technical_opened",
				title: __("Bid Opening Queue"),
				detail: __("{0} RFQs are due for committee opening work", [this.int(summary.rfqs_due_for_opening || 0)]),
				status: __("Technical Opening"),
				color: "blue",
			});
		}
		const evaluationApproved = this.get_rfq_summary_count("evaluation_approved");
		if (this.can_view("rfqs") && evaluationApproved > 0) {
			queues.push({
				type: "view",
				view: "rfqs",
				rfqFilter: "evaluation_approved",
				title: __("Commercial Bid Ready"),
				detail: __("{0} RFQs are ready for commercial opening", [this.int(evaluationApproved)]),
				status: __("Ready"),
				color: "green",
			});
		}
		const approvalPending = this.get_rfq_summary_count("approval_pending");
		if (this.can_view("rfqs") && approvalPending > 0) {
			queues.push({
				type: "view",
				view: "rfqs",
				rfqFilter: "approval_pending",
				title: __("Technical Evaluation Approval"),
				detail: __("{0} RFQs are awaiting final technical approval", [this.int(approvalPending)]),
				status: __("Approval Pending"),
				color: "orange",
			});
		}
		if (queues.length) {
			sections.push({
				label: __("Operational Queues"),
				items: queues,
			});
		}
		return sections;
	}

	get_rfq_summary_count(filterKey) {
		const rfqCounts = (this.rfqPayload && this.rfqPayload.summary_counts) || {};
		if (rfqCounts && Object.prototype.hasOwnProperty.call(rfqCounts, filterKey)) {
			return Number(rfqCounts[filterKey] || 0);
		}
		const rows = (this.data && this.data.recent_rfqs) || [];
		if (!rows.length) return 0;
		if (filterKey === "evaluation_approved") {
			return rows.filter((row) => (row.bid_status_label || "").includes("Evaluation Approved")).length;
		}
		if (filterKey === "approval_pending") {
			return rows.filter((row) => (row.bid_status_label || "").includes("Technical Final Approval Pending")).length;
		}
		return 0;
	}

	notification_task_detail(row) {
		if (!row) return "";
		if (row.task_type === "technical_final_approval") {
			return __("Final technical approval");
		}
		const stage = row.opening_stage || "technical";
		return stage === "commercial" ? __("Commercial bid opening") : __("Technical bid opening");
	}

	notification_task_status(row) {
		if (!row) return __("Pending");
		if (row.task_type === "technical_final_approval") {
			return __("Approval Pending");
		}
		const stage = row.opening_stage || "technical";
		return stage === "commercial" ? __("Commercial Opening") : __("Technical Opening");
	}

	notification_task_color(row) {
		if (!row) return "gray";
		if (row.task_type === "technical_final_approval") return "orange";
		return (row.opening_stage || "technical") === "commercial" ? "green" : "blue";
	}

	render_table(rows, columns) {
		if (!rows.length) {
			this.set_content(`<div class="cp-console-empty">${__("No records found for this view.")}</div>`);
			return;
		}
		this.set_content(`
			<div class="cp-console-table-wrap">
				<table class="table table-bordered cp-console-table">
					<thead><tr>${columns.map((col) => `<th>${this.escape(col.label)}</th>`).join("")}</tr></thead>
					<tbody>${rows.map((row) => `<tr>${columns.map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}</tr>`).join("")}</tbody>
				</table>
			</div>
		`);
	}

	render_rfqs_view() {
		const payload = this.rfqPayload || { rows: [], summary_counts: {}, has_more: false };
		const rows = payload.rows || [];
		if (!rows.length) {
			this.set_content(`<div class="cp-console-empty">${__("No RFQs match the current search or summary filter.")}</div>`);
			return;
		}
		const columns = this.rfq_columns();
		const summary = this.get_rfq_view_summary(payload);
		this.set_content(`
			<div class="cp-console-cards cp-console-cards-compact">
				${summary.map((card) => `
					<button class="cp-console-card cp-console-card-compact ${this.rfqSummaryFilter === card.filter ? "is-active" : ""}" type="button" data-rfq-summary-filter="${this.escape(card.filter)}">
						<span>${this.escape(card.label)}</span>
						<strong>${this.int(card.value)}</strong>
						<em>${this.escape(card.detail)}</em>
					</button>
				`).join("")}
			</div>
			<div class="cp-console-table-wrap">
				<table class="table table-bordered cp-console-table">
					<thead><tr>${columns.map((col) => `<th>${this.escape(col.label)}</th>`).join("")}</tr></thead>
					<tbody>${rows.map((row) => `<tr>${columns.map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}</tr>`).join("")}</tbody>
				</table>
			</div>
			${this.render_rfq_pager(payload)}
		`);
	}

	get_rfq_view_summary(payload) {
		const counts = (payload && payload.summary_counts) || {};
		return [
			{
				filter: "all",
				label: __("Matching RFQs"),
				value: counts.all || 0,
				detail: __("RFQs matching the current search"),
			},
			{
				filter: "awaiting_quotes",
				label: __("Awaiting Quotes"),
				value: counts.awaiting_quotes || 0,
				detail: __("Still open to suppliers"),
			},
			{
				filter: "technical_opened",
				label: __("Technical Opened"),
				value: counts.technical_opened || 0,
				detail: __("Technical bids unsealed"),
			},
			{
				filter: "evaluation_approved",
				label: __("Evaluation Approved"),
				value: counts.evaluation_approved || 0,
				detail: __("Ready for commercial opening"),
			},
			{
				filter: "commercial_opened",
				label: __("Commercial Opened"),
				value: counts.commercial_opened || 0,
				detail: __("Commercial bids available"),
			},
			{
				filter: "approval_pending",
				label: __("Approval Pending"),
				value: counts.approval_pending || 0,
				detail: __("Awaiting final technical approval"),
			},
		];
	}

	render_rfq_pager(payload = {}) {
		const loaded = (payload.rows || []).length;
		const filteredCount = this.int(payload.filtered_count || loaded);
		if (!payload.has_more) {
			return `<div class="cp-console-load-more-row"><span>${__("Showing {0} RFQs", [filteredCount])}</span></div>`;
		}
		return `<div class="cp-console-load-more-row">
			<button class="btn btn-default cp-console-load-more-rfqs" type="button">${__("Load More")}</button>
			<span>${__("Showing {0} of {1} RFQs", [this.int(loaded), filteredCount])}</span>
		</div>`;
	}

	load_requisition_items(options = {}) {
		if (!this.data) return;
		if (!options.silent) {
			this.wrapper.find(".cp-console-content").html(`<div class="cp-console-loading">${__("Loading requisition items...")}</div>`);
		}
		if (options.reset) this.selectedRequisitionItems = new Set();
		const cacheKey = this.get_requisition_items_cache_key();
		if (!options.force && this.prefetchCache[cacheKey]) {
			this.requisitionItemPayload = this.prefetchCache[cacheKey];
			this.render_requisition_items_view();
			return;
		}
		frappe.call({
			method: "vendor_app.api.console.get_requisition_item_pool",
			args: {
				company: this.company,
				search: this.searchText || "",
				limit_start: 0,
				limit: 150,
				include_fully_sourced: this.includeFullySourcedItems ? 1 : 0,
			},
			callback: (r) => {
				this.requisitionItemPayload = r.message || { rows: [] };
				if (options.preserveSelections) this.reconcile_requisition_item_selection();
				this.prefetchCache[cacheKey] = this.requisitionItemPayload;
				this.render_requisition_items_view();
			},
			error: () => {
				this.wrapper.find(".cp-console-content").html(`<div class="cp-console-empty text-danger">${__("Unable to load requisition items.")}</div>`);
			},
		});
	}

	reconcile_requisition_item_selection() {
		const valid = new Set(
			((this.requisitionItemPayload && this.requisitionItemPayload.rows) || [])
				.filter((row) => Number(row.remaining_qty || 0) > 0)
				.map((row) => row.name)
		);
		this.selectedRequisitionItems = new Set(
			Array.from(this.selectedRequisitionItems || []).filter((name) => valid.has(name))
		);
	}

	render_requisition_items_view() {
		const payload = this.requisitionItemPayload || { rows: [] };
		const rows = payload.rows || [];
		const selectableRows = rows.filter((row) => row.remaining_qty > 0);
		const allSelected = selectableRows.length && selectableRows.every((row) => this.selectedRequisitionItems.has(row.name));
		const columns = this.requisition_item_columns();
		const groupedRows = this.render_requisition_item_grouped_rows(rows, columns);
		this.set_content(`
			<div class="cp-console-source-toolbar">
				<div class="cp-console-source-status">
					<strong>${this.escape(String(this.selectedRequisitionItems.size))}</strong>
					<span>${__("selected for RFQ")}</span>
				</div>
				<label class="cp-console-toolbar-check">
					<input type="checkbox" class="cp-console-include-sourced" ${this.includeFullySourcedItems ? "" : "checked"}>
					<span>${__("Hide fully sourced")}</span>
				</label>
				<button class="btn btn-primary cp-console-generate-selected-rfq" type="button" ${this.selectedRequisitionItems.size ? "" : "disabled"}>${__("Generate RFQ")}</button>
			</div>
			${rows.length ? `
				<div class="cp-console-table-wrap">
					<table class="table table-bordered cp-console-table">
						<thead><tr>
							<th><input type="checkbox" class="cp-console-source-select-all" ${allSelected ? "checked" : ""}></th>
							${columns.map((col) => `<th>${this.escape(col.label)}</th>`).join("")}
						</tr></thead>
						<tbody>${groupedRows}</tbody>
					</table>
				</div>
			` : `<div class="cp-console-empty">${__("No open requisition items found.")}</div>`}
		`);
	}

	requisition_item_columns() {
		return [
			{ label: __("Item"), render: (row) => this.escape(row.item_code || row.item_name || "") },
			{ label: __("Requested"), render: (row) => this.format_qty(row.qty, row.uom) },
			{ label: __("RFQ Qty"), render: (row) => this.format_qty(row.rfq_qty, row.uom) },
			{ label: __("PO Qty"), render: (row) => this.format_qty(row.po_qty || row.ordered_qty, row.uom) },
			{ label: __("Balance"), render: (row) => this.format_qty(row.remaining_qty, row.uom) },
			{ label: __("Required By"), key: "schedule_date" },
			{ label: __("Requested By"), key: "owner" },
			{ label: __("Status"), render: (row) => this.status_pill(row.sourcing_status, this.sourcing_status_color(row.sourcing_status)) },
		];
	}

	render_requisition_item_grouped_rows(rows, columns) {
		const groups = [];
		rows.forEach((row) => {
			let group = groups.find((item) => item.name === row.material_request);
			if (!group) {
				group = { name: row.material_request, rows: [] };
				groups.push(group);
			}
			group.rows.push(row);
		});
		return groups.map((group) => {
			const first = group.rows[0] || {};
			const openRows = group.rows.filter((row) => Number(row.remaining_qty || 0) > 0);
			const allRowsSelected = openRows.length && openRows.every((row) => this.selectedRequisitionItems.has(row.name));
			return `
				<tr class="cp-console-source-group-row">
					<td>
						${openRows.length ? `<input type="checkbox" class="cp-console-source-group-select" data-requisition="${this.escape(group.name)}" ${allRowsSelected ? "checked" : ""}>` : ""}
					</td>
					<td colspan="${columns.length}">
						<div class="cp-console-source-group">
							<button class="btn btn-xs btn-default cp-console-source-group-title" type="button" data-requisition-items="${this.escape(group.name)}">${this.escape(group.name)}</button>
							${this.status_pill(first.requisition_sourcing_status || __("Not Sourced"), this.sourcing_status_color(first.requisition_sourcing_status))}
							<span>${this.int(group.rows.length)} ${group.rows.length === 1 ? __("item") : __("items")}</span>
							<span>${__("Requested by")}: ${this.escape(first.owner || "")}</span>
							<span>${__("Required by")}: ${this.escape(first.schedule_date || "")}</span>
						</div>
					</td>
				</tr>
				${group.rows.map((row) => `<tr class="cp-console-source-item-row">
					<td>${row.remaining_qty > 0 ? `<input type="checkbox" class="cp-console-source-item-select" data-item="${this.escape(row.name)}" ${this.selectedRequisitionItems.has(row.name) ? "checked" : ""}>` : ""}</td>
					${columns.map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}
				</tr>`).join("")}
			`;
		}).join("");
	}

	toggle_requisition_item_selection(input) {
		const item = $(input).data("item");
		if (!item) return;
		if ($(input).is(":checked")) {
			this.selectedRequisitionItems.add(item);
		} else {
			this.selectedRequisitionItems.delete(item);
		}
		this.render_requisition_items_view();
	}

	toggle_requisition_group_selection(input) {
		const requisition = $(input).data("requisition");
		const checked = $(input).is(":checked");
		if (!requisition) return;
		const rows = ((this.requisitionItemPayload && this.requisitionItemPayload.rows) || [])
			.filter((row) => row.material_request === requisition && row.remaining_qty > 0);
		rows.forEach((row) => {
			if (checked) {
				this.selectedRequisitionItems.add(row.name);
			} else {
				this.selectedRequisitionItems.delete(row.name);
			}
		});
		this.render_requisition_items_view();
	}

	toggle_all_requisition_item_selection(checked) {
		const rows = ((this.requisitionItemPayload && this.requisitionItemPayload.rows) || []).filter((row) => row.remaining_qty > 0);
		rows.forEach((row) => {
			if (checked) {
				this.selectedRequisitionItems.add(row.name);
			} else {
				this.selectedRequisitionItems.delete(row.name);
			}
		});
		this.render_requisition_items_view();
	}

	render_suppliers_view() {
		const payload = this.supplierPayload || { rows: this.data.recent_suppliers || [], has_more: false };
		const rows = payload.rows || [];
		if (!rows.length) {
			let emptyMessage = this.searchText ? __("No suppliers found for this search.") : __("No suppliers found.");
			if (this.onlySwitchSuppliers) emptyMessage = __("No suppliers with switch-enabled portal users found.");
			this.set_content(`<div class="cp-console-empty">${emptyMessage}</div>`);
			return;
		}
		const columns = this.supplier_columns();
		this.set_content(`
			<div class="cp-console-table-legend">
				<span><i class="cp-console-legend-dot is-primary-email"></i>${__("Primary email account")}</span>
				<span><i class="cp-console-legend-dot is-portal-email"></i>${__("Portal user account")}</span>
				<span><i class="cp-console-legend-dot is-switch-user"></i>${__("Switch-enabled login")}</span>
			</div>
			<div class="cp-console-table-wrap">
				<table class="table table-bordered cp-console-table">
					<thead><tr>${columns.map((col) => `<th>${this.escape(col.label)}</th>`).join("")}</tr></thead>
					<tbody>${rows.map((row) => `<tr>${columns.map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}</tr>`).join("")}</tbody>
				</table>
			</div>
			${this.render_supplier_pager(payload)}
		`);
	}

	render_supplier_pager(payload = {}) {
		const loaded = (payload.rows || []).length;
		if (!payload.has_more) {
			return `<div class="cp-console-load-more-row"><span>${__("{0} suppliers loaded", [this.int(loaded)])}</span></div>`;
		}
		return `<div class="cp-console-load-more-row">
			<button class="btn btn-default cp-console-load-more-suppliers" type="button">${__("Load More")}</button>
			<span>${__("Showing {0} suppliers", [this.int(loaded)])}</span>
		</div>`;
	}

	load_more_suppliers() {
		const payload = this.supplierPayload || {};
		if (!payload.has_more || this.supplierLoadInFlight) return;
		this.load_suppliers({ start: payload.next_start || (payload.rows || []).length, append: true });
	}

	maybe_auto_load_more_suppliers(tableWrap) {
		if (this.currentView !== "suppliers") return;
		const payload = this.supplierPayload || {};
		if (!payload.has_more || this.supplierLoadInFlight) return;
		const node = tableWrap;
		if (!node || node.scrollHeight <= node.clientHeight) return;
		const distanceFromBottom = node.scrollHeight - node.scrollTop - node.clientHeight;
		if (distanceFromBottom > 180) return;
		this.load_more_suppliers();
	}

	load_suppliers({ start = 0, append = false, reset = false, silent = false, force = false } = {}) {
		if (!this.can_view("suppliers")) return;
		if (this.supplierLoadInFlight) return;
		const requestedStart = reset ? 0 : start;
		const cacheKey = this.get_suppliers_cache_key(requestedStart);
		if (!force && this.prefetchCache[cacheKey]) {
			const cachedPayload = this.prefetchCache[cacheKey];
			if (append) {
				const existingRows = (this.supplierPayload && this.supplierPayload.rows) || [];
				const seen = new Set(existingRows.map((row) => row.name));
				this.supplierPayload = {
					...cachedPayload,
					rows: existingRows.concat((cachedPayload.rows || []).filter((row) => !seen.has(row.name))),
					limit_start: 0,
				};
			} else {
				this.supplierPayload = cachedPayload;
			}
			this.data = this.data || {};
			this.data.recent_suppliers = this.supplierPayload.rows || [];
			this.render_suppliers_view();
			return;
		}
		this.supplierLoadInFlight = true;
		if (!append && !silent) {
			this.wrapper.find(".cp-console-content").html(`<div class="cp-console-loading">${__("Loading suppliers...")}</div>`);
		} else if (append) {
			this.wrapper.find(".cp-console-load-more-suppliers").prop("disabled", true).text(__("Loading..."));
		}
		frappe.call({
			method: "vendor_app.api.console.get_suppliers",
			args: { search: this.searchText || "", limit_start: requestedStart, limit: 50, only_switch_users: this.onlySwitchSuppliers ? 1 : 0 },
			callback: (r) => {
				const payload = r.message || { rows: [], has_more: false };
				if (append) {
					const existingRows = (this.supplierPayload && this.supplierPayload.rows) || [];
					const seen = new Set(existingRows.map((row) => row.name));
					payload.rows = existingRows.concat((payload.rows || []).filter((row) => !seen.has(row.name)));
					payload.limit_start = 0;
				}
				this.prefetchCache[cacheKey] = payload;
				this.supplierPayload = payload;
				this.data = this.data || {};
				this.data.recent_suppliers = payload.rows || [];
				this.supplierLoadInFlight = false;
				this.render_suppliers_view();
			},
			error: () => {
				this.supplierLoadInFlight = false;
				this.wrapper.find(".cp-console-content").html(`<div class="cp-console-empty text-danger">${__("Unable to load suppliers.")}</div>`);
			},
		});
	}

	load_more_rfqs() {
		const payload = this.rfqPayload || {};
		if (!payload.has_more || this.rfqLoadInFlight) return;
		this.load_rfqs({ start: payload.next_start || (payload.rows || []).length, append: true });
	}

	load_rfqs({ start = 0, append = false, reset = false, silent = false, force = false } = {}) {
		if (this.rfqLoadInFlight) return;
		const requestedStart = reset ? 0 : start;
		const cacheKey = this.get_rfqs_cache_key(requestedStart);
		if (!force && this.prefetchCache[cacheKey]) {
			const cachedPayload = this.prefetchCache[cacheKey];
			if (append) {
				const existingRows = (this.rfqPayload && this.rfqPayload.rows) || [];
				const seen = new Set(existingRows.map((row) => row.name));
				this.rfqPayload = {
					...cachedPayload,
					rows: existingRows.concat((cachedPayload.rows || []).filter((row) => !seen.has(row.name))),
					limit_start: 0,
				};
			} else {
				this.rfqPayload = cachedPayload;
			}
			this.render_rfqs_view();
			return;
		}
		this.rfqLoadInFlight = true;
		if (!append && !silent) {
			this.wrapper.find(".cp-console-content").html(`<div class="cp-console-loading">${__("Loading RFQs...")}</div>`);
		} else if (append) {
			this.wrapper.find(".cp-console-load-more-rfqs").prop("disabled", true).text(__("Loading..."));
		}
		frappe.call({
			method: "vendor_app.api.console.get_rfqs",
			args: {
				company: this.company,
				search: this.searchText || "",
				limit_start: requestedStart,
				limit: 50,
				summary_filter: this.rfqSummaryFilter || "all",
			},
			callback: (r) => {
				const payload = r.message || { rows: [], has_more: false, summary_counts: {} };
				if (append) {
					const existingRows = (this.rfqPayload && this.rfqPayload.rows) || [];
					const seen = new Set(existingRows.map((row) => row.name));
					payload.rows = existingRows.concat((payload.rows || []).filter((row) => !seen.has(row.name)));
					payload.limit_start = 0;
				}
				this.prefetchCache[cacheKey] = payload;
				this.rfqPayload = payload;
				this.rfqLoadInFlight = false;
				this.render_rfqs_view();
			},
			error: () => {
				this.rfqLoadInFlight = false;
				this.wrapper.find(".cp-console-content").html(`<div class="cp-console-empty text-danger">${__("Unable to load RFQs.")}</div>`);
			},
		});
	}

	action_log_columns() {
		return [
			{ label: __("When"), key: "action_time" },
			{ label: __("User"), key: "user" },
			{ label: __("Action"), key: "action" },
			{
				label: __("Document"),
				render: (row) => {
					if (!row.reference_name) return "";
					if (row.reference_doctype === "Material Request") {
						return `<button class="btn btn-xs btn-default" data-form-modal="Material Request" data-name="${this.escape(row.reference_name)}">${this.escape(row.reference_name)}</button>`;
					}
					return this.escape(row.reference_name);
				},
			},
			{ label: __("Details"), key: "details" },
		];
	}

	requisition_columns() {
		return [
			{ label: __("Requisition"), render: (row) => `<button class="btn btn-xs btn-default" data-form-modal="Material Request" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
			{ label: __("Type"), key: "material_request_type" },
			{ label: __("Date"), key: "transaction_date" },
			{ label: __("Required By"), key: "schedule_date" },
			{ label: __("ERP Status"), render: (row) => this.status_pill(row.status || __("Draft"), row.status_color || "gray") },
			{ label: __("Approval"), render: (row) => this.status_pill(row.approval_state || __("Draft"), row.approval_color || "gray") },
			{ label: __("Requested By"), key: "owner" },
			{ label: __("Action"), render: (row) => this.render_requisition_actions(row) },
		];
	}


	render_requisition_actions(row) {
		const state = row.approval_state || "Draft";
		const buttons = [
			`<button class="btn btn-xs btn-default" data-requisition-items="${this.escape(row.name)}">${__("Items")}</button>`,
			`<button class="btn btn-xs btn-default" data-form-modal="Material Request" data-name="${this.escape(row.name)}">${__("Open")}</button>`,
		];
		if (this.data && this.data.can_approve_requisition && state === "Pending Approval") {
			buttons.push(`<button class="btn btn-xs btn-primary" data-requisition-approve="${this.escape(row.name)}">${__("Approve")}</button>`);
			buttons.push(`<button class="btn btn-xs btn-danger" data-requisition-return="${this.escape(row.name)}">${__("Return")}</button>`);
		}
		return `<div class="cp-console-row-actions">${buttons.join(" ")}</div>`;
	}

	rfq_columns() {
		return [
			{ label: __("RFQ"), render: (row) => `<button class="btn btn-xs btn-default" data-modal="rfq" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
			{ label: __("Title"), key: "title" },
			{ label: __("Closing"), render: (row) => this.escape(`${row.closing_date || ""} ${row.closing_time || ""}`.trim()) },
			{ label: __("Status"), render: (row) => this.status_pill(row.bid_status_label, row.bid_status_color) },
			{ label: __("Suppliers"), key: "supplier_count" },
			{ label: __("Action"), render: (row) => this.render_rfq_evaluation_action(row) },
		];
	}

	render_rfq_evaluation_action(row) {
		const actions = [];
		if (row.my_technical_evaluation) {
			actions.push(`<button class="btn btn-xs btn-default" data-form-modal="Vendor Technical Evaluation" data-name="${this.escape(row.my_technical_evaluation)}">${__("Open My Evaluation")}</button>`);
		}
		if (row.my_opening_todo && row.my_opening_stage === "commercial" && row.can_open_commercial_bid) {
			actions.push(`<button class="btn btn-xs btn-success cp-console-open-bid" data-rfq="${this.escape(row.name)}" data-stage="commercial" data-todo="${this.escape(row.my_opening_todo)}">${__("Open Commercial Bid")}</button>`);
		}
		if (row.can_send_technical_final_approval) {
			actions.push(`<button class="btn btn-xs btn-primary" data-rfq-final-approval="${this.escape(row.name)}">${__("Send for Approval")}</button>`);
		}
		if (row.my_final_approval_evaluation) {
			actions.push(`<button class="btn btn-xs btn-warning" data-rfq-approval-review="${this.escape(row.name)}">${__("Approve Technical Evaluation")}</button>`);
		}
		if ((row.bid_status_label || "").startsWith("Technical Opened") && !(row.technical_evaluation_count || 0)) {
			actions.push(`<button class="btn btn-xs btn-primary" data-rfq-evaluation="${this.escape(row.name)}">${__("Send for Evaluation")}</button>`);
		}
		return actions.join(" ");
	}

	sq_columns() {
		return [
			{ label: __("Quotation"), render: (row) => `<button class="btn btn-xs btn-default" data-modal="supplier-quotation" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
			{ label: __("Supplier"), key: "supplier" },
			{ label: __("RFQ"), key: "request_for_quotation" },
			{ label: __("Bid Status"), render: (row) => this.status_pill(row.submission_status || row.status, row.status_color || "gray") },
			{ label: __("Total"), render: (row) => this.can_show_quotation_total(row) ? this.money(row.grand_total, row.currency) : this.status_pill(__("Commercial Sealed"), "orange") },
		];
	}

	purchase_order_columns() {
		return [
			{ label: __("Purchase Order"), render: (row) => `<button class="btn btn-xs btn-default" data-form-modal="Purchase Order" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
			{ label: __("Supplier"), key: "supplier" },
			{ label: __("Date"), key: "transaction_date" },
			{ label: __("Required By"), key: "schedule_date" },
			{ label: __("Status"), render: (row) => this.status_pill(row.status || __("Draft"), row.status_color || "gray") },
			{ label: __("Received"), render: (row) => `${this.escape(this.format_percent(row.per_received))}` },
			{ label: __("Billed"), render: (row) => `${this.escape(this.format_percent(row.per_billed))}` },
			{ label: __("Total"), render: (row) => this.money(row.grand_total, row.currency) },
		];
	}

	vendor_registration_columns() {
		return [
			{ label: __("Registration"), render: (row) => `<button class="btn btn-xs btn-default" data-modal="vendor-registration" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
			{ label: __("Company"), render: (row) => this.escape(row.company_name || row.supplier || "-") },
			{ label: __("Contact"), render: (row) => this.escape(row.primary_contact_name || row.email || "-") },
			{ label: __("Status"), render: (row) => this.status_pill(row.status || __("Draft"), row.status_color || "gray") },
			{ label: __("Requirements"), render: (row) => this.escape(__("{0}/{1} accepted, {2} open", [row.accepted_count || 0, row.required_count || 0, row.pending_required_count || 0])) },
			{ label: __("Updated"), render: (row) => this.relative_time(row.modified) },
			{ label: __("Action"), render: (row) => this.render_vendor_registration_actions(row) },
		];
	}

	render_vendor_registration_actions(row) {
		const buttons = [
			`<button class="btn btn-xs btn-default" data-modal="vendor-registration" data-name="${this.escape(row.name)}">${__("Review")}</button>`,
		];
		if (this.data && this.data.can_approve_vendor_registration && row.status === "Pending Review") {
			if ((row.attached_count || 0) > 0 && (row.pending_required_count || 0) > 0) {
				buttons.push(`<button class="btn btn-xs btn-default" data-vendor-registration-accept="${this.escape(row.name)}">${__("Accept Attached")}</button>`);
			}
			if ((row.pending_required_count || 0) === 0) {
				buttons.push(`<button class="btn btn-xs btn-primary" data-vendor-registration-approve="${this.escape(row.name)}">${__("Approve")}</button>`);
			}
			buttons.push(`<button class="btn btn-xs btn-danger" data-vendor-registration-reject="${this.escape(row.name)}">${__("Reject")}</button>`);
		}
		return `<div class="cp-console-row-actions">${buttons.join(" ")}</div>`;
	}

	supplier_columns() {
		return [
			{ label: __("Supplier"), render: (row) => `<button class="btn btn-xs btn-default" data-modal="supplier" data-name="${this.escape(row.name)}">${this.escape(row.supplier_name || row.name)}</button>` },
			{ label: __("Group"), key: "supplier_group" },
			{ label: __("Country"), key: "country" },
			{ label: __("Portal Users"), render: (row) => this.render_supplier_portal_action(row) },
			{ label: __("Updated"), render: (row) => this.relative_time(row.modified) },
		];
	}

	render_supplier_portal_action(row) {
		const users = row.portal_users || [];
		const canManage = this.data && this.data.can_manage_setup && this.can_action("suppliers", "allow_manage");
		if (users.length) {
			const primaryEmail = (row.primary_email || "").toLowerCase();
			return `<div class="cp-console-portal-users">
				${users.map((user) => this.render_supplier_portal_user_pill(user, primaryEmail)).join("")}
				${canManage ? `<button class="btn btn-xs btn-default" data-supplier-portal-setup="${this.escape(row.name || "")}">${__("Manage")}</button>` : ""}
			</div>`;
		}
		if (!canManage) {
			return this.status_pill(__("No Portal User"), "red");
		}
		return `<button class="btn btn-xs btn-danger" data-supplier-portal-setup="${this.escape(row.name || "")}">${__("Manage Portal User")}</button>`;
	}

	render_supplier_portal_user_pill(portalUser, primaryEmail) {
		const user = typeof portalUser === "string" ? portalUser : portalUser.user;
		const canSwitch = typeof portalUser === "object" && !!portalUser.can_switch;
		const isPrimary = primaryEmail && String(user || "").toLowerCase() === primaryEmail;
		const classes = ["cp-console-portal-user-pill"];
		if (isPrimary) classes.push("is-primary");
		if (canSwitch) classes.push("can-switch");
		return `<button class="${classes.join(" ")}" type="button" data-form-modal="User" data-name="${this.escape(user)}">${this.escape(user)}${canSwitch ? `<span class="cp-console-switch-user-badge">${__("Switch")}</span>` : ""}</button>`;
	}

	relative_time(value) {
		if (!value) return "";
		if (frappe.datetime && frappe.datetime.prettyDate) {
			return this.escape(frappe.datetime.prettyDate(value));
		}
		if (window.moment) {
			return this.escape(moment(value).fromNow());
		}
		return this.escape(value);
	}

	committee_columns() {
		return [
			{ label: __("Committee"), render: (row) => `<button class="btn btn-xs btn-default" data-committee-setup="${this.escape(row.name)}">${this.escape(row.committee_name || row.name)}</button>` },
			{ label: __("Members"), key: "member_count" },
			{ label: __("Required"), key: "minimum_no_of_members_needed_to_open" },
			{ label: __("Status"), render: (row) => this.status_pill(row.disabled ? __("Disabled") : __("Enabled"), row.disabled ? "gray" : "green") },
			{ label: __("Action"), render: (row) => `<button class="btn btn-xs btn-default" data-committee-setup="${this.escape(row.name)}">${__("Manage")}</button>` },
		];
	}

	todo_columns() {
		return [
			{ label: __("RFQ"), render: (row) => `<button class="btn btn-xs btn-default" data-modal="todo" data-name="${this.escape(row.name)}">${this.escape(row.reference_name || "")}</button>` },
			{ label: __("Assigned To"), key: "allocated_to" },
			{ label: __("Action"), render: (row) => this.render_opening_task_action(row) },
			{ label: __("Due"), render: (row) => this.escape(`${row.closing_date || row.date || ""} ${row.closing_time || row.due_time || ""}`.trim()) },
		];
	}

	render_opening_task_action(row) {
		if (row.task_type === "technical_final_approval") {
			if (row.status !== "Open") {
				return this.status_pill(__("Completed"), "green");
			}
			return `<button class="btn btn-xs btn-primary" type="button" data-technical-approval-task="${this.escape(row.name)}" data-evaluation="${this.escape(row.technical_evaluation || "")}" data-rfq="${this.escape(row.reference_name || "")}">${__("Complete Final Approval")}</button>`;
		}
		const stage = row.opening_stage || "technical";
		if (stage === "complete") {
			return this.status_pill(__("Opening Complete"), "green");
		}
		if (row.status !== "Open") {
			return this.status_pill(this.opening_action_label(row.status), "green");
		}
		if (!["technical", "commercial"].includes(stage)) {
			return this.status_pill(this.opening_action_label(row.status), "blue");
		}
		const label = stage === "technical" ? __("Open Technical Bid") : __("Open Commercial Bid");
		return `<button class="btn btn-xs btn-primary cp-console-open-bid" type="button" data-rfq="${this.escape(row.reference_name)}" data-stage="${this.escape(stage)}" data-todo="${this.escape(row.name)}">${this.escape(label)}</button>`;
	}

	render_committees_view() {
		const rows = this.get_filtered(this.data.committees || []);
		const action = this.data.can_manage_setup && this.can_action("committee", "allow_manage") ? `<div class="cp-console-view-actions"><button class="btn btn-primary btn-sm cp-console-new-committee" type="button">${__("New Committee")}</button></div>` : "";
		if (!rows.length) {
			this.set_content(`${action}<div class="cp-console-empty">${__("No committees found.")}</div>`);
			return;
		}
		this.set_content(`${action}<div class="cp-console-table-wrap"><table class="table table-bordered cp-console-table"><thead><tr>${this.committee_columns().map((col) => `<th>${this.escape(col.label)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${this.committee_columns().map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
	}

	get_document_links() {
		return [
			{
				title: __("C&P Process Map"),
				description: __("Swimlane view of the C&P implementation flow and requirement coverage."),
				url: "/cp_process_map",
			},
			{
				title: __("Supplier User Creation Log"),
				description: __("Audit reference for supplier contact cleanup, portal user creation, and switch-user test access."),
				url: "/user_creation_log",
			},
		];
	}

	render_documentation_hub() {
		const docs = this.get_document_links();
		this.set_content(`
			<div class="cp-console-doc-grid">
				${docs.map((doc) => `
					<button class="cp-console-doc-card" type="button" data-doc-modal="${this.escape(doc.url)}" data-title="${this.escape(doc.title)}">
						<strong>${this.escape(doc.title)}</strong>
						<span>${this.escape(doc.description)}</span>
					</button>
				`).join("")}
			</div>
		`);
	}

	load_development_tools() {
		this.set_content(`<div class="cp-console-loading">${__("Loading development tools...")}</div>`);
		frappe.call({
			method: "vendor_app.api.console.get_vendor_development_tools",
			callback: (r) => {
				this.developmentToolsPayload = r.message || {};
				this.render_development_tools(this.developmentToolsPayload);
			},
			error: () => this.set_content(`<div class="cp-console-empty text-danger">${__("Unable to load development tools.")}</div>`),
		});
	}

	render_development_tools(payload = {}) {
		const summary = payload.summary || {};
		const stories = payload.stories || [];
		this.set_content(`
			<div class="cp-console-requirements">
				<div class="cp-console-requirement-kpis">
					${this.requirement_kpi(__("Key Docs"), summary.key_docs || 0, __("Core delivery references"))}
					${this.requirement_kpi(__("Build Logs"), summary.build_logs || 0, __("Recorded implementation history"))}
					${this.requirement_kpi(__("Epics"), summary.epics || 0, __("Backlog workstreams"))}
					${this.requirement_kpi(__("Stories"), summary.stories || 0, __("Trackable implementation slices"))}
					${this.requirement_kpi(__("Stories Done"), summary.stories_done || 0, __("Completed user stories"))}
					${this.requirement_kpi(__("In Progress"), summary.stories_in_progress || 0, __("Stories actively being worked"))}
					${this.requirement_kpi(__("Proposed"), summary.stories_proposed || 0, __("Stories not yet started"))}
				</div>
				<div class="cp-console-doc-grid cp-console-devtool-grid">
					${this.development_tool_card(__("Requirements"), __("Requirement tracker used by the C&P team for implementation coverage and delivery notes."), { view: "requirements", action: __("Open Requirements") })}
					${this.development_tool_card(__("PRD"), __("Product scope, workflows, personas, and roadmap framing for the vendor platform."), { path: "docs-vendor/PRD.md", action: __("Open PRD") })}
					${this.development_tool_card(__("Backlog"), __("Epic roadmap, user stories, and implementation structure for current and upcoming work."), { path: "docs-vendor/backlog/README.md", action: __("Open Backlog") })}
					${this.development_tool_card(__("Build Logs"), __("Chronological implementation evidence and verification history."), { path: "docs-vendor/build-logs/index.md", action: __("Open Build Logs") })}
					${this.development_tool_card(__("Development Process"), __("Working conventions for branches, stories, PRs, releases, and handover."), { path: "docs-vendor/DEVELOPMENT_PROCESS.md", action: __("Open Process") })}
				</div>
				<div class="cp-console-section">
					<div class="cp-console-section-head"><strong>${this.escape(__("Story Tracking"))}</strong><span>${__("Tracked from backlog story states")}</span></div>
					<div class="cp-console-story-progress">
						${this.story_progress_pill(__("Done"), summary.stories_done || 0, "green")}
						${this.story_progress_pill(__("In Progress"), summary.stories_in_progress || 0, "blue")}
						${this.story_progress_pill(__("Proposed"), summary.stories_proposed || 0, "gray")}
					</div>
					<p class="cp-console-story-note">${this.escape(__("Stories are tracked from the state declared in backlog story files, while requirement cards continue to track business coverage and scope."))}</p>
				</div>
				<div class="cp-console-section">
					<div class="cp-console-section-head"><strong>${this.escape(__("All User Stories"))}</strong><span>${__("Full story list with current state")}</span></div>
					<div class="cp-console-story-list">
						${stories.length ? stories.map((story) => this.story_list_row(story)).join("") : `<div class="cp-console-empty">${__("No stories found.")}</div>`}
					</div>
				</div>
			</div>
		`);
	}

	story_progress_pill(label, value, color) {
		return `<div class="cp-console-story-progress-pill is-${this.escape(color)}"><strong>${this.int(value)}</strong><span>${this.escape(label)}</span></div>`;
	}

	story_state_pill(value) {
		const color = this.story_state_color(value);
		return `<span class="cp-console-story-state-pill is-${this.escape(color)}">${this.escape(value || __("Proposed"))}</span>`;
	}

	story_list_row(story = {}) {
		const state = story.state || "Proposed";
		const color = this.story_state_color(state);
		return `
			<div class="cp-console-story-list-row is-${this.escape(color)}">
				<div class="cp-console-story-list-main">
					<strong>${this.escape(story.story || story.title || "")}</strong>
					<span>${this.escape(story.title || "")}</span>
				</div>
				<div class="cp-console-story-list-epic">${this.escape(story.epic || "-")}</div>
				<div class="cp-console-story-list-state">${this.story_state_pill(state)}</div>
				<div class="cp-console-story-list-action">
					<button class="btn btn-default btn-sm" type="button" data-docs-markdown="${this.escape(story.path || "")}">${this.escape(__("Open"))}</button>
				</div>
			</div>
		`;
	}

	story_state_color(value) {
		const map = {
			Done: "green",
			"Done ": "green",
			"In progress": "blue",
			"In review": "orange",
			Ready: "gray",
			Proposed: "gray",
			Blocked: "red",
		};
		return map[value] || "gray";
	}

	development_tool_card(title, copy, opts = {}) {
		const action = opts.action || __("Open");
		const button = opts.view
			? `<button class="btn btn-sm btn-primary" type="button" data-open-console-view="${this.escape(opts.view)}">${this.escape(action)}</button>`
			: `<button class="btn btn-sm btn-primary" type="button" data-docs-markdown="${this.escape(opts.path || "")}">${this.escape(action)}</button>`;
		return `<section class="cp-console-doc-card cp-console-devtool-card"><div><strong>${this.escape(title)}</strong><span>${this.escape(copy)}</span></div>${button}</section>`;
	}


	capture_requirement_filters() {
		const filters = {};
		this.wrapper.find("[data-requirement-filter]").each((index, element) => {
			const fieldname = $(element).data("requirement-filter");
			const value = $(element).val();
			if (fieldname && value) filters[fieldname] = value;
		});
		this.requirementFilters = filters;
	}

	load_requirements(options = {}) {
		if (!options.silent) {
			this.set_content(`<div class="cp-console-loading">${__("Loading requirements...")}</div>`);
		}
		const cacheKey = this.get_requirements_cache_key();
		if (!options.force && this.prefetchCache[cacheKey]) {
			this.requirementsPayload = this.prefetchCache[cacheKey];
			this.render_requirements(this.requirementsPayload);
			return;
		}
		frappe.call({
			method: "vendor_app.api.console.get_vendor_requirements",
			args: { filters: this.requirementFilters || {}, search: this.requirementSearch || this.searchText || "", limit: 500 },
			callback: (r) => {
				this.requirementsPayload = r.message || {};
				this.prefetchCache[cacheKey] = this.requirementsPayload;
				this.render_requirements(this.requirementsPayload);
			},
			error: () => this.set_content(`<div class="cp-console-empty text-danger">${__("Unable to load C&P requirements.")}</div>`),
		});
	}

	render_requirements(payload = {}) {
		const rows = payload.rows || [];
		const summary = payload.summary || {};
		const options = payload.options || {};
		const canWrite = !!payload.can_write;
		const currentSearch = this.requirementSearch || this.searchText || "";
		this.wrapper.find(".cp-console-search").val(currentSearch);
		this.set_content(`
			<div class="cp-console-requirements">
				<div class="cp-console-requirement-kpis">
					${this.requirement_kpi(__("Total"), summary.total || rows.length, __("Requirements in view"))}
					${this.requirement_kpi(__("Covered"), (summary.by_coverage_status || {}).Covered || 0, __("Fully available"))}
					${this.requirement_kpi(__("Gaps"), (summary.by_coverage_status || {}).Gap || 0, __("Not yet implemented"))}
					${this.requirement_kpi(__("Extensions"), (summary.by_scope_status || {})["Out of Documented Scope"] || 0, __("Added during implementation"))}
				</div>
				<div class="cp-console-requirement-toolbar">
					${this.requirement_filter_select("coverage_status", __("Coverage"), options.coverage_status)}
					${this.requirement_filter_select("implementation_status", __("Implementation"), options.implementation_status)}
					${this.requirement_filter_select("scope_status", __("Scope"), options.scope_status)}
					${this.requirement_filter_select("phase", __("Phase"), options.phase)}
					${this.requirement_filter_select("module_area", __("Area"), options.module_area)}
					<label class="cp-console-requirement-toggle"><input type="checkbox" data-requirement-column="creation" ${this.requirementColumnVisibility.creation ? "checked" : ""}> <span>${__("Show Posted")}</span></label>
					<label class="cp-console-requirement-toggle"><input type="checkbox" data-requirement-column="modified" ${this.requirementColumnVisibility.modified ? "checked" : ""}> <span>${__("Show Modified")}</span></label>
					<button class="btn btn-default btn-sm cp-console-requirement-clear" type="button">${__("Clear")}</button>
					${canWrite ? `<button class="btn btn-default btn-sm cp-console-requirement-sync" type="button">${__("Sync Source")}</button>` : ""}
				</div>
				<div class="cp-console-requirement-counts">
					${this.requirement_count_panel(__("Coverage"), summary.by_coverage_status)}
					${this.requirement_count_panel(__("Scope"), summary.by_scope_status)}
					${this.requirement_count_panel(__("Implementation"), summary.by_implementation_status)}
				</div>
				${rows.length ? this.requirements_table(rows, canWrite) : `<div class="cp-console-empty">${__("No requirements found for the current filters.")}</div>`}
			</div>
		`);
		this.wrapper.find("[data-requirement-filter]").each((index, element) => {
			const fieldname = $(element).data("requirement-filter");
			$(element).val((this.requirementFilters || {})[fieldname] || "");
		});
	}

	requirement_kpi(label, value, detail) {
		return `<div class="cp-console-card cp-console-requirement-kpi"><span>${this.escape(label)}</span><strong>${this.int(value)}</strong><em>${this.escape(detail)}</em></div>`;
	}

	requirement_filter_select(fieldname, label, options = []) {
		const choices = [`<option value="">${this.escape(label)}</option>`].concat((options || []).map((option) => `<option value="${this.escape(option)}">${this.escape(option)}</option>`));
		return `<select class="form-control input-sm cp-console-requirement-filter" data-requirement-filter="${this.escape(fieldname)}">${choices.join("")}</select>`;
	}

	requirement_count_panel(title, counts = {}) {
		const entries = Object.keys(counts || {}).sort().map((key) => `<span>${this.escape(key)} <strong>${this.int(counts[key])}</strong></span>`).join("");
		return `<div class="cp-console-requirement-count-panel"><strong>${this.escape(title)}</strong><div>${entries || `<span>${__("No data")}</span>`}</div></div>`;
	}

	requirements_table(rows, canWrite) {
		const showCreation = this.requirementColumnVisibility.creation !== false;
		const showModified = this.requirementColumnVisibility.modified !== false;
		return `<div class="cp-console-table-wrap cp-console-requirements-table-wrap"><table class="table table-bordered cp-console-table cp-console-requirements-table">
			<thead><tr>
				<th>${__("Requirement")}</th>
				<th>${__("Phase / Area")}</th>
				${showCreation ? `<th>${__("Posted")}</th>` : ""}
				${showModified ? `<th>${__("Modified")}</th>` : ""}
				<th>${__("Scope")}</th>
				<th>${__("Coverage")}</th>
				<th>${__("Implementation")}</th>
				<th>${__("Priority")}</th>
				<th>${__("Action")}</th>
			</tr></thead>
			<tbody>${rows.map((row) => `<tr>
				<td class="cp-console-requirement-title-cell"><button type="button" data-requirement-open="${this.escape(row.name)}"><strong>${this.escape(row.requirement_id || row.name)}</strong><span>${this.escape(row.requirement_title || "")}</span>${row.business_requirement ? `<em>${this.escape(row.business_requirement)}</em>` : ""}</button></td>
				<td><strong>${this.escape(row.phase || "")}</strong><span class="cp-console-muted-block">${this.escape(row.module_area || "")}</span></td>
				${showCreation ? `<td><span class="cp-console-date-cell">${this.escape(this.format_requirement_datetime(row.creation))}</span></td>` : ""}
				${showModified ? `<td><span class="cp-console-date-cell">${this.escape(this.format_requirement_datetime(row.modified))}</span></td>` : ""}
				<td>${canWrite ? this.requirement_inline_select(row, "scope_status") : this.status_pill(row.scope_status || __("Not Set"), this.requirement_color(row.scope_status))}</td>
				<td>${canWrite ? this.requirement_inline_select(row, "coverage_status") : this.status_pill(row.coverage_status || __("Not Set"), this.requirement_color(row.coverage_status))}</td>
				<td>${canWrite ? this.requirement_inline_select(row, "implementation_status") : this.status_pill(row.implementation_status || __("Not Set"), this.requirement_color(row.implementation_status))}</td>
				<td>${this.status_pill(row.priority || __("Not Set"), this.requirement_color(row.priority))}</td>
				<td><button class="btn btn-xs btn-default" type="button" data-requirement-open="${this.escape(row.name)}">${__("Review")}</button></td>
			</tr>`).join("")}</tbody>
		</table></div>`;
	}

	toggle_requirement_column(element) {
		const fieldname = String($(element).data("requirement-column") || "").trim();
		if (!fieldname) return;
		this.requirementColumnVisibility[fieldname] = $(element).is(":checked");
		if (this.requirementsPayload) {
			this.render_requirements(this.requirementsPayload);
		}
	}

	format_requirement_datetime(value) {
		if (!value) return __("Not Set");
		try {
			return frappe.datetime.str_to_user(value);
		} catch (error) {
			return value;
		}
	}

	requirement_inline_select(row, fieldname) {
		const options = ((this.requirementsPayload && this.requirementsPayload.options && this.requirementsPayload.options[fieldname]) || []);
		const colorClass = `is-${this.requirement_color(row[fieldname] || "gray")}`;
		return `<select class="form-control input-sm cp-console-requirement-inline ${colorClass}" data-requirement-inline="${this.escape(fieldname)}" data-name="${this.escape(row.name)}">${options.map((option) => `<option value="${this.escape(option)}" ${option === row[fieldname] ? "selected" : ""}>${this.escape(option)}</option>`).join("")}</select>`;
	}

	update_requirement_inline(element) {
		const fieldname = $(element).data("requirement-inline");
		const name = $(element).data("name");
		const value = $(element).val();
		$(element).prop("disabled", true);
		frappe.call({
			method: "vendor_app.api.console.update_vendor_requirement",
			args: { name, [fieldname]: value },
			callback: () => this.load_requirements({ silent: true }),
			error: () => $(element).prop("disabled", false),
		});
	}

	open_requirement_modal(name) {
		if (!name) return;
		const dialog = new frappe.ui.Dialog({
			title: name,
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-loading">${__("Loading requirement...")}</div>`);
		dialog.show();
		frappe.call({
			method: "vendor_app.api.console.get_vendor_requirement_detail",
			args: { name },
			callback: (r) => {
				const row = r.message || {};
				dialog.set_title(`${row.requirement_id || row.name}: ${row.requirement_title || ""}`);
				dialog.fields_dict.body.$wrapper.html(this.render_requirement_detail(row));
				this.bind_dialog_events(dialog);
			},
		});
	}

	render_requirement_detail(row) {
		return `<div class="cp-console-requirement-detail">
			${this.render_key_values([
				[__("Requirement ID"), row.requirement_id],
				[__("Implementation"), row.implementation_status],
				[__("Coverage"), row.coverage_status],
				[__("Scope"), row.scope_status],
				[__("Phase"), row.phase],
				[__("Module / Area"), row.module_area],
			])}
			${this.requirement_detail_block(__("Business Requirement"), row.business_requirement)}
			${this.requirement_detail_block(__("Target Solution"), row.target_solution)}
			${this.requirement_detail_block(__("Current Method"), row.current_method)}
			${this.requirement_detail_block(__("Comments / Questions"), row.comments_questions)}
			${this.requirement_detail_block(__("Implementation Notes"), row.implementation_notes)}
			${this.requirement_detail_block(__("Decision Notes"), row.decision_notes)}
			<div class="cp-console-modal-actions cp-console-modal-actions-left">
				<button class="btn btn-default" data-form-modal="Vendor Requirement" data-name="${this.escape(row.name || "")}">${__("Open Full Requirement")}</button>
			</div>
		</div>`;
	}

	requirement_detail_block(title, value) {
		if (!value) return "";
		return `<section class="cp-console-requirement-detail-block"><h4>${this.escape(title)}</h4><p>${this.escape(value)}</p></section>`;
	}

	sync_requirements_from_source() {
		frappe.call({
			method: "vendor_app.api.console.sync_vendor_requirements_from_source",
			freeze: true,
			freeze_message: __("Syncing requirements..."),
			callback: () => {
				frappe.show_alert({ message: __("C&P requirements synced."), indicator: "green" });
				this.load_requirements();
			},
		});
	}

	requirement_color(value) {
		const map = {
			Covered: "green",
			Done: "green",
			"Partially Covered": "blue",
			"In Progress": "blue",
			"In UAT": "blue",
			Gap: "red",
			Blocked: "red",
			"Out of Scope": "gray",
			"Out of Documented Scope": "orange",
			"Assumed Requirement": "orange",
			"Decision Required": "orange",
			"In Analysis": "orange",
			"Must Have": "red",
			"Should Have": "blue",
		};
		return map[value] || "gray";
	}

	render_setup() {
		this.set_content(`
			<div class="cp-console-setup">
				<button class="cp-console-action" data-form-modal="RFQ Opening Settings" data-name="RFQ Opening Settings"><strong>${__("RFQ Opening Settings")}</strong><span>${__("Committee opening behavior, quote rules, and bid process settings.")}</span></button>
				<button class="cp-console-action" data-form-modal="Vendor Settings" data-name="Vendor Settings"><strong>${__("Vendor Settings")}</strong><span>${__("C&P console permissions, user role access, supplier portal copy, and notification settings.")}</span></button>
				<button class="cp-console-action" data-list-modal="Committee"><strong>${__("Committees")}</strong><span>${__("Maintain bid-opening committees and required member counts.")}</span></button>
				<button class="cp-console-action" data-list-modal="Supplier"><strong>${__("Supplier Master")}</strong><span>${__("Maintain vendor records and portal-user mapping.")}</span></button>
				<button class="cp-console-action" data-list-modal="Vendor Requirement"><strong>${__("Requirements")}</strong><span>${__("Maintain C&P implementation requirements, coverage status, questions, and decisions.")}</span></button>
			</div>
		`);
	}

	open_setup_modal(view) {
		if (!view || !view.modal) return;
		const modal = view.modal;
		if (modal.type === "list") {
			this.open_backend_list_modal(modal.doctype);
			return;
		}
		this.open_backend_form_modal(modal.doctype, modal.name);
	}




	approve_requisition(name) {
		frappe.confirm(
			__("Approve requisition {0} and notify C&P to create the RFQ?", [name]),
			() => {
				frappe.call({
					method: "vendor_app.api.console.approve_requisition",
					args: { name },
					freeze: true,
					freeze_message: __("Approving requisition..."),
					callback: (r) => {
						frappe.msgprint({ message: (r.message || {}).message || __("Requisition approved."), indicator: "green" });
						this.refresh({ silent: true });
					},
				});
			}
		);
	}

	return_requisition(name) {
		const dialog = new frappe.ui.Dialog({
			title: __("Return Requisition"),
			fields: [
				{ fieldtype: "Small Text", fieldname: "reason", label: __("Return Reason"), reqd: 1 },
			],
			primary_action_label: __("Return"),
			primary_action: (values) => {
				frappe.call({
					method: "vendor_app.api.console.return_requisition",
					args: { name, reason: values.reason },
					freeze: true,
					freeze_message: __("Returning requisition..."),
					callback: (r) => {
						dialog.hide();
						frappe.msgprint({ message: (r.message || {}).message || __("Requisition returned."), indicator: "orange" });
						this.refresh({ silent: true });
					},
				});
			},
		});
		dialog.show();
	}

	accept_vendor_registration_requirements(name, sourceDialog) {
		if (!name) return;
		frappe.confirm(
			__("Accept all attached open requirements for {0}?", [name]),
			() => {
				frappe.call({
					method: "vendor_app.api.console.accept_vendor_registration_requirements",
					args: { name },
					freeze: true,
					freeze_message: __("Accepting requirements..."),
					callback: (r) => {
						frappe.show_alert({ message: (r.message || {}).message || __("Attached requirements accepted."), indicator: "green" });
						this.refresh({ silent: true });
						if (sourceDialog) {
							sourceDialog.hide();
							this.open_vendor_registration_modal(name);
						}
					},
				});
			}
		);
	}

	approve_vendor_registration(name, sourceDialog) {
		if (!name) return;
		frappe.confirm(
			__("Approve vendor registration {0}? This will create or update the Supplier and portal user.", [name]),
			() => {
				frappe.call({
					method: "vendor_app.api.console.approve_vendor_registration",
					args: { name },
					freeze: true,
					freeze_message: __("Approving registration..."),
					callback: (r) => {
						frappe.msgprint({ message: (r.message || {}).message || __("Vendor registration approved."), indicator: "green" });
						this.refresh({ silent: true });
						if (sourceDialog) sourceDialog.hide();
					},
				});
			}
		);
	}

	reject_vendor_registration(name, sourceDialog) {
		if (!name) return;
		const dialog = new frappe.ui.Dialog({
			title: __("Reject Vendor Registration"),
			fields: [
				{ fieldtype: "Small Text", fieldname: "reason", label: __("Reason"), reqd: 1 },
			],
			primary_action_label: __("Reject"),
			primary_action: (values) => {
				frappe.call({
					method: "vendor_app.api.console.reject_vendor_registration",
					args: { name, reason: values.reason },
					freeze: true,
					freeze_message: __("Rejecting registration..."),
					callback: (r) => {
						dialog.hide();
						if (sourceDialog) sourceDialog.hide();
						frappe.msgprint({ message: (r.message || {}).message || __("Vendor registration rejected."), indicator: "orange" });
						this.refresh({ silent: true });
					},
				});
			},
		});
		dialog.show();
	}

	open_new_requisition() {
		if (!(this.data && this.data.can_create_requisition)) {
			frappe.msgprint({ message: __("You do not have permission to create Requisition records."), indicator: "red" });
			return;
		}
		this.open_backend_form_modal("Material Request", null, null, { isNew: true });
	}

	open_new_rfq() {
		if (this.data && !this.data.can_create_rfq) {
			frappe.msgprint({ message: __("You do not have permission to create Request for Quotation."), indicator: "red" });
			return;
		}
		this.open_backend_form_modal("Request for Quotation", null, null, { isNew: true });
	}

	open_new_purchase_order() {
		if (this.data && !this.data.can_create_purchase_order) {
			frappe.msgprint({ message: __("You do not have permission to create Purchase Order."), indicator: "red" });
			return;
		}
		this.open_backend_form_modal("Purchase Order", null, null, { isNew: true });
	}

	open_new_supplier() {
		if (!(this.data && this.can_action("suppliers", "allow_create"))) {
			frappe.msgprint({ message: __("You do not have permission to create Supplier records."), indicator: "red" });
			return;
		}
		this.open_backend_form_modal("Supplier", null, null, { isNew: true });
	}

	open_switch_user_dialog() {
		if (!this.data || !this.data.can_switch_user) return;
		const dialog = new frappe.ui.Dialog({
			title: __("Switch User for Testing"),
			fields: [
				{ fieldtype: "Data", fieldname: "search", label: __("Search User"), onchange: () => loadUsers() },
				{ fieldtype: "HTML", fieldname: "switch_filter" },
				{ fieldtype: "Select", fieldname: "user", label: __("User"), reqd: 1, options: "" },
				{ fieldtype: "Small Text", fieldname: "reason", label: __("Reason"), default: __("C&P Console access testing") },
				{ fieldtype: "HTML", fieldname: "help" },
			],
			primary_action_label: __("Switch"),
			primary_action: (values) => {
				if (!values.user || values.user === "None" || values.user === "Guest") {
					frappe.msgprint({ message: __("Select a valid enabled user before switching."), indicator: "red" });
					return;
				}
				frappe.call({
					method: "vendor_app.api.console.switch_console_user",
					args: { user: values.user, reason: values.reason },
					freeze: true,
					freeze_message: __("Switching user..."),
					callback: () => window.location.reload(),
				});
			},
		});
		const loadUsers = frappe.utils.debounce(() => {
			const onlySwitchUsers = dialog.$wrapper.find(".cp-console-only-switch-users").is(":checked") ? 1 : 0;
			frappe.call({
				method: "vendor_app.api.console.get_switchable_users",
				args: { search: dialog.get_value("search") || "", limit: 30, only_switch_users: onlySwitchUsers },
				callback: (r) => {
					const options = (r.message || []).map((user) => ({
						label: `${user.full_name || user.name} (${user.name}) - ${user.user_type || ""}`,
						value: user.name,
					}));
					dialog.set_df_property("user", "options", options.length ? options : [{ label: __("No users found"), value: "" }]);
					if (options.length && !dialog.get_value("user")) dialog.set_value("user", options[0].value);
				},
			});
		}, 200);
		dialog.show();
		dialog.fields_dict.switch_filter.$wrapper.html(`
			<label class="cp-console-switch-filter">
				<input type="checkbox" class="cp-console-only-switch-users">
				<span>${__("Only users with switch access")}</span>
			</label>
		`);
		dialog.fields_dict.help.$wrapper.html(`<div class="text-muted small">${__("This creates an impersonated session for testing role visibility. Use the normal logout / impersonation controls to return.")}</div>`);
		dialog.$wrapper.on("change.cp-console-switch", ".cp-console-only-switch-users", () => {
			dialog.set_value("user", "");
			loadUsers();
		});
		loadUsers();
	}

	open_summary_modal(key) {
		const config = {
			"submitted-rfqs": { title: __("Submitted RFQs"), rows: (this.data.recent_rfqs || []).filter((row) => row.docstatus === 1), columns: this.rfq_columns(), route: "List/Request for Quotation" },
			"due-opening": { title: __("RFQs Due for Opening"), rows: (this.data.recent_rfqs || []).filter((row) => (row.bid_status_label || "").startsWith("Sealed") && this.is_due(row)), columns: this.rfq_columns(), route: "List/ToDo" },
			"opening-tasks": { title: __("Opening Tasks"), rows: this.data.committee_tasks || [], columns: this.committee_columns(), route: "List/ToDo" },
			"sealed-quotations": { title: __("Sealed Supplier Quotations"), rows: (this.data.recent_supplier_quotations || []).filter((row) => row.submission_status === "Pending"), columns: this.sq_columns(), route: "List/Supplier Quotation" },
			"technical-opened": { title: __("Technical Opened Quotations"), rows: (this.data.recent_supplier_quotations || []).filter((row) => row.submission_status === "Technical Opened"), columns: this.sq_columns(), route: "List/Supplier Quotation" },
			"commercial-opened": { title: __("Commercial Opened Quotations"), rows: (this.data.recent_supplier_quotations || []).filter((row) => row.submission_status === "Open"), columns: this.sq_columns(), route: "List/Supplier Quotation" },
			"open-purchase-orders": { title: __("Open Purchase Orders"), rows: (this.data.recent_purchase_orders || []).filter((row) => row.docstatus === 1 && !["Completed", "Closed", "Cancelled"].includes(row.status)), columns: this.purchase_order_columns(), route: "List/Purchase Order" },
			"pending-vendor-registrations": { title: __("Vendor Registrations Awaiting Review"), rows: (this.data.recent_vendor_registrations || []).filter((row) => row.status === "Pending Review"), columns: this.vendor_registration_columns(), route: "List/Vendor Registration" },
			suppliers: { title: __("Recent Suppliers"), rows: this.data.recent_suppliers || [], columns: this.supplier_columns(), route: "List/Supplier" },
			"pending-requisition-approvals": { title: __("Requisitions Awaiting Approval"), rows: (this.data.recent_requisitions || []).filter((row) => row.approval_state === "Pending Approval"), columns: this.requisition_columns(), route: "List/Material Request" },
		}[key];
		if (!config) return;
		const dialog = new frappe.ui.Dialog({
			title: config.title,
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(this.render_modal_table(config.rows, config.columns));
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_modal(type, name) {
		if (type === "rfq") return this.open_rfq_modal(name);
		if (type === "todo") return this.open_task_modal(name);
		if (type === "supplier-quotation") return this.open_supplier_quotation_modal(name);
		if (type === "rfq-quotations") return this.open_rfq_quotations_modal(name);
		if (type === "rfq-tasks") return this.open_rfq_tasks_modal(name);
		if (type === "supplier") return this.open_supplier_modal(name);
		if (type === "vendor-registration") return this.open_vendor_registration_modal(name);
	}

	open_requisition_items_modal(name) {
		const dialog = new frappe.ui.Dialog({
			title: __("Requisition Items: {0}", [name]),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-empty">${__("Loading requisition items...")}</div>`);
		dialog.show();
		this.bind_dialog_events(dialog);
		frappe.call({
			method: "vendor_app.api.console.get_requisition_items",
			args: { name },
			callback: (r) => dialog.fields_dict.body.$wrapper.html(this.render_requisition_items_modal(r.message || { name, items: [] })),
			error: () => dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-empty text-danger">${__("Unable to load requisition items.")}</div>`),
		});
	}

	render_requisition_items_modal(payload) {
		const items = payload.items || [];
		const rfqs = payload.rfqs || [];
		const openItems = items.filter((row) => Number(row.remaining_qty || 0) > 0).length;
		const keyValues = [
			[__("Requisition"), payload.name],
			[__("ERP Status"), payload.status],
			[__("Approval"), payload.approval_state],
			[__("Type"), payload.material_request_type],
			[__("Date"), payload.transaction_date],
			[__("Required By"), payload.schedule_date],
			[__("Requested By"), payload.requester],
			[__("Department"), payload.requester_department],
			[__("Email"), payload.requester_email],
		].filter(([label, value]) => value || label === __("Requested By"));
		const columns = [
			{ label: __("No."), key: "idx" },
			{ label: __("Item"), render: (row) => this.escape(row.item_code || row.item_name || "") },
			{ label: __("Requested"), render: (row) => this.format_qty(row.qty, row.uom) },
			{ label: __("RFQ Qty"), render: (row) => this.format_qty(row.rfq_qty, row.uom) },
			{ label: __("PO Qty"), render: (row) => this.format_qty(row.po_qty || row.ordered_qty, row.uom) },
			{ label: __("Balance"), render: (row) => this.format_qty(row.remaining_qty, row.uom) },
			{ label: __("Required By"), key: "schedule_date" },
			{ label: __("Status"), render: (row) => this.status_pill(row.sourcing_status, this.sourcing_status_color(row.sourcing_status)) },
		];
		return `
			<div class="cp-console-modal-grid cp-console-requisition-modal">
				<section>${this.render_key_values(keyValues)}</section>
				<section class="cp-console-requisition-actions">
					<div class="cp-console-requisition-action-stats">
						<div><span>${__("Items")}</span><strong>${this.int(items.length)}</strong></div>
						<div><span>${__("Open")}</span><strong>${this.int(openItems)}</strong></div>
					</div>
					<div class="cp-console-requisition-action-status">
						<span>${__("Sourcing")}</span>
						${this.status_pill(payload.sourcing_status || __("Not Sourced"), this.sourcing_status_color(payload.sourcing_status))}
					</div>
					<div class="cp-console-requisition-action-buttons">
						${this.render_requisition_rfq_action(rfqs)}
						${openItems && this.data && this.data.can_create_rfq ? `<button class="btn btn-primary" type="button" data-generate-rfq="${this.escape(payload.name)}">${__("Generate RFQ from Balance")}</button>` : ""}
						<button class="btn btn-default" type="button" data-form-modal="Material Request" data-name="${this.escape(payload.name)}">${__("Open Requisition")}</button>
					</div>
				</section>
			</div>
			${this.render_modal_table(items, columns)}
		`;
	}

	render_requisition_rfq_action(rfqs = []) {
		if (!rfqs.length) return "";
		if (rfqs.length === 1) {
			return `<button class="btn btn-default" type="button" data-form-modal="Request for Quotation" data-name="${this.escape(rfqs[0].name)}">${__("Open RFQ")}</button>`;
		}
		const names = rfqs.map((row) => row.name).filter(Boolean).join(",");
		return `<button class="btn btn-default" type="button" data-open-requisition-rfqs="${this.escape(names)}">${__("Open RFQs")} (${this.int(rfqs.length)})</button>`;
	}

	open_requisition_rfqs_modal(names) {
		const rfqNames = String(names || "").split(",").map((name) => name.trim()).filter(Boolean);
		if (!rfqNames.length) return;
		const dialog = new frappe.ui.Dialog({
			title: __("Existing RFQs"),
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(this.render_modal_table(rfqNames.map((name) => ({ name })), [
			{ label: __("RFQ"), render: (row) => `<button class="btn btn-xs btn-default" type="button" data-form-modal="Request for Quotation" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
		]));
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	generate_rfq_from_requisition(name, sourceDialog) {
		if (!name) return;
		frappe.confirm(
			__("Create a draft RFQ from the remaining unsourced items in {0}?", [name]),
			() => {
				frappe.call({
					method: "vendor_app.api.console.generate_rfq_from_requisition",
					args: { name },
					freeze: true,
					freeze_message: __("Generating RFQ"),
					callback: (r) => {
						const rfq = r.message || {};
						if (!rfq.name) return;
						frappe.show_alert({ message: __("Draft RFQ {0} created. Complete closing details, committee, suppliers, and supplier message before submitting.", [rfq.name]), indicator: "green" });
						this.refresh({ silent: true });
						this.open_backend_form_modal("Request for Quotation", rfq.name, sourceDialog);
					},
				});
			}
		);
	}

	generate_rfq_from_selected_items() {
		const items = Array.from(this.selectedRequisitionItems || []);
		if (!items.length) {
			frappe.msgprint({ message: __("Select at least one requisition item."), indicator: "orange" });
			return;
		}
		frappe.confirm(
			__("Create a draft RFQ from {0} selected requisition item(s)?", [items.length]),
			() => {
				frappe.call({
					method: "vendor_app.api.console.generate_rfq_from_requisition_items",
					args: { items },
					freeze: true,
					freeze_message: __("Generating RFQ"),
					callback: (r) => {
						const rfq = r.message || {};
						if (!rfq.name) return;
						frappe.show_alert({ message: __("Draft RFQ {0} created. Complete closing details, committee, suppliers, and supplier message before submitting.", [rfq.name]), indicator: "green" });
						this.selectedRequisitionItems = new Set();
						this.refresh({ silent: true });
						this.open_backend_form_modal("Request for Quotation", rfq.name);
					},
				});
			}
		);
	}

	open_rfq_modal(name) {
		const row = (this.data.recent_rfqs || []).find((item) => item.name === name) || { name };
		const dialog = new frappe.ui.Dialog({
			title: row.title || row.name,
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(this.render_rfq_modal_body(row, null, true));
		dialog.show();
		this.bind_dialog_events(dialog);
		const detail = { overview: null, evaluation_summary: null };
		const render = (loading) => {
			dialog.fields_dict.body.$wrapper.html(this.render_rfq_modal_body(row, detail, loading));
		};
		frappe.call({
			method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_bid_status_overview",
			args: { rfq_name: name },
			callback: (r) => {
				detail.overview = r.message || {};
				render(false);
			},
			error: () => dialog.fields_dict.body.$wrapper.find(".cp-console-modal-loading").html(`<div class="text-muted">${__("Detailed bid status could not be loaded.")}</div>`),
		});
		frappe.call({
			method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
			args: { rfq_name: name },
			callback: (r) => {
				detail.evaluation_summary = r.message || null;
				render(!detail.overview);
			},
		});
	}

	render_rfq_modal_body(row, detail, loading) {
		const overview = detail && detail.overview;
		const evaluationSummary = detail && detail.evaluation_summary;
		const register = overview && overview.register;
		const committee = (overview && overview.committee_members) || [];
		const docs = (overview && overview.technical_documents) || [];
		const progress = overview && overview.committee_progress;
		const keyValues = [
			[__("RFQ"), row.name],
			[__("Title"), row.title],
			[__("Closing"), `${row.closing_date || ""} ${row.closing_time || ""}`.trim()],
			[__("Bid Status"), row.bid_status_label],
			[__("Invited Suppliers"), row.supplier_count],
		];
		if (row.technical_evaluation_count) {
			keyValues.push([__("Sent To Evaluators"), (row.technical_evaluator_names || []).join(", ")]);
			keyValues.push([__("Evaluation State"), (row.technical_evaluation_states || []).join(", ")]);
		}
		if (progress) {
			keyValues.push([__("Committee Opened"), this.get_committee_progress_text(progress)]);
		}
		return `
			<div class="cp-console-modal-grid">
				<section>${this.render_key_values(keyValues)}</section>
				<section class="cp-console-modal-actions">
					<button class="btn btn-default" data-form-modal="Request for Quotation" data-name="${this.escape(row.name)}">${__("Open RFQ")}</button>
					<button class="btn btn-default" data-modal="rfq-quotations" data-name="${this.escape(row.name)}">${__("Supplier Quotations")}</button>
					${this.render_rfq_evaluation_action(row)}
					${this.data && this.data.can_manage_setup && row.committee ? `<button class="btn btn-default" data-committee-setup="${this.escape(row.committee)}">${__("Manage Committee")}</button>` : ""}
				</section>
			</div>
			<div class="cp-console-modal-loading">${loading ? __("Loading submission and committee details...") : ""}</div>
			${register ? this.render_register(register) : ""}
			${committee.length ? `<h4>${__("Committee Members")}</h4>${this.render_committee_action_table(row, register, committee)}` : ""}
			${docs.length ? `<h4>${__("Technical Bid Documents")}</h4>${this.render_modal_table(docs, [
				{ label: __("Supplier"), key: "supplier" },
				{ label: __("Quotation"), key: "supplier_quotation" },
				{ label: __("Document"), render: (doc) => this.render_technical_document_link(row.name, doc) },
			])}` : ""}
			${evaluationSummary ? this.render_technical_evaluation_summary(evaluationSummary) : ""}
		`;
	}

	render_technical_evaluation_summary(summary) {
		const evaluations = summary.evaluations || [];
		const results = summary.supplier_results || [];
		if (!evaluations.length && !results.length) return "";
		const approvalActions = summary.can_current_user_approve_any ? `
			<div class="cp-console-modal-actions cp-console-modal-actions-left" style="margin-bottom: 12px;">
				<button class="btn btn-primary" type="button" data-technical-approval-action="approve" data-rfq="${this.escape(summary.rfq_name || "")}">${__("Approve All")}</button>
				<button class="btn btn-default" type="button" data-technical-approval-action="reject" data-rfq="${this.escape(summary.rfq_name || "")}">${__("Reject All")}</button>
			</div>
		` : "";
		return `
			<h4>${__("Technical Evaluation Summary")}</h4>
			${this.render_key_values([
				[__("Threshold"), `${this.float(summary.threshold || 0)}%`],
				[__("Final Approval"), summary.all_approved ? __("Approved") : __("Pending")],
				[__("Pending"), (summary.pending_evaluations || []).join(", ") || __("None")],
			])}
			${approvalActions}
			${evaluations.length ? this.render_modal_table(evaluations, [
				{ label: __("Evaluation"), render: (row) => `<button class="btn btn-xs btn-default" data-form-modal="Vendor Technical Evaluation" data-name="${this.escape(row.name)}">${this.escape(row.name)}</button>` },
				{ label: __("Evaluator"), key: "evaluator_name" },
				{ label: __("Status"), render: (row) => this.status_pill(row.workflow_state, row.workflow_state === "Approved" ? "green" : "blue") },
				{ label: __("Summary"), render: (row) => this.escape(row.evaluation_summary || "") },
				{ label: __("Approval Remarks"), render: (row) => this.escape(row.approval_remarks || "") },
			]) : ""}
			${results.length ? this.render_modal_table(results, [
				{ label: __("Supplier"), key: "supplier" },
				{ label: __("Quotation"), key: "supplier_quotation" },
				{ label: __("Bid Status"), key: "submission_status" },
				{ label: __("Evaluator Scores"), render: (row) => this.render_evaluator_scores(row.scores || []) },
				{ label: __("Average Score"), render: (row) => row.average_score === null || row.average_score === undefined ? __("Pending") : `${this.float(row.average_score)}%` },
				{ label: __("Result"), render: (row) => row.average_score === null || row.average_score === undefined ? this.status_pill(__("Pending"), "gray") : this.status_pill(row.passed_average ? __("Pass") : __("Fail"), row.passed_average ? "green" : "red") },
			]) : ""}
		`;
	}

	render_evaluator_scores(scores) {
		if (!scores.length) return "";
		return scores.map((score) => {
			const value = score.score === null || score.score === undefined ? __("Pending") : `${this.float(score.score)}%`;
			return `<div>${this.escape(score.evaluator_name || score.evaluator || "")}: ${this.escape(value)} <span class="text-muted">${this.escape(score.workflow_state || "")}</span></div>`;
		}).join("");
	}

	render_register(register) {
		return `<h4>${__("Submission Register")}</h4>${this.render_modal_table(register.rows || [], [
			{ label: __("Supplier"), key: "supplier" },
			{ label: __("Email"), key: "email_id" },
			{ label: __("Email Sent"), render: (row) => row.email_sent ? __("Yes") : __("No") },
			{ label: __("Submission"), render: (row) => this.status_pill(row.submitted ? __("Submitted") : __("Pending"), row.submitted ? "green" : "gray") },
			{ label: __("Count"), key: "submission_count" },
			{ label: __("Bid Status"), key: "bid_status" },
		])}`;
	}


	render_committee_action_table(rfq, register, committee) {
		const stage = register && register.opening_stage;
		return this.render_modal_table(committee, [
			{ label: __("Member"), key: "full_name" },
			{ label: __("User"), key: "user_id" },
			{ label: __("Action"), render: (item) => this.render_committee_action_cell(rfq, stage, item) },
			{ label: __("Last Action"), key: "last_action_on" },
		]);
	}

	render_committee_action_cell(rfq, stage, item) {
		const isCurrentUser = item.user_id === frappe.session.user;
		if (!isCurrentUser || item.opening_action !== "Open" || !item.todo_name) {
			return this.status_pill(this.opening_action_label(item.opening_action), item.opening_action === "Closed" ? "green" : "blue");
		}
		if (!this.is_due(rfq)) {
			return this.status_pill(__("Not Due"), "gray");
		}
		if (!["technical", "commercial"].includes(stage)) {
			return this.status_pill(this.opening_action_label(item.opening_action), "blue");
		}
		if (stage === "commercial" && !this.is_technical_final_approved(rfq)) {
			return this.status_pill(__("Technical Approval Pending"), "orange");
		}
		const label = stage === "technical" ? __("Open Technical Bid") : __("Open Commercial Bid");
		return `<button class="btn btn-xs btn-primary cp-console-open-bid" type="button" data-rfq="${this.escape(rfq.name)}" data-stage="${this.escape(stage)}" data-todo="${this.escape(item.todo_name)}">${this.escape(label)}</button>`;
	}

	is_technical_final_approved(rfq) {
		if (!rfq || !(rfq.technical_evaluation_count || 0)) return false;
		const states = rfq.technical_evaluation_states || [];
		return states.length === 1 && states[0] === "Approved";
	}

	open_task_modal(name) {
		const rows = [...(this.data.my_opening_tasks || []), ...(this.data.committee_tasks || [])];
		const row = rows.find((item) => item.name === name) || { name };
		const actionButton = row.task_type === "technical_final_approval"
			? `<button class="btn btn-primary" type="button" data-technical-approval-task="${this.escape(row.name)}" data-evaluation="${this.escape(row.technical_evaluation || "")}" data-rfq="${this.escape(row.reference_name || "")}">${__("Complete Final Approval")}</button>`
			: "";
		const dialog = new frappe.ui.Dialog({
			title: row.reference_name || row.name,
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			${this.render_key_values([
				[__("RFQ"), row.reference_name],
				[__("Assigned To"), row.allocated_to],
				[__("Action"), this.opening_action_label(row.status)],
				[__("Due Date"), row.date],
				[__("Description"), row.description],
			])}
			<div class="cp-console-modal-actions">
				${actionButton}
				<button class="btn btn-default" type="button" data-form-modal="Request for Quotation" data-name="${this.escape(row.reference_name || "")}">${__("Open RFQ")}</button>
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}


	open_rfq_quotations_modal(rfq_name) {
		const rows = (this.data.recent_supplier_quotations || []).filter((row) => row.request_for_quotation === rfq_name);
		const rfq = (this.data.recent_rfqs || []).find((row) => row.name === rfq_name) || { name: rfq_name };
		const dialog = new frappe.ui.Dialog({
			title: __("Supplier Quotations for {0}", [rfq_name]),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(this.render_rfq_quotations_body(rfq, rows, null));
		dialog.show();
		this.bind_dialog_events(dialog);
		if (!this.can_show_commercial_quotations(rfq)) {
			frappe.call({
				method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_bid_status_overview",
				args: { rfq_name },
				callback: (r) => dialog.fields_dict.body.$wrapper.html(this.render_rfq_quotations_body(rfq, rows, r.message || {})),
			});
		}
	}


	render_rfq_quotations_body(rfq, rows, overview) {
		if (this.can_show_commercial_quotations(rfq)) {
			return this.render_modal_table(rows, this.sq_columns());
		}
		const progress = overview && overview.committee_progress;
		return `
			<div class="cp-console-state-note">
				<strong>${__("RFQ quotations are still sealed.")}</strong>
				<p>${this.escape(this.get_sealed_reason(rfq, progress))}</p>
			</div>
			${this.render_key_values([
				[__("RFQ"), rfq.name],
				[__("Title"), rfq.title],
				[__("Closing"), `${rfq.closing_date || ""} ${rfq.closing_time || ""}`.trim()],
				[__("Bid Status"), rfq.bid_status_label],
				[__("Invited Suppliers"), rfq.supplier_count],
				...(progress ? [[__("Committee Opened"), this.get_committee_progress_text(progress)]] : []),
			])}
			<div class="cp-console-modal-actions cp-console-modal-actions-left">
				<button class="btn btn-default" data-form-modal="Request for Quotation" data-name="${this.escape(rfq.name)}">${__("Open RFQ")}</button>
			</div>
		`;
	}

	can_show_commercial_quotations(rfq) {
		return (rfq.bid_status_label || "").startsWith("Commercial Opened") && this.is_technical_final_approved(rfq);
	}

	can_show_quotation_total(row) {
		if (row.request_for_quotation && !row.can_show_commercial_bid) return false;
		return (row.submission_status || row.status) === "Open";
	}

	get_sealed_reason(rfq, progress) {
		const status = rfq.bid_status_label || "";
		const progressText = progress ? this.get_committee_progress_text(progress) : "";
		if (status.startsWith("Commercial Opened") && !this.is_technical_final_approved(rfq)) {
			return __("Commercial bids were opened, but final technical approval is still pending. Commercial quotation details remain hidden until all technical evaluations are approved.");
		}
		if (!this.is_due(rfq)) {
			const closing = `${rfq.closing_date || ""} ${rfq.closing_time || ""}`.trim();
			return __("The RFQ closing date/time has not been reached yet. Commercial quotation details remain hidden until after {0} and the required committee opening is completed.", [closing || __("the closing time")]);
		}
		if (status.startsWith("Technical Opened")) {
			return progressText
				? __("Technical bids have been opened. Commercial quotation details remain hidden until commercial opening is completed by the committee. Committee progress: {0}.", [progressText])
				: __("Technical bids have been opened, but commercial opening has not been completed yet. Commercial quotation details remain hidden until the commercial opening stage is completed by the committee.");
		}
		if (status.startsWith("Sealed")) {
			return progressText
				? __("The RFQ has closed, but committee unsealing has not been completed yet. Commercial quotation details remain hidden until the required committee actions are completed. Committee progress: {0}.", [progressText])
				: __("The RFQ has closed, but committee unsealing has not been completed yet. Commercial quotation details remain hidden until the required committee actions are completed.");
		}
		return __("Commercial quotation details are not available from the console for the current RFQ status.");
	}

	open_rfq_tasks_modal(rfq_name) {
		const rows = (this.data.committee_tasks || []).filter((row) => row.reference_name === rfq_name);
		const dialog = new frappe.ui.Dialog({
			title: __("Opening Tasks for {0}", [rfq_name]),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(this.render_modal_table(rows, this.committee_columns()));
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_supplier_quotation_modal(name) {
		const row = (this.data.recent_supplier_quotations || []).find((item) => item.name === name) || { name };
		const dialog = new frappe.ui.Dialog({
			title: row.name,
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			${this.render_key_values([
				[__("Supplier"), row.supplier],
				[__("RFQ"), row.request_for_quotation],
				[__("Bid Opening Status"), row.submission_status || row.status],
				[__("ERPNext Validity Status"), row.status],
				[__("Valid Till"), row.valid_till],
				[__("Total"), this.can_show_quotation_total(row) ? this.money(row.grand_total, row.currency) : __("Commercial Sealed")],
			])}
			<div class="cp-console-modal-actions">
				<button class="btn btn-default" data-form-modal="Supplier Quotation" data-name="${this.escape(row.name || "")}">${__("Open Supplier Quotation")}</button>
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_supplier_modal(name) {
		const row = (this.data.recent_suppliers || []).find((item) => item.name === name) || { name };
		const dialog = new frappe.ui.Dialog({
			title: row.supplier_name || row.name,
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			${this.render_key_values([
				[__("Supplier"), row.supplier_name || row.name],
				[__("Group"), row.supplier_group],
				[__("Country"), row.country],
				[__("Updated"), this.relative_time(row.modified)],
			])}
			<div class="cp-console-modal-actions">
				${this.can_action("suppliers", "allow_edit") ? `<button class="btn btn-default" data-form-modal="Supplier" data-name="${this.escape(row.name || "")}">${__("Open Supplier")}</button>` : ""}
				${this.data && this.data.can_manage_setup && this.can_action("suppliers", "allow_manage") ? `<button class="btn btn-default" data-supplier-portal-setup="${this.escape(row.name || "")}">${__("Manage Portal Users")}</button>` : ""}
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_vendor_registration_modal(name) {
		if (!name) return;
		const dialog = new frappe.ui.Dialog({
			title: __("Vendor Registration: {0}", [name]),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-loading">${__("Loading registration...")}</div>`);
		dialog.show();
		this.bind_dialog_events(dialog);
		frappe.call({
			method: "vendor_app.api.console.get_vendor_registration_detail",
			args: { name },
			callback: (r) => {
				dialog.fields_dict.body.$wrapper.html(this.render_vendor_registration_detail(r.message || { name }));
				this.bind_dialog_events(dialog);
			},
		});
	}

	render_vendor_registration_detail(row) {
		const requirements = row.requirements || [];
		const requirementRows = requirements.map((item) => ({
			requirement: item.requirement,
			required: item.is_required ? __("Required") : __("Optional"),
			status: item.review_status || __("Pending"),
			attachment: item.attachment,
		}));
		const canReview = row.can_approve && row.status === "Pending Review";
		return `
			${this.render_key_values([
				[__("Registration"), row.name],
				[__("Company"), row.company_name],
				[__("Supplier Type"), row.supplier_type],
				[__("Primary Contact"), row.primary_contact_name],
				[__("Email"), row.email],
				[__("Phone"), row.phone],
				[__("Goods / Services"), row.goods_services],
				[__("Address"), [row.address_line_1, row.city, row.state, row.country].filter(Boolean).join(", ")],
				[__("Status"), row.status],
				[__("Supplier"), row.supplier],
				[__("Portal User"), row.portal_user],
				[__("Reviewed By"), row.reviewed_by],
			])}
			${this.render_modal_table(requirementRows, [
				{ label: __("Requirement"), key: "requirement" },
				{ label: __("Required"), key: "required" },
				{ label: __("Review"), render: (item) => this.status_pill(item.status, this.vendor_registration_requirement_color(item.status)) },
				{ label: __("Attachment"), render: (item) => item.attachment ? `<a href="${this.escape(item.attachment)}" target="_blank" rel="noopener">${__("Open File")}</a>` : this.status_pill(__("Missing"), "red") },
			])}
			<div class="cp-console-modal-actions cp-console-modal-actions-left">
				<button class="btn btn-default" data-form-modal="Vendor Registration" data-name="${this.escape(row.name || "")}">${__("Open Registration")}</button>
				${row.supplier ? `<button class="btn btn-default" data-form-modal="Supplier" data-name="${this.escape(row.supplier)}">${__("Open Supplier")}</button>` : ""}
				${row.portal_user ? `<button class="btn btn-default" data-form-modal="User" data-name="${this.escape(row.portal_user)}">${__("Open User")}</button>` : ""}
				${canReview ? `<button class="btn btn-default" data-vendor-registration-accept="${this.escape(row.name)}">${__("Accept Attached")}</button>` : ""}
				${canReview ? `<button class="btn btn-primary" data-vendor-registration-approve="${this.escape(row.name)}">${__("Approve")}</button>` : ""}
				${canReview ? `<button class="btn btn-danger" data-vendor-registration-reject="${this.escape(row.name)}">${__("Reject")}</button>` : ""}
			</div>
		`;
	}

	vendor_registration_requirement_color(status) {
		return {
			Accepted: "green",
			Waived: "blue",
			Rejected: "red",
			Pending: "orange",
		}[status] || "gray";
	}

	bind_dialog_events(dialog) {
		dialog.$wrapper.off("click.cp-console");
		dialog.$wrapper.on("click.cp-console", "[data-route]", (event) => {
			this.open_route_string($(event.currentTarget).data("route"));
		});
		dialog.$wrapper.on("click.cp-console", "[data-modal]", (event) => {
			const $target = $(event.currentTarget);
			this.open_modal($target.data("modal"), $target.data("name"));
		});
		dialog.$wrapper.on("click.cp-console", "[data-form-modal]", (event) => {
			const $target = $(event.currentTarget);
			this.open_backend_form_modal($target.data("form-modal"), $target.data("name"), dialog);
		});
		dialog.$wrapper.on("click.cp-console", "[data-list-modal]", (event) => {
			this.open_backend_list_modal($(event.currentTarget).data("list-modal"), dialog);
		});
		dialog.$wrapper.on("click.cp-console", "[data-docs-markdown]", (event) => {
			event.preventDefault();
			this.open_docs_markdown_modal($(event.currentTarget).data("docs-markdown"));
		});
		dialog.$wrapper.on("click.cp-console", "[data-committee-setup]", (event) => this.open_committee_setup_dialog($(event.currentTarget).data("committee-setup"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-supplier-portal-setup]", (event) => this.open_supplier_portal_setup_dialog($(event.currentTarget).data("supplier-portal-setup"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-generate-rfq]", (event) => this.generate_rfq_from_requisition($(event.currentTarget).data("generate-rfq"), dialog));
		dialog.$wrapper.on("click.cp-console", ".cp-console-open-bid", (event) => this.handle_open_bid_action(event, dialog));
		dialog.$wrapper.on("click.cp-console", "[data-rfq-evaluation]", (event) => this.handle_rfq_evaluation_action($(event.currentTarget).data("rfq-evaluation"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-rfq-approval-review]", (event) => this.open_rfq_final_approval_dialog($(event.currentTarget).data("rfq-approval-review"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-technical-approval-action]", (event) => this.handle_technical_approval_action(event, dialog));
		dialog.$wrapper.on("click.cp-console", "[data-technical-approval-task]", (event) => this.handle_technical_approval_task(event, dialog));
		dialog.$wrapper.on("click.cp-console", "[data-vendor-registration-accept]", (event) => this.accept_vendor_registration_requirements($(event.currentTarget).data("vendor-registration-accept"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-vendor-registration-approve]", (event) => this.approve_vendor_registration($(event.currentTarget).data("vendor-registration-approve"), dialog));
		dialog.$wrapper.on("click.cp-console", "[data-vendor-registration-reject]", (event) => this.reject_vendor_registration($(event.currentTarget).data("vendor-registration-reject"), dialog));
		dialog.$wrapper.on("click.cp-console", ".cp-console-expand-form", (event) => this.toggle_form_modal_size(dialog, event.currentTarget));
	}

	open_rfq_final_approval_dialog(rfqName, sourceDialog) {
		if (!rfqName) return;
		frappe.call({
			method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
			args: { rfq_name: rfqName },
			freeze: true,
			freeze_message: __("Loading technical final approval"),
			callback: (r) => {
				const summary = r.message || {};
				const dialog = new frappe.ui.Dialog({
					title: __("Technical Final Approval"),
					size: "extra-large",
					fields: [{ fieldtype: "HTML", fieldname: "content" }],
				});
				dialog.show();
				dialog.fields_dict.content.$wrapper.html(
					this.render_technical_evaluation_summary(summary)
					|| `<div class="text-muted">${__("No technical evaluations were found for this RFQ.")}</div>`
				);
				this.bind_dialog_events(dialog);
				if (sourceDialog) sourceDialog.hide();
			},
		});
	}

	handle_technical_approval_action(event, sourceDialog) {
		if (event && event.preventDefault) event.preventDefault();
		const $target = $(event.currentTarget);
		const rfqName = $target.data("rfq");
		const action = $target.data("technical-approval-action");
		if (!rfqName || !action) return;
		const isApprove = action === "approve";
		const dialog = new frappe.ui.Dialog({
			title: isApprove ? __("Approve Technical Final Approval") : __("Reject Technical Final Approval"),
			fields: [{ fieldtype: "Small Text", fieldname: "remarks", label: __("Remarks") }],
			primary_action_label: isApprove ? __("Approve All") : __("Reject All"),
			primary_action: (values) => {
				frappe.call({
					method: `vendor_app.api.technical_evaluation.${isApprove ? "approve_final_approval" : "reject_final_approval"}`,
					args: { rfq_name: rfqName, remarks: values.remarks },
					freeze: true,
					freeze_message: __("Updating final technical approval"),
					callback: () => {
						dialog.hide();
						frappe.show_alert({
							message: isApprove ? __("Technical evaluations approved.") : __("Technical evaluations rejected."),
							indicator: isApprove ? "green" : "orange",
						});
						if (sourceDialog) {
							sourceDialog.hide();
						}
						this.refresh();
					},
				});
			},
		});
		dialog.show();
	}

	handle_technical_approval_task(event, sourceDialog) {
		if (event && event.preventDefault) event.preventDefault();
		const $target = $(event.currentTarget);
		const evaluation = $target.data("evaluation");
		const rfqName = $target.data("rfq");
		if (!evaluation) {
			if (rfqName) this.open_rfq_final_approval_dialog(rfqName, sourceDialog);
			return;
		}
		this.open_technical_approval_task_dialog(evaluation, rfqName, sourceDialog);
	}

	open_technical_approval_task_dialog(evaluation, rfqName, sourceDialog) {
		frappe.call({
			method: "vendor_app.api.technical_evaluation.get_evaluation_summary",
			args: { rfq_name: rfqName },
			freeze: true,
			freeze_message: __("Loading final approval task"),
			callback: (r) => {
				const summary = r.message || {};
				const dialog = new frappe.ui.Dialog({
					title: __("Technical Final Approval"),
					size: "large",
					fields: [{ fieldtype: "HTML", fieldname: "body" }],
				});
				dialog.fields_dict.body.$wrapper.html(`
					${this.render_key_values([
						[__("RFQ"), summary.rfq_name || rfqName],
						[__("Threshold"), `${this.float(summary.threshold || 0)}%`],
						[__("Final Approval"), summary.all_approved ? __("Approved") : __("Pending")],
						[__("Pending"), (summary.pending_evaluations || []).join(", ") || __("None")],
					])}
					<div class="cp-console-modal-actions cp-console-modal-actions-left">
						<button class="btn btn-primary" type="button" data-technical-approval-action="approve" data-rfq="${this.escape(summary.rfq_name || rfqName)}">${__("Approve All")}</button>
						<button class="btn btn-default" type="button" data-technical-approval-action="reject" data-rfq="${this.escape(summary.rfq_name || rfqName)}">${__("Reject All")}</button>
						<button class="btn btn-default" type="button" data-form-modal="Request for Quotation" data-name="${this.escape(summary.rfq_name || rfqName)}">${__("Open RFQ")}</button>
					</div>
					${this.render_technical_evaluation_summary(summary)}
				`);
				dialog.show();
				this.bind_dialog_events(dialog);
				if (sourceDialog) sourceDialog.hide();
			},
		});
	}




	open_new_committee_dialog() {
		const dialog = new frappe.ui.Dialog({
			title: __("New Committee"),
			fields: [
				{ fieldtype: "Data", fieldname: "committee_name", label: __("Committee Name"), reqd: 1 },
				{ fieldtype: "Int", fieldname: "minimum_no_of_members_needed_to_open", label: __("Minimum Members Required to Open"), default: 2, reqd: 1 },
				{ fieldtype: "Check", fieldname: "is_technical_bid_final_approval_committee", label: __("Technical Bid Final Approval Committee") },
			],
			primary_action_label: __("Create"),
			primary_action: (values) => {
				frappe.call({
					method: "vendor_app.api.console.create_committee",
					args: values,
					callback: (r) => {
						dialog.hide();
						this.refresh();
						if (r.message && r.message.committee) this.open_committee_setup_dialog(r.message.committee);
					},
				});
			},
		});
		dialog.show();
	}

	open_committee_setup_dialog(committee, sourceDialog) {
		if (!committee) return;
		if (sourceDialog) sourceDialog.hide();
		const dialog = new frappe.ui.Dialog({
			title: __("Manage Committee: {0}", [committee]),
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		const render = (data) => {
			dialog.fields_dict.body.$wrapper.html(`
				${this.render_key_values([
					[__("Committee"), data.committee],
					[__("Minimum Required"), data.minimum_no_of_members_needed_to_open],
					[__("Final Technical Approval"), data.is_technical_bid_final_approval_committee ? __("Yes") : __("No")],
				])}
				<div class="cp-console-modal-actions cp-console-modal-actions-left">
					<button class="btn btn-primary btn-sm cp-console-add-committee-member" type="button">${__("Add Member")}</button>
					<button class="btn btn-default btn-sm cp-console-toggle-final-approval-committee" type="button">
						${data.is_technical_bid_final_approval_committee ? __("Unset Final Approval") : __("Mark Final Approval")}
					</button>
				</div>
				${this.render_modal_table(data.members || [], [
					{ label: __("Member"), key: "full_name" },
					{ label: __("User"), key: "user" },
					{ label: __("Action"), render: (row) => `<button class="btn btn-xs btn-danger cp-console-remove-committee-member" data-user-signature="${this.escape(row.user_signature)}">${__("Remove")}</button>` },
				])}
			`);
		};
		const load = () => frappe.call({
			method: "vendor_app.api.console.get_committee_setup",
			args: { committee },
			callback: (r) => render(r.message || {}),
		});
		dialog.show();
		load();
		dialog.$wrapper.on("click.cp-console-committee", ".cp-console-add-committee-member", () => this.open_add_committee_member_dialog(committee, load));
		dialog.$wrapper.on("click.cp-console-committee", ".cp-console-toggle-final-approval-committee", () => {
			frappe.call({
				method: "vendor_app.api.console.get_committee_setup",
				args: { committee },
				callback: (r) => {
					const current = r.message && r.message.is_technical_bid_final_approval_committee ? 1 : 0;
					frappe.call({
						method: "vendor_app.api.console.update_committee_flags",
						args: {
							committee,
							is_technical_bid_final_approval_committee: current ? 0 : 1,
						},
						callback: load,
					});
				},
			});
		});
		dialog.$wrapper.on("click.cp-console-committee", ".cp-console-remove-committee-member", (event) => {
			const userSignature = $(event.currentTarget).data("user-signature");
			frappe.call({
				method: "vendor_app.api.console.remove_committee_member",
				args: { committee, user_signature: userSignature },
				callback: load,
			});
		});
	}

	open_add_committee_member_dialog(committee, onDone) {
		const dialog = new frappe.ui.Dialog({
			title: __("Add Committee Member"),
			fields: [{ fieldtype: "Link", fieldname: "user", label: __("User"), options: "User", reqd: 1 }],
			primary_action_label: __("Add"),
			primary_action: (values) => {
				frappe.call({
					method: "vendor_app.api.console.add_committee_member",
					args: { committee, user: values.user },
					callback: () => {
						dialog.hide();
						if (onDone) onDone();
					},
				});
			},
		});
		dialog.show();
	}

	open_supplier_portal_setup_dialog(supplier, sourceDialog) {
		if (!supplier) return;
		if (sourceDialog) sourceDialog.hide();
		const dialog = new frappe.ui.Dialog({
			title: __("Manage Portal Users: {0}", [supplier]),
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		const render = (data) => {
			dialog.fields_dict.body.$wrapper.html(`
				${this.render_key_values([[__("Supplier"), data.supplier_name || data.supplier]])}
				<div class="cp-console-modal-actions cp-console-modal-actions-left">
					<button class="btn btn-primary btn-sm cp-console-add-portal-user" type="button">${__("Add Portal User")}</button>
				</div>
				${this.render_modal_table(data.portal_users || [], [
					{ label: __("User"), key: "user" },
					{ label: __("Action"), render: (row) => `
						<button class="btn btn-xs btn-default cp-console-manage-portal-user" data-user="${this.escape(row.user)}">${__("Manage User")}</button>
						<button class="btn btn-xs btn-danger cp-console-remove-portal-user" data-user="${this.escape(row.user)}">${__("Remove")}</button>
					` },
				])}
			`);
		};
		const load = () => frappe.call({
			method: "vendor_app.api.console.get_supplier_portal_setup",
			args: { supplier },
			callback: (r) => render(r.message || {}),
		});
		dialog.show();
		load();
		dialog.$wrapper.on("click.cp-console-portal", ".cp-console-add-portal-user", () => this.open_add_supplier_portal_user_dialog(supplier, load));
		dialog.$wrapper.on("click.cp-console-portal", ".cp-console-manage-portal-user", (event) => {
			const user = $(event.currentTarget).data("user");
			this.open_backend_form_modal("User", user);
		});
		dialog.$wrapper.on("click.cp-console-portal", ".cp-console-remove-portal-user", (event) => {
			const user = $(event.currentTarget).data("user");
			frappe.call({
				method: "vendor_app.api.console.remove_supplier_portal_user",
				args: { supplier, user },
				callback: load,
			});
		});
	}

	open_add_supplier_portal_user_dialog(supplier, onDone) {
		const dialog = new frappe.ui.Dialog({
			title: __("Add Supplier Portal User"),
			fields: [
				{ fieldtype: "Link", fieldname: "user", label: __("Existing User"), options: "User", description: __("Use this if the user already exists.") },
				{ fieldtype: "Section Break", label: __("Or Create New User") },
				{ fieldtype: "Data", fieldname: "email", label: __("Email") },
				{ fieldtype: "Data", fieldname: "full_name", label: __("Full Name") },
			],
			primary_action_label: __("Save"),
			primary_action: (values) => {
				frappe.call({
					method: "vendor_app.api.console.add_supplier_portal_user",
					args: { supplier, user: values.user, email: values.email, full_name: values.full_name },
					callback: () => {
						dialog.hide();
						if (onDone) onDone();
					},
				});
			},
		});
		dialog.show();
	}

	open_backend_list_modal(doctype, sourceDialog) {
		if (!doctype) return;
		const route = `/app/${this.get_doctype_slug(doctype)}`;
		if (sourceDialog) sourceDialog.hide();
		const dialog = new frappe.ui.Dialog({
			title: __(doctype),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			<div class="cp-console-form-modal-head">
				<button class="btn btn-default btn-sm cp-console-expand-form" type="button">${__("Expand")}</button>
			</div>
			<div class="cp-console-form-frame-wrap">
				<iframe class="cp-console-form-frame" src="${this.escape(route)}"></iframe>
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_document_modal(url, title) {
		if (!url) return;
		const dialog = new frappe.ui.Dialog({
			title: title || __("Document"),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			<div class="cp-console-form-modal-head">
				<button class="btn btn-default btn-sm cp-console-expand-form" type="button">${__("Expand")}</button>
				<a class="btn btn-default btn-sm" href="${this.escape(url)}" target="_blank" rel="noopener noreferrer">${__("Open Page")}</a>
			</div>
			<div class="cp-console-form-frame-wrap">
				<iframe class="cp-console-form-frame" src="${this.escape(url)}"></iframe>
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	open_docs_markdown_modal(path) {
		if (!path) return;
		const dialog = new frappe.ui.Dialog({
			title: __("Document"),
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-loading">${__("Loading document...")}</div>`);
		dialog.show();
		this.bind_dialog_events(dialog);
		frappe.call({
			method: "vendor_app.api.console.get_vendor_docs_markdown",
			args: { path },
			callback: (r) => {
				const doc = r.message || {};
				dialog.set_title(doc.title || __("Document"));
				const storyControls = doc.is_story
					? `
						<div class="cp-console-doc-story-controls">
							<div class="cp-console-doc-story-state">
								<label>${this.escape(__("Story State"))}</label>
								<select class="form-control cp-console-story-state-input" ${doc.can_edit_story_state ? "" : "disabled"}>
									${(doc.story_state_options || []).map((option) => `<option value="${this.escape(option)}" ${option === (doc.story_meta || {}).state ? "selected" : ""}>${this.escape(option)}</option>`).join("")}
								</select>
							</div>
							${doc.can_edit_story_state ? `<button class="btn btn-primary btn-sm cp-console-save-story-state" type="button" data-story-path="${this.escape(doc.path || path)}">${this.escape(__("Save State"))}</button>` : ""}
						</div>
					`
					: "";
				dialog.fields_dict.body.$wrapper.html(`
					<div class="cp-console-form-modal-head">
						<button class="btn btn-default btn-sm cp-console-expand-form" type="button">${__("Expand")}</button>
					</div>
					${storyControls}
					<div class="cp-console-doc-markdown cp-console-doc-prose">${doc.html || ""}</div>
				`);
				this.bind_dialog_events(dialog);
				this.bind_docs_markdown_links(dialog.$wrapper, doc.path || path);
				this.bind_story_state_controls(dialog, doc);
			},
			error: () => {
				dialog.fields_dict.body.$wrapper.html(`<div class="cp-console-empty text-danger">${__("Unable to load the selected document.")}</div>`);
			},
		});
	}

	bind_story_state_controls(dialog, doc = {}) {
		const $wrapper = dialog.$wrapper;
		$wrapper.off("click.cp-console-story-state", ".cp-console-save-story-state");
		$wrapper.on("click.cp-console-story-state", ".cp-console-save-story-state", (event) => {
			const $button = $(event.currentTarget);
			const path = $button.data("story-path") || doc.path;
			const state = $wrapper.find(".cp-console-story-state-input").val();
			if (!path || !state) return;
			$button.prop("disabled", true).text(__("Saving..."));
			frappe.call({
				method: "vendor_app.api.console.update_vendor_story_state",
				args: { path, state },
				callback: () => {
					frappe.show_alert({ message: __("Story state updated to {0}.", [state]), indicator: "green" });
					if (doc.story_meta) doc.story_meta.state = state;
					if (this.currentView === "development-tools") this.load_development_tools();
					this.open_docs_markdown_modal(path);
					dialog.hide();
				},
				error: () => {
					$button.prop("disabled", false).text(__("Save State"));
				},
			});
		});
	}

	bind_docs_markdown_links(wrapper, currentPath) {
		const $wrapper = $(wrapper);
		$wrapper.find(".cp-console-doc-prose a").each((_, link) => {
			const $link = $(link);
			const href = String($link.attr("href") || "").trim();
			if (!href || href.startsWith("#")) return;
			if (/^(https?:)?\/\//i.test(href) || href.startsWith("mailto:")) {
				$link.attr("target", "_blank").attr("rel", "noopener noreferrer");
				return;
			}
			const resolvedPath = this.resolve_docs_markdown_path(currentPath, href);
			if (!resolvedPath) return;
			$link.attr("href", "#").attr("data-docs-markdown-link", resolvedPath);
		});
		$wrapper.off("click.cp-console-doc-links", ".cp-console-doc-prose a");
		$wrapper.on("click.cp-console-doc-links", ".cp-console-doc-prose a", (event) => {
			const $link = $(event.currentTarget);
			const resolvedPath = String($link.attr("data-docs-markdown-link") || "").trim();
			if (!resolvedPath) return;
			event.preventDefault();
			event.stopPropagation();
			this.open_docs_markdown_modal(resolvedPath);
			return false;
		});
	}

	resolve_docs_markdown_path(currentPath, href) {
		const cleanHref = String(href || "").trim().replace(/\\/g, "/");
		if (!cleanHref || cleanHref.startsWith("#")) return "";
		if (cleanHref.startsWith("docs-vendor/")) return cleanHref;
		const normalizedCurrent = String(currentPath || "").trim().replace(/\\/g, "/");
		const baseParts = normalizedCurrent ? normalizedCurrent.split("/").slice(0, -1) : ["docs-vendor"];
		const parts = cleanHref.split("/");
		const resolved = [...baseParts];
		parts.forEach((part) => {
			if (!part || part === ".") return;
			if (part === "..") {
				if (resolved.length > 1) resolved.pop();
				return;
			}
			resolved.push(part);
		});
		const joined = resolved.join("/");
		return joined.startsWith("docs-vendor/") ? joined : `docs-vendor/${joined.replace(/^\/+/, "")}`;
	}

	open_backend_form_modal(doctype, name, sourceDialog, options = {}) {
		if (!doctype || (!name && !options.isNew)) return;
		if (doctype === "Material Request" && name && !options.isNew && !options.resolved) {
			frappe.call({
				method: "vendor_app.api.console.get_open_requisition_name",
				args: { name },
				callback: (r) => {
					this.open_backend_form_modal(doctype, r.message || name, sourceDialog, { ...options, resolved: true });
				},
			});
			return;
		}
		const route = options.isNew ? this.get_new_form_url(doctype) : this.get_form_url(doctype, name);
		if (sourceDialog) sourceDialog.hide();
		const title = options.isNew ? __("New {0}", [__(doctype)]) : `${__(doctype)}: ${name}`;
		const dialog = new frappe.ui.Dialog({
			title,
			size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
		});
		dialog.fields_dict.body.$wrapper.html(`
			<div class="cp-console-form-modal-head">
				<button class="btn btn-default btn-sm cp-console-expand-form" type="button">${__("Expand")}</button>
			</div>
			<div class="cp-console-form-frame-wrap">
				<iframe class="cp-console-form-frame" src="${this.escape(route)}"></iframe>
			</div>
		`);
		dialog.show();
		this.bind_dialog_events(dialog);
	}

	toggle_form_modal_size(dialog, button) {
		const expanded = !dialog.$wrapper.hasClass("cp-console-form-expanded");
		dialog.$wrapper.toggleClass("cp-console-form-expanded", expanded);
		$(button).text(expanded ? __("Collapse") : __("Expand"));
	}

	get_form_url(doctype, name) {
		const slug = this.get_doctype_slug(doctype);
		return `/app/${slug}/${encodeURIComponent(name)}`;
	}

	get_new_form_url(doctype) {
		const slug = this.get_doctype_slug(doctype);
		const newName = `new-${slug}-${frappe.utils.get_random(10)}`;
		return `/app/${slug}/${newName}`;
	}

	get_doctype_slug(doctype) {
		return (frappe.router && frappe.router.slug)
			? frappe.router.slug(doctype)
			: doctype.toLowerCase().replace(/\s+/g, "-");
	}

	handle_rfq_evaluation_action(rfqName, sourceDialog) {
		if (!rfqName) return;
		frappe.call({
			method: "vendor_app.api.technical_evaluation.get_evaluation_dispatch_context",
			args: { rfq_name: rfqName },
			freeze: true,
			freeze_message: __("Checking technical evaluation status"),
			callback: (r) => {
				const context = r.message || {};
				if (context.existing_evaluation) {
					this.open_backend_form_modal("Vendor Technical Evaluation", context.existing_evaluation, sourceDialog);
					return;
				}
				if (!context.can_send) {
					const alreadySent = (context.existing_evaluations || []).length;
					frappe.msgprint({
						title: __("Technical Evaluation"),
						message: alreadySent
							? __("This RFQ has already been sent for evaluation. Only the selected evaluators can open their assigned evaluation.")
							: __("Technical bids must be opened before this RFQ can be sent for evaluation."),
						indicator: "orange",
					});
					return;
				}
				this.open_send_for_evaluation_dialog(rfqName, context, sourceDialog);
			},
		});
	}

	open_send_for_evaluation_dialog(rfqName, context, sourceDialog) {
		if (sourceDialog) sourceDialog.hide();
		const evaluators = context.evaluators || [];
		const dialog = new frappe.ui.Dialog({
			title: __("Send for Technical Evaluation"),
			size: "large",
			fields: [
				{
					fieldtype: "Float",
					fieldname: "threshold",
					label: __("Technical Evaluation Threshold (%)"),
					default: context.threshold || 60,
					reqd: 1,
				},
				{
					fieldtype: "Link",
					fieldname: "final_approval_committee",
					label: __("Final Technical Approval Committee"),
					options: "Committee",
					default: context.default_final_approval_committee,
					reqd: 1,
					get_query: () => ({
						filters: {
							is_technical_bid_final_approval_committee: 1,
							disabled: 0,
						},
					}),
				},
				{ fieldtype: "HTML", fieldname: "evaluators_html" },
			],
			primary_action_label: __("Send"),
			primary_action: (values) => {
				const selected = this.get_selected_evaluators(dialog);
				if (!selected.length) {
					frappe.msgprint({ message: __("Select at least one evaluator."), indicator: "orange" });
					return;
				}
				frappe.call({
					method: "vendor_app.api.technical_evaluation.send_for_evaluation_with_committee",
					args: {
						rfq_name: rfqName,
						evaluators: selected,
						threshold: values.threshold,
						final_approval_committee: values.final_approval_committee,
					},
					freeze: true,
					freeze_message: __("Sending RFQ for evaluation"),
					callback: (r) => {
						dialog.hide();
						this.refresh();
						const name = r.message && r.message.name;
						if (name) this.open_backend_form_modal("Vendor Technical Evaluation", name);
					},
				});
			},
		});
		dialog.show();
		dialog.fields_dict.evaluators_html.$wrapper.html(this.render_evaluator_checklist(evaluators));
		if (!evaluators.length) dialog.disable_primary_action();
	}

	render_evaluator_checklist(evaluators) {
		if (!evaluators.length) {
			return `<div class="text-muted">${__("No enabled users have the Vendor Technical Evaluator role.")}</div>`;
		}
		return `
			<div class="form-group">
				<label class="control-label">${__("Evaluators")}</label>
				<div class="cp-console-evaluator-list">
					${evaluators.map((user) => `
						<label class="checkbox" style="display:block; margin: 6px 0;">
							<input type="checkbox" data-evaluator-user="${this.escape(user.name)}">
							<span>${this.escape(user.full_name || user.name)} <span class="text-muted">${this.escape(user.name)}</span></span>
						</label>
					`).join("")}
				</div>
			</div>
		`;
	}

	get_selected_evaluators(dialog) {
		return dialog.fields_dict.evaluators_html.$wrapper
			.find("[data-evaluator-user]:checked")
			.map((index, element) => $(element).data("evaluator-user"))
			.get();
	}

	handle_rfq_final_approval_action(rfqName) {
		if (!rfqName) return;
		frappe.confirm(__("Send completed technical evaluations for final approval? Evaluators will no longer revise scores unless an approver rejects the evaluation."), () => {
			frappe.call({
				method: "vendor_app.api.technical_evaluation.send_to_final_approval",
				args: { rfq_name: rfqName },
				freeze: true,
				freeze_message: __("Sending for final technical approval"),
				callback: () => {
					frappe.show_alert({ message: __("Technical evaluation sent for final approval."), indicator: "green" });
					this.refresh();
				},
			});
		});
	}

	handle_open_bid_action(event, dialog) {
		const $button = $(event.currentTarget);
		const rfqName = $button.data("rfq");
		const stage = $button.data("stage");
		const todoName = $button.data("todo");
		if (!rfqName || !stage || !todoName) return;
		$button.prop("disabled", true).text(__("Opening..."));
		frappe.call({
			method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.open_supplier_quotations",
			args: { rfq_name: rfqName, stage, todo_name: todoName },
			callback: () => {
				frappe.show_alert({ message: __("Bid opening action recorded."), indicator: "green" });
				this.refresh();
				if (dialog) {
					dialog.hide();
					this.open_rfq_modal(rfqName);
				}
			},
			error: () => {
				$button.prop("disabled", false).text(stage === "technical" ? __("Open Technical Bid") : __("Open Commercial Bid"));
			},
		});
	}

	get_committee_progress_text(progress) {
		if (!progress) return "";
		const opened = this.int(progress.opened_count || 0);
		const required = this.int(progress.required_count || 0);
		const total = this.int(progress.total_count || 0);
		return total
			? __("{0} of {1} required committee members have opened ({2} total members).", [opened, required, total])
			: __("{0} of {1} required committee members have opened.", [opened, required]);
	}

	render_technical_document_link(rfqName, doc) {
		if (!doc.file_url) return this.escape(doc.document_name || __("No file attached"));
		const label = doc.document_name || doc.file_url.split("/").pop();
		const url = this.get_technical_bid_download_url(rfqName, doc.file_url);
		return `<a href="${this.escape(url)}" target="_blank" rel="noopener">${this.escape(label)}</a>`;
	}

	get_technical_bid_download_url(rfqName, fileUrl) {
		const method = "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.download_technical_bid_document";
		return `/api/method/${method}?rfq_name=${encodeURIComponent(rfqName)}&file_url=${encodeURIComponent(fileUrl || "")}`;
	}

	opening_action_label(status) {
		if (status === "Open") return __("Pending Action");
		if (status === "Closed") return __("Action Completed");
		return status || "-";
	}

	render_modal_table(rows, columns) {
		if (!rows || !rows.length) return `<div class="cp-console-empty">${__("No records found.")}</div>`;
		return `<div class="cp-console-table-wrap cp-console-modal-table"><table class="table table-bordered cp-console-table"><thead><tr>${columns.map((col) => `<th>${this.escape(col.label)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${columns.map((col) => `<td>${col.render ? col.render(row) : this.escape(row[col.key] || "")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
	}

	render_key_values(rows) {
		return `<dl class="cp-console-kv">${rows.map(([label, value]) => `<div><dt>${this.escape(label)}</dt><dd>${this.escape(value || "-")}</dd></div>`).join("")}</dl>`;
	}

	is_due(row) {
		if (!row.closing_date) return false;
		const closing = frappe.datetime.str_to_obj(`${row.closing_date} ${row.closing_time || "23:59:59"}`);
		return closing && closing <= new Date();
	}

	get_filtered(rows) {
		if (!this.searchText) return rows;
		return rows.filter((row) => JSON.stringify(row).toLowerCase().includes(this.searchText));
	}

	open_current_route() {
		const view = this.views.find((item) => item.key === this.currentView);
		if (view && view.route) frappe.set_route(...view.route);
	}

	open_route_string(route) {
		if (!route) return;
		frappe.set_route(...route.split("/"));
	}

	open_url(url) {
		window.open(url, "_blank", "noopener");
	}

	set_content(html) {
		this.wrapper.find(".cp-console-content").html(html);
	}

	status_pill(label, color) {
		return `<span class="cp-console-pill ${this.escape(color || "gray")}">${this.escape(label || "-")}</span>`;
	}

	format_percent(value) {
		const number = Number(value || 0);
		return `${number.toFixed(number % 1 ? 1 : 0)}%`;
	}

	format_qty(value, uom) {
		const number = Number(value || 0);
		return `${this.escape(number.toFixed(number % 1 ? 2 : 0))} ${this.escape(uom || "")}`.trim();
	}

	sourcing_status_color(status) {
		return {
			"Fully Sourced": "green",
			"Partially Sourced": "orange",
			"Partly Sourced": "orange",
			"Draft RFQ": "gray",
			"Partly Draft RFQ": "orange",
			"Open Balance": "blue",
			"Not Sourced": "gray",
			"No Items": "gray",
		}[status] || "gray";
	}

	money(value, currency) {
		if (value === undefined || value === null || value === "") return "";
		return `${this.escape(currency || "")} ${format_number(value, null, 2)}`.trim();
	}

	int(value) {
		return format_number(value || 0, null, 0);
	}

	float(value) {
		return format_number(value || 0, null, 2);
	}

	escape(value) {
		return frappe.utils.escape_html(value === undefined || value === null ? "" : String(value));
	}
}
