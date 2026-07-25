// Supplier Quotation opening visibility is owned by rfq_opening_process.
// vendor_app only improves the list empty state so sealed bids do not look missing.

frappe.listview_settings["Supplier Quotation"] = {
	refresh(listview) {
		setTimeout(() => show_sealed_bid_empty_state(listview), 100);
	},
};

function show_sealed_bid_empty_state(listview) {
	const message = __(
		"No open Supplier Quotations are available. Pending supplier responses are sealed and hidden until the RFQ committee opening is completed. Clearing filters will only show quotations that are already open to you."
	);

	const $root = listview?.page?.main || $(document);
	const selectors = [
		".no-result .text-muted",
		".no-result p",
		".list-empty-state .text-muted",
		".list-empty-state p",
		".list-empty-state",
	];

	for (const selector of selectors) {
		const $target = $root.find(selector).filter(":visible").first();
		if ($target.length && /No Supplier Quotation found/i.test($target.text())) {
			$target.text(message);
			return;
		}
	}
}
