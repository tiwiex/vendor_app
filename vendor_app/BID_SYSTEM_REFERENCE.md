# Bid System Reference Documentation

## System Overview

This document provides a comprehensive reference for the Sealed Bid Workflow system implemented in ERPNext.

---

## Workflow States & Transitions

### Document States

```mermaid
graph LR
    A[Draft] -->|Submit| B[Sealed]
    B -->|Open Technical Bid| C[Technical Opened]
    C -->|Open Commercial Bid| D[Commercial Opened]
    
    style A fill:#808080
    style B fill:#28a745
    style C fill:#007bff
    style D fill:#fd7e14
```

| State | Doc Status | Color | Editable By | Description |
|-------|-----------|-------|-------------|-------------|
| **Draft** | 0 | Gray | All | Initial state, can be edited |
| **Sealed** | 1 | Green | None | Bid is sealed, no one can view contents |
| **Technical Opened** | 1 | Blue | None | Technical documents visible to evaluators |
| **Commercial Opened** | 1 | Orange | All documents + pricing visible |

### Workflow Transitions

```mermaid
sequenceDiagram
    participant Supplier
    participant System
    participant BidCommittee as Bid Opening Committee
    
    Supplier->>System: Submit Quotation
    System->>System: Auto-transition to "Sealed"
    Note over System: workflow_state = "Sealed"<br/>docstatus = 1
    
    BidCommittee->>System: Open Technical Bid
    System->>System: Transition to "Technical Opened"
    
    BidCommittee->>System: Open Commercial Bid
    System->>System: Transition to "Commercial Opened"
```

| From State | Action | Next State | Allowed Role |
|------------|--------|------------|--------------|
| Draft | Submit | Sealed | All |
| Sealed | Open Technical Bid | Technical Opened | Bid Opening Committee |
| Technical Opened | Open Commercial Bid | Commercial Opened | Bid Opening Committee |

---

## Data Architecture

### Supplier Quotation Fields

```
Supplier Quotation
├── Standard Fields
│   ├── supplier (Link to Supplier)
│   ├── company (Link to Company)
│   ├── transaction_date (Date)
│   ├── valid_till (Date) ⭐ Required
│   ├── currency (Link to Currency)
│   └── terms (Text)
│
├── Workflow Fields
│   ├── workflow_state (Data)
│   └── docstatus (Int: 0=Draft, 1=Submitted, 2=Cancelled)
│
├── Custom Fields (Bid Documents Tab)
│   ├── technical_bid_docs (Table)
│   │   └── Child Table: Vendor Supplier Quotation Technical Bid
│   │       ├── document_name (Data)
│   │       ├── file_url (Attach)
│   │       ├── file_size (Data)
│   │       └── uploaded_on (Datetime)
│   │
│   └── commercial_bid_docs (Table)
│       └── Child Table: Vendor Supplier Quotation Commercial Bid
│           ├── document_name (Data)
│           ├── file_url (Attach)
│           ├── file_size (Data)
│           └── uploaded_on (Datetime)
│
└── Items (Child Table: Supplier Quotation Item)
    ├── item_code
    ├── qty
    ├── rate
    ├── request_for_quotation (Link to RFQ)
    └── request_for_quotation_item (Data)
```

---

## System Flow

### Supplier Submission Flow

```mermaid
flowchart TD
    A[Supplier Views RFQ] --> B{Has Draft?}
    B -->|Yes| C[Load Draft]
    B -->|No| D[Create New Draft]
    
    C --> E[Fill Rates & Upload Docs]
    D --> E
    
    E --> F[Save as Draft]
    F --> G{Ready to Submit?}
    
    G -->|No| E
    G -->|Yes| H[Submit Quotation]
    
    H --> I[API: create_and_submit_quotation]
    I --> J[Fetch RFQ schedule_date]
    J --> K[Set valid_till = schedule_date]
    K --> L[Create Supplier Quotation]
    L --> M[Submit Document]
    M --> N[Workflow: Auto-seal]
    N --> O[Status: Sealed]
    
    style O fill:#28a745
```

### Bid Opening Flow

