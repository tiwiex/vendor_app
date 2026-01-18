# Run this in bench console to diagnose and fix
# cd /home/frappe/frappe-bench
# bench --site ingentia-poc1.erpnow.com.ng console
# Then paste this code:

# Check workflow
workflow = frappe.get_doc("Workflow", "Supplier Quotation Sealed Bid")
print("Workflow Transitions:")
for t in workflow.transitions:
    print(f"  {t.state} -> {t.action} -> {t.next_state}")

# Check quotations stuck in Submitted
stuck = frappe.db.sql("""
    SELECT name, workflow_state, docstatus 
    FROM `tabSupplier Quotation` 
    WHERE workflow_state = 'Submitted' AND docstatus = 1
    ORDER BY creation DESC
    LIMIT 10
""", as_dict=1)

print(f"\nQuotations stuck in 'Submitted': {len(stuck)}")
for s in stuck:
    print(f"  {s.name}")

# Fix them
if stuck:
    for s in stuck:
        frappe.db.set_value("Supplier Quotation", s.name, "workflow_state", "Sealed", update_modified=False)
    frappe.db.commit()
    print(f"\n✓ Fixed {len(stuck)} quotations - set to 'Sealed'")

# Check RFQs with wrong quote_status  
rfqs_wrong = frappe.db.sql("""
    SELECT 
        rfqs.parent as rfq_name,
        rfqs.supplier,
        rfqs.quote_status,
        COUNT(sq.name) as submitted_count
    FROM `tabRequest for Quotation Supplier` rfqs
    LEFT JOIN `tabSupplier Quotation Item` sqi 
        ON sqi.request_for_quotation = rfqs.parent
    LEFT JOIN `tabSupplier Quotation` sq 
        ON sq.name = sqi.parent 
        AND sq.supplier = rfqs.supplier
        AND sq.docstatus = 1
    WHERE rfqs.quote_status = 'Received'
    GROUP BY rfqs.parent, rfqs.supplier
    HAVING submitted_count = 0
""", as_dict=1)

print(f"\nRFQs showing 'Received' but no submitted quotation: {len(rfqs_wrong)}")
for r in rfqs_wrong[:10]:
    print(f"  {r.rfq_name} - {r.supplier}")

# Fix RFQ quote_status
if rfqs_wrong:
    for r in rfqs_wrong:
        frappe.db.sql("""
            UPDATE `tabRequest for Quotation Supplier`
            SET quote_status = 'Pending'
            WHERE parent = %s AND supplier = %s
        """, (r.rfq_name, r.supplier))
    frappe.db.commit()
    print(f"\n✓ Fixed {len(rfqs_wrong)} RFQs - set to 'Pending'")

print("\n✓ All fixes applied!")



