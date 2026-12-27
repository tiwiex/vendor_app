frappe.ui.form.on("Request for Quotation", {
    refresh: function(frm) {
        frappe.db.get_single_value("RFQ Opening Settings", "require_mandatory_on_rfq").then(value => {
            frm.set_df_property("minimum_expected_quotes", "reqd", value ? 1 : 0);
            frm.set_df_property("committee", "reqd", value ? 1 : 0);
            frm.set_df_property("closing_date", "reqd", value ? 1 : 0);
            frm.set_df_property("closing_time", "reqd", value ? 1 : 0);
        });

        if (!frm.is_new()) {
            show_form_bid_opening_status(frm);
        }

        if (!frm.is_new() && frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Submissions"), function() {
                show_bid_status_overview(frm, "submissions");
            }, __("View"));

            frm.add_custom_button(__("Committee Members"), function() {
                show_bid_status_overview(frm, "committee");
            }, __("View"));

            frappe.call({
                method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_manage_bid_opening",
                args: {
                    rfq_name: frm.doc.name,
                },
                callback: function(response) {
                    const result = response.message || {};
                    const stage = result.opening_stage;
                    const label = stage === "commercial" ? __("Open Commercial Bids") : __("Open Technical Bids");
                    frm.add_custom_button(__("Supplier Quotation Comparison"), function() {
                        open_supplier_quotation_comparison(frm, stage);
                    }, __("View"));
                    frm.add_custom_button(__("Bid Tabulation"), function() {
                        open_bid_tabulation(frm, stage);
                    }, __("View"));

                    if (stage && stage !== "technical") {
                        frm.add_custom_button(__("Technical Bid Documents"), function() {
                            show_technical_bid_documents(frm);
                        });
                    }

                    if (stage && stage !== "complete") {
                        frm.add_custom_button(label, function() {
                            open_bid_from_rfq(frm, result);
                        });
                    }
                },
            });
        }
    }
});

function show_form_bid_opening_status(frm) {
    frappe.call({
        method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_rfq_bid_opening_statuses",
        args: {
            rfq_names: [frm.doc.name],
        },
        callback: function(response) {
            const statuses = response.message || {};
            const status = statuses[frm.doc.name];
            if (!status || !frm.page || !frm.page.indicator) {
                return;
            }

            window.setTimeout(function() {
                const $indicator = frm.page.indicator;
                const $titleArea = frm.page.$title_area || $indicator.parent();
                $titleArea.find(".rfq-form-bid-opening-status").remove();

                $(`
                    <span class="indicator-pill ${frappe.utils.escape_html(status.color || "gray")} whitespace-nowrap rfq-form-bid-opening-status"
                        title="${frappe.utils.escape_html(status.title || "")}">
                        <span>${frappe.utils.escape_html(status.label || "")}</span>
                    </span>
                `).insertAfter($indicator);
            }, 0);
        },
    });
}

function open_bid_from_rfq(frm, opening) {
    if (!opening.is_closed) {
        frappe.msgprint({
            title: __("Bid Not Closed"),
            indicator: "orange",
            message: __("This RFQ has not reached its closing date/time yet. Bid opening will be available after {0}.", [frappe.datetime.str_to_user(opening.closing_datetime)]),
        });
        return;
    }

    if (opening.opening_stage === "complete") {
        frappe.msgprint({
            title: __("Bid Opening Complete"),
            indicator: "green",
            message: __("Technical and commercial bid opening has already been completed for this RFQ."),
        });
        return;
    }

    if (!opening.todo || !opening.todo.name) {
        frappe.msgprint({
            title: __("No Opening Task Assigned"),
            indicator: "orange",
            message: __("There is no open bid-opening ToDo assigned to you for this RFQ. Check the RFQ committee members or ask the procurement admin to regenerate the RFQ opening tasks."),
        });
        return;
    }

    frappe.call({
        method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.open_bid_from_rfq",
        args: {
            rfq_name: frm.doc.name,
            stage: opening.opening_stage,
        },
        freeze: true,
        callback: function(response) {
            const result = response.message || {};
            if (result.waiting_for_quorum) {
                frappe.msgprint({
                    title: __("Opening Recorded"),
                    indicator: "blue",
                    message: __("Your bid-opening action has been recorded. The bid will open when the required committee quorum is reached."),
                });
            }
            frm.reload_doc();
        },
    });
}

function show_bid_status_overview(frm, activeSection) {
    frappe.call({
        method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_bid_status_overview",
        args: {
            rfq_name: frm.doc.name,
        },
        freeze: true,
        callback: function(response) {
            const overview = response.message || {};
            const dialog = new frappe.ui.Dialog({
                title: activeSection === "committee" ? __("RFQ Committee Members") : __("RFQ Submissions"),
                size: "large",
                fields: [
                    {
                        fieldtype: "HTML",
                        fieldname: "bid_status",
                        options: render_bid_status_overview(overview, activeSection),
                    },
                ],
            });
            dialog.show();
        },
    });
}