```mermaid
flowchart TD
    A[Sealed Quotations] --> B[Bid Opening Committee]
    B --> C{Opening Type?}
    
    C -->|Technical| D[Click: Open Technical Bid]
    D --> E[workflow_state = Technical Opened]
    E --> F[Technical Docs Visible]
    F --> G[Evaluators Review Technical]
    
    C -->|Commercial| H[Click: Open Commercial Bid]
    H --> I[workflow_state = Commercial Opened]
    I --> J[All Docs + Pricing Visible]
    J --> K[Evaluators Review Commercial]
    
    style E fill:#007bff
    style I fill:#fd7e14
```

---

## Portal Views

### Vendor Portal Structure

```
/vendor_portal (Homepage)
├── /rfqs (Request for Quotation List)
│   ├── Shows: RFQ Name, Date, Status
│   ├── Status Options:
│   │   ├── Pending (Yellow) - No quotation submitted
│   │   ├── Submitted (Blue) - Quotation received
│   │   └── Expired (Red) - Past deadline
│   └── Link: View Quotation (if submitted)
│
├── /rfq_detail?name=XXX (RFQ Detail & Submission)
│   ├── Form: Item rates, Terms
│   ├── Upload: Technical bid docs
│   ├── Upload: Commercial bid docs
│   ├── Actions:
│   │   ├── Save as Draft
│   │   └── Make Quotation (Submit)
│   └── Read-only if already submitted
│
├── /supplier_quotations (Supplier Quotation List)
│   ├── Shows: Quotation Name, Date, Amount, Status
│   ├── Status Display (Workflow State):
│   │   ├── Draft (Gray)
│   │   ├── Sealed (Green) ⭐
│   │   ├── Technical Opened (Blue)
│   │   └── Commercial Opened (Orange)
│   └── Link: View details
│
└── /supplier_quotation_detail?name=XXX (Quotation Detail)
    ├── Shows: Items, Pricing, Documents
    ├── Status Badge (Workflow State)
    └── Read-only (no editing after submission)
```

---

## API Endpoints

### Core APIs

```python
# 1. Create and Submit Quotation
@frappe.whitelist()
def create_and_submit_quotation(quotation_data)
```
**Purpose**: Create and immediately submit a supplier quotation from RFQ  
**Input**:
- `supplier`: Supplier name
- `company`: Company name
- `rfq_name`: RFQ reference
- `currency`: Currency code
- `items`: List of items with rates
- `technical_bid_docs`: List of uploaded files
- `commercial_bid_docs`: List of uploaded files
- `terms`: Terms and conditions

**Process**:
1. Validate supplier access
2. Fetch RFQ `schedule_date` and set as `valid_till`
3. Create Supplier Quotation document
4. Add items and documents
5. Submit document (triggers workflow → Sealed)
6. Return success/error message

**Output**:
```json
{
  "success": true,
  "quotation_name": "SUP-QTN-2026-00001",
  "message": "Quotation created and submitted successfully"
}
```

---

```python
# 2. Create Draft Quotation
@frappe.whitelist()
def create_draft_quotation(quotation_data)
```
**Purpose**: Save quotation as draft (not submitted)  
**Behavior**:
- Updates existing draft if found
- Creates new draft if none exists
- Does NOT submit the document

---

```python
# 3. Submit Draft Quotation
@frappe.whitelist()
def submit_draft_quotation(quotation_name)
```
**Purpose**: Submit a previously saved draft  
**Process**:
1. Load draft document
2. Ensure `valid_till` is set
3. Submit document
4. Workflow auto-transitions to Sealed

---

## Backend Configuration

### List View Customization

**File**: Client Script "Supplier Quotation List View Status"

```javascript
frappe.listview_settings['Supplier Quotation'] = {
    get_indicator: function(doc) {
        if (doc.workflow_state) {
            if (doc.workflow_state === 'Sealed') {
                return [__('Sealed'), 'green', 'workflow_state,=,Sealed'];
            } else if (doc.workflow_state === 'Technical Opened') {
                return [__('Technical Opened'), 'blue', 'workflow_state,=,Technical Opened'];
            } else if (doc.workflow_state === 'Commercial Opened') {
                return [__('Commercial Opened'), 'orange', 'workflow_state,=,Commercial Opened'];
            }
        }
        // Fallback to docstatus
        return [__('Submitted'), 'blue', 'docstatus,=,1'];
    }
};
```

