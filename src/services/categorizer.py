def categorize_invoice(invoice):
    # Placeholder function to categorize an invoice
    # This function should analyze the invoice content and return its category
    # For example, it could return 'utilities', 'pharmacy', etc.
    return "unknown"

def categorize_invoices(invoices):
    categorized_invoices = {}
    for invoice in invoices:
        category = categorize_invoice(invoice)
        if category not in categorized_invoices:
            categorized_invoices[category] = []
        categorized_invoices[category].append(invoice)
    return categorized_invoices