function show_technical_bid_documents(frm) {
    frappe.call({
        method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_opened_technical_bid_documents",
        args: {
            rfq_name: frm.doc.name,
        },
        freeze: true,
        callback: function(response) {
            const rows = response.message || [];
            const dialog = new frappe.ui.Dialog({
                title: __("Technical Bid Documents"),
                size: "large",
                fields: [
                    {
                        fieldtype: "HTML",
                        fieldname: "technical_bid_documents",
                        options: render_technical_bid_documents(rows, frm.doc.name),
                    },
                ],
            });
            dialog.show();
        },
    });
}

function open_supplier_quotation_comparison(frm, stage) {
    if (stage !== "complete") {
        frappe.msgprint({
            title: __("Commercial Bids Not Opened"),
            indicator: "orange",
            message: __("Supplier Quotation Comparison is available only after the commercial bid opening is completed. Use Technical Bid Documents for the technical review stage."),
        });
        return;
    }

    frappe.set_route("query-report", "Supplier Quotation Comparison", {
        request_for_quotation: frm.doc.name,
    });
}

function open_bid_tabulation(frm, stage) {
    if (stage !== "complete") {
        frappe.msgprint({
            title: __("Commercial Bids Not Opened"),
            indicator: "orange",
            message: __("Bid Tabulation is available only after the commercial bid opening is completed. Use Technical Bid Documents for the technical review stage."),
        });
        return;
    }

    frappe.call({
        method: "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_supplier_quotation_comparison",
        args: {
            rfq_name: frm.doc.name,
        },
        freeze: true,
        callback: function(response) {
            const comparison = response.message || {};
            const dialog = new frappe.ui.Dialog({
                title: __("Bid Tabulation"),
                size: "extra-large",
                fields: [
                    {
                        fieldtype: "HTML",
                        fieldname: "supplier_quotation_comparison",
                        options: render_supplier_quotation_comparison(comparison),
                    },
                ],
            });
            dialog.show();
            bind_supplier_quotation_comparison_filters(dialog, comparison);
        },
    });
}

function render_supplier_quotation_comparison(comparison) {
    const suppliers = comparison.suppliers || [];
    const items = comparison.items || [];
    const rfq = comparison.rfq || {};
    const rfqTitle = rfq.rfq_title || rfq.title || "";

    if (!suppliers.length) {
        return `<p class="text-muted">${__("No commercially opened Supplier Quotations found for this RFQ.")}</p>`;
    }

    const summaryRows = suppliers.map((row) => {
        const rank = row.lowest_total
            ? `<span class="indicator-pill green">${__("Lowest")}</span>`
            : frappe.utils.escape_html(String(row.rank || ""));
        return `
            <tr>
                <td>${rank}</td>
                <td>${frappe.utils.escape_html(row.supplier || "")}</td>
                <td>${frappe.utils.escape_html(row.supplier_quotation || "")}</td>
                <td>${frappe.utils.escape_html(row.currency || "")}</td>
                <td class="text-right">${format_currency(row.grand_total || 0, row.currency)}</td>
                <td>${row.valid_till ? frappe.datetime.str_to_user(row.valid_till) : "-"}</td>
                <td>${frappe.utils.escape_html(row.status || "")}</td>
            </tr>
        `;
    }).join("");

    const supplierOptions = suppliers.map((row) => {
        const supplier = frappe.utils.escape_html(row.supplier || "");
        return `<option value="${supplier}">${supplier}</option>`;
    }).join("");

    return `
        <div class="mb-3">
            <div class="row">
                <div class="col-sm-4"><strong>${frappe.utils.escape_html(comparison.supplier_count || 0)}</strong><br><span class="text-muted">${__("Suppliers compared")}</span></div>
                <div class="col-sm-4"><strong>${frappe.utils.escape_html(comparison.item_count || 0)}</strong><br><span class="text-muted">${__("Quotation lines")}</span></div>
                <div class="col-sm-4"><strong>${frappe.utils.escape_html(rfq.name || "")}</strong><br><span class="text-muted">${frappe.utils.escape_html(rfqTitle || __("RFQ"))}</span></div>
            </div>
        </div>
        <h5>${__("Supplier Totals")}</h5>
        <div class="table-responsive mb-4">
            <table class="table table-bordered">
                <thead>
                    <tr>
                        <th>${__("Rank")}</th>
                        <th>${__("Supplier")}</th>
                        <th>${__("Supplier Quotation")}</th>
                        <th>${__("Currency")}</th>
                        <th class="text-right">${__("Total")}</th>
                        <th>${__("Valid Till")}</th>
                        <th>${__("Status")}</th>
                    </tr>
                </thead>
                <tbody>${summaryRows}</tbody>
            </table>
        </div>
        <h5>${__("Quotation Lines")}</h5>
        <div class="row mb-3">
            <div class="col-sm-5">
                <label class="control-label">${__("Supplier")}</label>
                <select class="form-control rfq-comparison-supplier-filter">
                    <option value="">${__("All Suppliers")}</option>
                    ${supplierOptions}
                </select>
            </div>
            <div class="col-sm-5">
                <label class="control-label">${__("Item")}</label>
                <input class="form-control rfq-comparison-item-filter" type="text" placeholder="${__("Filter by item code or name")}">
            </div>
            <div class="col-sm-2">
                <label class="control-label">&nbsp;</label>
                <button class="btn btn-default btn-sm btn-block rfq-comparison-clear-filters">${__("Clear")}</button>
            </div>
        </div>
        <div class="table-responsive">
            <table class="table table-bordered">
                <thead>
                    <tr>
                        <th>${__("Supplier")}</th>
                        <th>${__("Supplier Quotation")}</th>
                        <th>${__("Item Code")}</th>
                        <th>${__("Item Name")}</th>
                        <th class="text-right">${__("Qty")}</th>
                        <th>${__("UOM")}</th>
                        <th class="text-right">${__("Rate")}</th>
                        <th class="text-right">${__("Amount")}</th>
                    </tr>
                </thead>
                <tbody class="rfq-comparison-lines">${render_supplier_quotation_comparison_lines(items)}</tbody>
            </table>
        </div>
    `;
}