**Key Requirement**: `workflow_state` field must be added to list view columns

---

## Permissions & Roles

### Role Hierarchy

```
┌─────────────────────────────────────┐
│         System Manager              │  Full access
└─────────────────────────────────────┘
                  │
    ┌─────────────┴─────────────┐
    │                           │
┌───▼───────────────┐  ┌────────▼──────────────┐
│ Bid Opening       │  │   C&P Officer         │
│ Committee         │  │   (Procurement)       │
└───────────────────┘  └───────────────────────┘
    │                           │
    │ Can open sealed bids      │ Cannot view sealed bids
    │                           │
    └─────────────┬─────────────┘
                  │
         ┌────────▼─────────┐
         │   Evaluator      │  View based on workflow state
         └──────────────────┘
                  │
         ┌────────▼─────────┐
         │   Supplier       │  Portal access only
         │  (Portal User)   │
         └──────────────────┘
```

### Access Control Matrix

| Role | Draft | Sealed | Technical Opened | Commercial Opened |
|------|-------|--------|------------------|-------------------|
| **Supplier** | Edit (own) | View (own) | View (own) | View (own) |
| **C&P Officer** | View all | ❌ No access | ❌ No access | View all |
| **Evaluator** | View all | ❌ No access | View technical docs | View all |
| **Bid Opening Committee** | View all | Can open | Can open | View all |
| **System Manager** | Full access | Full access | Full access | Full access |

---

## Key Implementation Details

### Valid Till Field Auto-Population

**Location**: `api/quotation.py` - All quotation creation functions

**Logic**:
```python
# Get valid_till date from RFQ schedule_date if not provided
valid_till = quotation_data.get("valid_till")
if not valid_till and quotation_data.get("rfq_name"):
    # Fetch schedule_date from RFQ
    rfq_schedule_date = frappe.db.get_value(
        "Request for Quotation",
        quotation_data.get("rfq_name"),
        "schedule_date"
    )
    if rfq_schedule_date:
        valid_till = rfq_schedule_date

# Fallback to today if still not set
if not valid_till:
    valid_till = nowdate()
```

**Why This Works**:
- Automatically uses RFQ deadline as quotation validity
- Ensures required field is always populated
- Suppliers don't need to manually enter the date

---

### Workflow Auto-Seal Mechanism

**Location**: `utils/workflow_handlers.py`

**Hook**: `after_submit` on Supplier Quotation

```python
def auto_seal_bid(doc, method=None):
    """
    Log the automatic sealing after submission.
    The workflow transitions directly from Draft -> Sealed on submit.
    """
    current_state = doc.get("workflow_state")
    
    if current_state == "Sealed":
        # Log the sealing action for audit trail
        log_bid_action(
            doc=doc,
            action="Bid Sealed",
            from_state="Draft",
            to_state="Sealed",
            user=frappe.session.user,
            notes="Automatically sealed upon submission"
        )
```

**Workflow Configuration**:
```json
{
  "state": "Draft",
  "action": "Submit",
  "next_state": "Sealed",
  "allowed": "All"
}
```

---

## Troubleshooting Guide

### Issue: List view shows "Submitted" instead of "Sealed"

**Cause**: `workflow_state` field not in list view columns  
**Solution**:
1. Open Supplier Quotation list view
2. Click on column picker (⋮)
3. Add "Workflow State" field
4. Refresh page

---

### Issue: Submission hangs with "Value missing for Valid Till"

**Cause**: `valid_till` field is required but not populated  
**Solution**: Already fixed in code - `valid_till` auto-populated from RFQ `schedule_date`

**Verify Fix**:
```python
# In bench console
sq = frappe.get_doc("Supplier Quotation", "SQ-XXX")
print(sq.valid_till)  # Should show a date
```

---

### Issue: Workflow state not changing

**Cause**: Workflow not active or transition not allowed  
**Check**:
```python
# In bench console
workflow = frappe.get_doc("Workflow", "Supplier Quotation Sealed Bid")
print(f"Active: {workflow.is_active}")
print(f"Override Status: {workflow.override_status}")

# Check user roles
print(frappe.get_roles())
```

