import json
import os
import uuid
from datetime import datetime

def is_duplicate_invoice(new_invoice, existing_invoices):
    """
    Check if an invoice is a duplicate based on invoice number (primary) and other fields (secondary)
    """
    new_invoice_num = new_invoice.get('invoice_number', '').strip()
    new_vendor = new_invoice.get('vendor', '').strip().lower()
    new_date = new_invoice.get('date', '').strip()
    new_total = str(new_invoice.get('total_amount', 0))
    
    for existing in existing_invoices:
        existing_invoice_num = existing.get('invoice_number', '').strip()
        existing_vendor = existing.get('vendor', '').strip().lower()
        existing_date = existing.get('date', '').strip()
        existing_total = str(existing.get('total_amount', 0))
        
        # Primary check: If both have invoice numbers and they match with same vendor
        if (new_invoice_num and existing_invoice_num and 
            new_invoice_num == existing_invoice_num and 
            new_vendor == existing_vendor):
            print(f"🔄 DUPLICATE FOUND - Invoice #{new_invoice_num} from {new_vendor}")
            return True
        
        # Secondary check: Exact match on vendor, date, and total (for invoices without numbers)
        if (not new_invoice_num and not existing_invoice_num and
            new_vendor == existing_vendor and
            new_date == existing_date and
            new_total == existing_total):
            print(f"🔄 DUPLICATE FOUND - {new_vendor} ${new_total} on {new_date}")
            return True
    
    return False