function bind_supplier_quotation_comparison_filters(dialog, comparison) {
    const $wrapper = dialog.$wrapper;
    const items = comparison.items || [];
    const $supplierFilter = $wrapper.find(".rfq-comparison-supplier-filter");
    const $itemFilter = $wrapper.find(".rfq-comparison-item-filter");
    const $lines = $wrapper.find(".rfq-comparison-lines");

    const applyFilters = function() {
        const supplier = ($supplierFilter.val() || "").toLowerCase();
        const itemSearch = ($itemFilter.val() || "").toLowerCase();
        const filtered = items.filter((row) => {
            const supplierMatches = !supplier || (row.supplier || "").toLowerCase() === supplier;
            const itemText = `${row.item_code || ""} ${row.item_name || ""} ${row.description || ""}`.toLowerCase();
            const itemMatches = !itemSearch || itemText.includes(itemSearch);
            return supplierMatches && itemMatches;
        });
        $lines.html(render_supplier_quotation_comparison_lines(filtered));
    };

    $supplierFilter.on("change", applyFilters);
    $itemFilter.on("input", applyFilters);
    $wrapper.find(".rfq-comparison-clear-filters").on("click", function() {
        $supplierFilter.val("");
        $itemFilter.val("");
        applyFilters();
    });
}

function render_supplier_quotation_comparison_lines(items) {
    if (!items.length) {
        return `
            <tr>
                <td colspan="8" class="text-muted text-center">${__("No quotation lines match the selected filters.")}</td>
            </tr>
        `;
    }

    return items.map((row) => {
        return `
            <tr>
                <td>${frappe.utils.escape_html(row.supplier || "")}</td>
                <td>${frappe.utils.escape_html(row.supplier_quotation || "")}</td>
                <td>${frappe.utils.escape_html(row.item_code || "")}</td>
                <td>${frappe.utils.escape_html(row.item_name || "")}</td>
                <td class="text-right">${format_number(row.qty || 0)}</td>
                <td>${frappe.utils.escape_html(row.uom || "")}</td>
                <td class="text-right">${format_currency(row.rate || 0, row.currency)}</td>
                <td class="text-right">${format_currency(row.amount || 0, row.currency)}</td>
            </tr>
        `;
    }).join("");
}

function render_bid_status_overview(overview, activeSection) {
    const submissions = render_submission_register(overview.register || {});
    const committee = render_committee_members(overview.committee_members || []);

    if (activeSection === "committee") {
        return `${committee}${submissions}`;
    }

    return `
        ${submissions}
        ${committee}
    `;
}

