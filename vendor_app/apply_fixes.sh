#!/bin/bash
# Quick migration script to apply the fixes

echo "=========================================="
echo "Applying List View and Valid Till Fixes"
echo "=========================================="
echo ""

# Navigate to bench directory
cd /home/frappe/frappe-bench

# Run migrate to apply patches
echo "Running bench migrate..."
bench --site ingentia-poc1.erpnow.com.ng migrate

# Clear cache
echo ""
echo "Clearing cache..."
bench --site ingentia-poc1.erpnow.com.ng clear-cache

# Build assets (to ensure JS changes are compiled)
echo ""
echo "Building assets..."
bench build --app vendor_app

echo ""
echo "=========================================="
echo "✓ Migration Complete!"
echo "=========================================="
echo ""
echo "Changes Applied:"
echo "1. ✓ Valid Till field is now required on Supplier Quotation"
echo "2. ✓ Backend list view now shows workflow states (Sealed, Technical Opened, etc.)"
echo ""
echo "Next Steps:"
echo "- Refresh your browser (Ctrl+Shift+R or Cmd+Shift+R)"
echo "- Navigate to Supplier Quotation list view"
echo "- You should now see 'Sealed' instead of 'Submitted'"
echo ""