def save_invoice_to_json(invoice_text):
    """
    Save invoice data to JSON file with enhanced duplicate checking and JSON parsing
    """
    try:
        # Parse the invoice text to extract structured data
        invoice_data = parse_invoice_text(invoice_text)
        
        if not invoice_data:
            print("❌ Could not parse invoice data")
            return False
        
        # Get the data directory path
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        data_dir = os.path.join(project_root, 'data')
        
        # Create data directory if it doesn't exist
        os.makedirs(data_dir, exist_ok=True)
        
        invoice_file = os.path.join(data_dir, 'invoices.json')
        
        # Load existing data
        existing_data = {"invoices": []}
        if os.path.exists(invoice_file):
            try:
                with open(invoice_file, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            except json.JSONDecodeError:
                print("⚠️ Invalid JSON file, creating new one")
                existing_data = {"invoices": []}
        
        existing_invoices = existing_data.get('invoices', [])
        
        # Check for duplicates
        if is_duplicate_invoice(invoice_data, existing_invoices):
            print("🔄 Duplicate invoice detected - not saving")
            print(f"   Vendor: {invoice_data.get('vendor')}")
            print(f"   Invoice #: {invoice_data.get('invoice_number')}")
            print(f"   Date: {invoice_data.get('date')}")
            print(f"   Amount: ${invoice_data.get('total_amount')}")
            return False
        
        # Add unique ID and timestamp
        invoice_data['id'] = str(uuid.uuid4())
        invoice_data['processed_date'] = datetime.now().isoformat()
        
        # Add to existing invoices
        existing_invoices.append(invoice_data)
        
        # Save back to file
        with open(invoice_file, 'w', encoding='utf-8') as f:
            json.dump({"invoices": existing_invoices}, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Invoice saved successfully")
        print(f"   Vendor: {invoice_data.get('vendor')}")
        print(f"   Invoice #: {invoice_data.get('invoice_number')}")
        print(f"   Total: ${invoice_data.get('total_amount')}")
        print(f"   Items: {len(invoice_data.get('items', []))}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error saving invoice: {e}")
        import traceback
        traceback.print_exc()
        return False

def parse_invoice_text(invoice_text):
    """
    Enhanced parse function that handles both JSON and text formats
    """
    try:
        print(f"🔍 Parsing invoice text of length: {len(invoice_text)}")
        print(f"🔍 First 200 chars: {invoice_text[:200]}")
        
        # Check if it's JSON format (starts with ```json)
        if invoice_text.strip().startswith('```json'):
            print("📋 Detected JSON format, extracting...")
            # Extract JSON from markdown code block
            lines = invoice_text.strip().split('\n')
            json_lines = []
            in_json = False
            
            for line in lines:
                if line.strip() == '```json':
                    in_json = True
                    continue
                elif line.strip() == '```':
                    break
                elif in_json:
                    json_lines.append(line)
            
            json_text = '\n'.join(json_lines)
            print(f"📋 Extracted JSON: {json_text[:200]}...")
            
            try:
                invoice_data = json.loads(json_text)
                print(f"✅ Successfully parsed JSON format")
                print(f"   Vendor: {invoice_data.get('vendor')}")
                print(f"   Total: {invoice_data.get('total_amount')}")
                
                # Validate and clean the data
                if not invoice_data.get('vendor') or not invoice_data.get('total_amount'):
                    print(f"⚠️ Missing required fields in JSON data")
                    return None
                
                # Ensure category is set
                if not invoice_data.get('category'):
                    invoice_data['category'] = auto_categorize(invoice_data.get('vendor', ''))
                
                return invoice_data
                
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON: {e}")
                # Fall back to text parsing
                return parse_text_format(invoice_text)
        
        else:
            # Parse as text format
            print("📋 Parsing as text format...")
            return parse_text_format(invoice_text)
        
    except Exception as e:
        print(f"❌ Error parsing invoice text: {e}")
        import traceback
        traceback.print_exc()
        return None

def parse_text_format(invoice_text):
    """
    Parse text format invoices
    """
    try:
        lines = invoice_text.strip().split('\n')
        invoice_data = {
            'vendor': '',
            'date': '',
            'invoice_number': '',
            'total_amount': 0,
            'items': [],
            'category': 'Unknown'
        }
        
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('=') or line.startswith('-'):
                continue
            
            # Parse different sections with better regex patterns
            if any(keyword in line.lower() for keyword in ['vendor:', 'store:', 'merchant:']):
                invoice_data['vendor'] = line.split(':', 1)[1].strip()
            elif 'date:' in line.lower():
                invoice_data['date'] = line.split(':', 1)[1].strip()
            elif any(keyword in line.lower() for keyword in ['invoice number:', 'receipt number:', 'invoice #:', 'receipt #:']):
                invoice_data['invoice_number'] = line.split(':', 1)[1].strip()
            elif any(keyword in line.lower() for keyword in ['total amount:', 'total:', 'grand total:']):
                try:
                    amount_str = line.split(':', 1)[1].strip().replace('$', '').replace(',', '').replace('₪', '')
                    invoice_data['total_amount'] = float(amount_str)
                except:
                    pass
            elif 'category:' in line.lower():
                invoice_data['category'] = line.split(':', 1)[1].strip()
            elif 'items:' in line.lower():
                current_section = 'items'
            elif current_section == 'items' and ('•' in line or '-' in line or line.startswith('Item')):
                # Parse item line
                item_data = parse_item_line(line)
                if item_data:
                    invoice_data['items'].append(item_data)
        
        # Validate required fields
        if not invoice_data['vendor'] or not invoice_data['total_amount']:
            print(f"⚠️ Missing required fields in text format")
            print(f"   Vendor: '{invoice_data['vendor']}'")
            print(f"   Total: {invoice_data['total_amount']}")
            return None
        
        # Auto-categorize if not set
        if invoice_data['category'] == 'Unknown':
            invoice_data['category'] = auto_categorize(invoice_data['vendor'])
        
        print(f"✅ Successfully parsed text format")
        return invoice_data
        
    except Exception as e:
        print(f"❌ Error parsing text format: {e}")
        return None

def parse_item_line(line):
    """Parse a single item line"""
    try:
        # Remove bullet points and clean up
        clean_line = line.replace('•', '').replace('-', '').strip()
        
        # Try to extract description and amount
        parts = clean_line.split('$')
        if len(parts) >= 2:
            description = parts[0].strip()
            try:
                amount = float(parts[-1].strip())
                return {
                    'description': description,
                    'amount': amount
                }
            except:
                pass
        
        # If no price found, just save description
        if clean_line and not clean_line.startswith('Item'):
            return {
                'description': clean_line,
                'amount': 0
            }
        
        return None
        
    except Exception as e:
        print(f"⚠️ Error parsing item line: {e}")
        return None

def auto_categorize(vendor):
    """Auto-categorize based on vendor name"""
    vendor_lower = vendor.lower()
    
    if any(word in vendor_lower for word in ['supermarket', 'grocery', 'market', 'food', 'minimarket', 'mini-market']):
        return 'Grocery'
    elif any(word in vendor_lower for word in ['restaurant', 'cafe', 'pizza', 'burger']):
        return 'Dining'
    elif any(word in vendor_lower for word in ['gas', 'fuel', 'station']):
        return 'Gas'
    elif any(word in vendor_lower for word in ['pharmacy', 'medical', 'health']):
        return 'Healthcare'
    elif any(word in vendor_lower for word in ['clothing', 'fashion', 'apparel']):
        return 'Clothing'
    else:
        return 'Other'

def load_invoices():
    """Load all invoices from JSON file"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        invoice_file = os.path.join(project_root, 'data', 'invoices.json')
        
        if os.path.exists(invoice_file):
            with open(invoice_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('invoices', [])
        return []
        
    except Exception as e:
        print(f"❌ Error loading invoices: {e}")
        return []