function render_submission_register(register) {
    const rows = register.rows || [];
    const submitted = cint(register.submitted_count || 0);
    const invited = cint(register.invited_count || 0);
    const pending = cint(register.pending_count || 0);

    const body = rows.map((row) => {
        const status = row.submitted
            ? `<span class="indicator-pill green">${__("Submitted")}</span>`
            : `<span class="indicator-pill gray">${__("Not Submitted")}</span>`;
        const bidStatus = row.bid_status
            ? frappe.utils.escape_html(row.bid_status)
            : "-";
        const lastSubmitted = row.last_submitted_on
            ? frappe.datetime.str_to_user(row.last_submitted_on)
            : "-";

        return `
            <tr>
                <td>${frappe.utils.escape_html(row.supplier || "")}</td>
                <td>${frappe.utils.escape_html(row.email_id || "")}</td>
                <td>${row.email_sent ? __("Yes") : __("No")}</td>
                <td>${status}</td>
                <td class="text-right">${cint(row.submission_count || 0)}</td>
                <td>${lastSubmitted}</td>
                <td>${bidStatus}</td>
            </tr>
        `;
    }).join("");

    const emptyMessage = `<p class="text-muted">${__("No suppliers are listed on this RFQ.")}</p>`;
    const table = rows.length
        ? `
            <div class="table-responsive">
                <table class="table table-bordered">
                    <thead>
                        <tr>
                            <th>${__("Supplier")}</th>
                            <th>${__("Email")}</th>
                            <th>${__("Email Sent")}</th>
                            <th>${__("Submission")}</th>
                            <th class="text-right">${__("Count")}</th>
                            <th>${__("Last Submitted")}</th>
                            <th>${__("Bid Status")}</th>
                        </tr>
                    </thead>
                    <tbody>${body}</tbody>
                </table>
            </div>
        `
        : emptyMessage;

    return `
        <div class="mb-3">
            <div class="row">
                <div class="col-sm-4"><strong>${submitted} / ${invited}</strong><br><span class="text-muted">${__("Suppliers submitted")}</span></div>
                <div class="col-sm-4"><strong>${pending}</strong><br><span class="text-muted">${__("Awaiting submission")}</span></div>
                <div class="col-sm-4"><strong>${frappe.utils.escape_html(register.opening_stage || "")}</strong><br><span class="text-muted">${__("Opening stage")}</span></div>
            </div>
        </div>
        <p class="text-muted">${__("This register confirms receipt only. It does not expose prices, quotation lines, or bid documents while bids are sealed.")}</p>
        ${table}
    `;
}

function render_committee_members(rows) {
    if (!rows.length) {
        return `
            <h5>${__("Committee Members")}</h5>
            <p class="text-muted">${__("No committee members found for this RFQ.")}</p>
        `;
    }

    const body = rows.map((row) => {
        const lastAction = row.last_action_on ? frappe.datetime.str_to_user(row.last_action_on) : "-";
        return `
            <tr>
                <td>${frappe.utils.escape_html(row.full_name || "")}</td>
                <td>${frappe.utils.escape_html(row.user_id || "")}</td>
                <td>${frappe.utils.escape_html(row.opening_action || "")}</td>
                <td>${lastAction}</td>
            </tr>
        `;
    }).join("");

    return `
        <h5>${__("Committee Members")}</h5>
        <div class="table-responsive">
            <table class="table table-bordered">
                <thead>
                    <tr>
                        <th>${__("Name")}</th>
                        <th>${__("User")}</th>
                        <th>${__("Opening Task")}</th>
                        <th>${__("Last Action")}</th>
                    </tr>
                </thead>
                <tbody>${body}</tbody>
            </table>
        </div>
    `;
}

function render_technical_bid_documents(rows, rfqName) {
    const intro = `
        <h5>${__("Technical Bid Documents")}</h5>
    `;

    if (!rows.length) {
        return `${intro}<p class="text-muted">${__("Technical bid documents are shown here only after technical opening is completed, and only to authorized committee/procurement users.")}</p>`;
    }

    const body = rows.map((row) => {
        const downloadUrl = `/api/method/vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.download_technical_bid_document?rfq_name=${encodeURIComponent(rfqName)}&file_url=${encodeURIComponent(row.file_url || "")}`;
        const documentLink = row.file_url
            ? `<a href="${downloadUrl}" target="_blank" rel="noopener">${frappe.utils.escape_html(row.document_name || row.file_url)}</a>`
            : frappe.utils.escape_html(row.document_name || __("No document attached"));

        return `
            <tr>
                <td>${frappe.utils.escape_html(row.supplier || "")}</td>
                <td>${frappe.utils.escape_html(row.supplier_quotation || "")}</td>
                <td>${documentLink}</td>
            </tr>
        `;
    }).join("");

    return `
        ${intro}
        <div class="table-responsive">
            <table class="table table-bordered">
                <thead>
                    <tr>
                        <th>${__("Supplier")}</th>
                        <th>${__("Supplier Quotation")}</th>
                        <th>${__("Technical Document")}</th>
                    </tr>
                </thead>
                <tbody>${body}</tbody>
            </table>
        </div>
    `;
}
