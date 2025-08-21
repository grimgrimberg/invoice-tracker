def load_json(file_path):
    import json
    with open(file_path, 'r') as file:
        return json.load(file)

def save_json(data, file_path):
    import json
    with open(file_path, 'w') as file:
        json.dump(data, file)

def validate_invoice_data(invoice_data):
    required_fields = ['id', 'amount', 'date', 'type']
    return all(field in invoice_data for field in required_fields)

def format_invoice_data(invoice_data):
    return {
        'id': invoice_data['id'],
        'amount': round(invoice_data['amount'], 2),
        'date': invoice_data['date'],
        'type': invoice_data['type'].capitalize()
    }