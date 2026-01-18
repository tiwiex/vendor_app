#!/usr/bin/env python3
"""
Quick script to diagnose and fix workflow issues
Run from bench directory: python3 apps/vendor_app/vendor_app/debug_workflow.py
"""

import frappe
from frappe import _

def execute():
    frappe.connect(site="ingentia-poc1.erpnow.com.ng")
    
    print("\n" + "="*60)
    print("WORKFLOW STATUS DIAGNOSTIC")
    print("="*60 + "\n")
    
    # Check workflow configuration
    print("1. Checking Workflow Configuration...")
    workflow = frappe.get_doc("Workflow", "Supplier Quotation Sealed Bid")
    print(f"   Workflow: {workflow.name}")
    print(f"   Active: {workflow.is_active}")
    print(f"   States:")
    for state in workflow.states:
        print(f"      - {state.state} (doc_status={state.doc_status})")
    print(f"   Transitions:")
    for trans in workflow.transitions:
        print(f"      - {trans.state} → {trans.next_state} ({trans.action})")
    
    # Check quotations by workflow state
    print("\n2. Checking Supplier Quotations...")
    quotations = frappe.db.sql("""
        SELECT 
            workflow_state, 
            docstatus,
            COUNT(*) as count
        FROM `tabSupplier Quotation`
        GROUP BY workflow_state, docstatus
        ORDER BY docstatus, workflow_state
    """, as_dict=1)
    
    for q in quotations:
        state = q.workflow_state or "(No workflow state)"
        status_label = ["Draft", "Submitted", "Cancelled"][q.docstatus]
        print(f"   {state} (docstatus={q.docstatus}/{status_label}): {q.count} quotations")
    
    # Check RFQ quote status
    print("\n3. Checking RFQ Quote Status...")
    rfq_statuses = frappe.db.sql("""
        SELECT 
            quote_status,
            COUNT(*) as count
        FROM `tabRequest for Quotation Supplier`
        GROUP BY quote_status
    """, as_dict=1)
    
    for status in rfq_statuses:
        print(f"   {status.quote_status}: {status.count} RFQ suppliers")
    
    # Find problematic quotations
    print("\n4. Finding Problematic Quotations...")
    submitted_quotations = frappe.db.sql("""
        SELECT name, workflow_state, docstatus, creation
        FROM `tabSupplier Quotation`
        WHERE workflow_state = 'Submitted' AND docstatus = 1
        ORDER BY creation DESC
    """, as_dict=1)
    
    if submitted_quotations:
        print(f"   Found {len(submitted_quotations)} quotations stuck in 'Submitted' state:")
        for sq in submitted_quotations[:5]:  # Show first 5
            print(f"      - {sq.name} (created: {sq.creation})")
    else:
        print("   ✓ No quotations stuck in 'Submitted' state")
    
    # Fix them
    if submitted_quotations:
        print(f"\n5. Fixing {len(submitted_quotations)} quotations...")
        for sq in submitted_quotations:
            frappe.db.set_value("Supplier Quotation", sq.name, "workflow_state", "Sealed", update_modified=False)
            print(f"   ✓ Fixed {sq.name}")
        frappe.db.commit()
        print(f"   All quotations updated to 'Sealed' state")
    
    print("\n" + "="*60)
    print("DIAGNOSTIC COMPLETE")
    print("="*60 + "\n")
    
    frappe.destroy()

if __name__ == "__main__":
    execute()