---

## Status Badge Reference

### Portal (Supplier View)

| Status | Badge Color | CSS Class | Meaning |
|--------|-------------|-----------|---------|
| Draft | Gray | `bg-secondary` | Not submitted yet |
| Sealed | Green | `bg-success` | Submitted and sealed |
| Technical Opened | Blue | `bg-info` | Technical evaluation in progress |
| Commercial Opened | Orange | `bg-warning` | Commercial evaluation in progress |

### Backend (Internal View)

Same as above, controlled by Client Script

---

## Audit Trail

All workflow state changes are logged as Comments on the Supplier Quotation document.

**Log Format**:
```
Bid Action: [Action Name]
Transition: [From State] → [To State]
Performed by: [User Email]
Date/Time: [Timestamp]
Notes: [Additional info]
```

**View Audit Trail**:
1. Open Supplier Quotation
2. Click on "Comments" section
3. Filter by "Info" type

---

## File Structure

```
vendor_app/
├── api/
│   └── quotation.py              # API endpoints for quotation management
│
├── utils/
│   ├── workflow_handlers.py      # Workflow event handlers
│   └── email_notifications.py    # Email notifications on submit
│
├── www/
│   ├── rfqs.py                   # RFQ list page logic
│   ├── rfqs.html                 # RFQ list page template
│   ├── rfq_detail.py             # RFQ detail page logic
│   ├── rfq_detail.html           # RFQ detail page template
│   ├── supplier_quotations.py    # Quotation list page logic
│   ├── supplier_quotations.html  # Quotation list page template
│   ├── supplier_quotation_detail.py    # Quotation detail page logic
│   └── supplier_quotation_detail.html  # Quotation detail page template
│
├── fixtures/
│   ├── workflow.json             # Workflow definition
│   ├── workflow_state.json       # Workflow states
│   ├── role.json                 # Custom roles
│   ├── custom_field.json         # Custom fields
│   └── property_setter.json      # Field property modifications
│
├── public/
│   ├── js/
│   │   └── supplier_quotation_list.js  # List view customization
│   └── css/
│       └── vendor_portal.css     # Portal styling
│
└── hooks.py                      # App hooks and configurations
```

---

## Migration Commands

### Apply All Changes

```bash
cd /home/frappe/frappe-bench

# Run migrations
bench --site [site-name] migrate

# Clear cache
bench --site [site-name] clear-cache

# Clear website cache
bench --site [site-name] clear-website-cache

# Build assets (if needed)
bench build --app vendor_app
```

### Verify Workflow

```bash
bench --site [site-name] console

# In console:
workflow = frappe.get_doc("Workflow", "Supplier Quotation Sealed Bid")
print(f"Active: {workflow.is_active}")
for state in workflow.states:
    print(f"State: {state.state}, Doc Status: {state.doc_status}")
```

---

## Best Practices

### For Developers

1. **Always check workflow_state** when displaying status
2. **Include workflow_state in queries** that need to filter by state
3. **Use proper indentation** (tabs, not spaces) in Python files
4. **Clear cache** after making changes to Client Scripts
5. **Test in draft mode first** before submitting

### For Users

1. **Add workflow_state to list view** for proper status display
2. **Use Client Script** for list view customizations (no build required)
3. **Check audit trail** in Comments section for transparency
4. **Verify permissions** before opening sealed bids

---

## Change Log

### Version 1.0 (January 2026)

- ✅ Implemented sealed bid workflow
- ✅ Auto-populate valid_till from RFQ schedule_date
- ✅ Made valid_till field required
- ✅ Fixed list view to show workflow states
- ✅ Fixed RFQ list to show "Submitted" (not quotation state)
- ✅ Added proper color-coded status badges
- ✅ Created comprehensive documentation

---

## Support & References

**ERPNext Workflow Documentation**:
- [Workflows](https://docs.erpnext.com/docs/user/manual/en/setting-up/workflows)
- [Custom Scripts](https://docs.erpnext.com/docs/user/manual/en/customize-erpnext/custom-scripts)

**System Contacts**:
- **Developer**: vendor_app module
- **Site**: ingentia-poc1.erpnow.com.ng

---

*Last Updated: January 17, 2026*


