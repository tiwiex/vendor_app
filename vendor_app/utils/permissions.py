import frappe

def get_supplier_quotation_permission_query_conditions(user=None):
    if not user:
        user = frappe.session.user

    roles = frappe.get_roles(user)

    if "System Manager" in roles:
        return None

    # The Bid Opening Committee should not see sealed quotations if the parent RFQ is still sealed.
    # Once the RFQ is unsealed, they can see the sealed quotations in order to open them.
    if "Vendor Bid Opening Committee" in roles:
        return """
            `tabSupplier Quotation`.name NOT IN (
                SELECT DISTINCT sq.name
                FROM `tabSupplier Quotation` AS sq
                JOIN `tabSupplier Quotation Item` AS sqi ON sq.name = sqi.parent
                JOIN `tabRequest for Quotation` AS rfq ON sqi.request_for_quotation = rfq.name
                WHERE rfq.unsealed = 0 AND sq.workflow_state = 'Sealed'
            )
        """

    # Other users (e.g., Evaluators, C&P Officers) should not see the quotation at all while it is sealed,
    # regardless of the RFQ status. They must wait for the committee to change the workflow state.
    return """
        `tabSupplier Quotation`.workflow_state != 'Sealed'
    """
