import json
import os
from datetime import datetime
import hashlib
import re
from difflib import SequenceMatcher

def normalize_vendor_name(vendor):
    """AGGRESSIVE vendor name normalization with Hebrew and translation handling"""
    if not vendor:
        return ""
    
    # Convert to lowercase
    vendor = str(vendor).lower()
    
    # Remove ALL Hebrew characters
    vendor = re.sub(r'[\u0590-\u05FF]', '', vendor)
    
    # Remove parentheses and their content
    vendor = re.sub(r'\([^)]*\)', '', vendor)
    vendor = re.sub(r'\[[^\]]*\]', '', vendor)
    
    # Remove ALL punctuation, spaces, and special characters
    vendor = re.sub(r'[.,\-_\s\(\)\"\'\[\]]+', '', vendor)
    
    # Remove common words that don't matter
    common_words = ['market', 'mini', 'super', 'store', 'shop', 'co', 'ltd', 'inc']
    for word in common_words:
        vendor = vendor.replace(word, '')
    
    # Handle specific vendor mappings (add more as needed)
    vendor_mappings = {
        'minimarketavi': 'avi',
        'minimrktavi': 'avi', 
        'minimktavi': 'avi',
        'marketavi': 'avi',
        'avimarket': 'avi',
        'avi': 'avi',
        
        'kspcomputers': 'ksp',
        'kspcmp': 'ksp',
        'kspc': 'ksp',
        'ksp': 'ksp',
        
        'shufersal': 'shufersal',
        'shufrsail': 'shufersal',
        'shufrsal': 'shufersal',
    }
    
    # Apply exact mappings first
    if vendor in vendor_mappings:
        return vendor_mappings[vendor]
    
    # Check for partial matches
    for pattern, replacement in vendor_mappings.items():
        if pattern in vendor or vendor in pattern:
            return replacement
    
    return vendor

def normalize_date(date_str):
    """AGGRESSIVE date normalization to YYYYMMDD format"""
    if not date_str:
        return ""
    
    # Extract only digits
    digits = ''.join(filter(str.isdigit, str(date_str)))
    
    if len(digits) < 6:
        return digits
    
    if len(digits) == 8:
        # Could be YYYYMMDD or DDMMYYYY
        if digits[:4] >= '1900' and digits[:4] <= '2100':  # YYYYMMDD
            return digits
        elif digits[4:] >= '1900' and digits[4:] <= '2100':  # DDMMYYYY
            return digits[4:] + digits[2:4] + digits[:2]
        else:
            return digits
    
    elif len(digits) == 6:
        # Could be DDMMYY or YYMMDD or YYYYMM
        if digits[:2] <= '31':  # Likely DDMMYY
            year = '20' + digits[4:] if digits[4:] < '50' else '19' + digits[4:]
            return year + digits[2:4] + digits[:2]
        elif digits[:2] >= '19' or digits[:2] <= '21':  # Likely YYMMDD
            year = '20' + digits[:2] if digits[:2] < '50' else '19' + digits[:2]
            return year + digits[2:]
        else:
            return digits
    
    return digits

def normalize_amount(amount):
    """Normalize amount for comparison"""
    try:
        return float(amount)
    except (ValueError, TypeError):
        return 0.0

def normalize_invoice_number(invoice_num):
    """Normalize invoice number"""
    if not invoice_num:
        return ""
    return str(invoice_num).strip().replace('#', '').replace(' ', '')

def are_invoices_duplicate(invoice1, invoice2):
    """ENHANCED duplicate detection with aggressive normalization"""
    
    # Extract and normalize data
    vendor1 = normalize_vendor_name(invoice1.get('vendor', ''))
    vendor2 = normalize_vendor_name(invoice2.get('vendor', ''))
    
    date1 = normalize_date(invoice1.get('date', ''))
    date2 = normalize_date(invoice2.get('date', ''))
    
    amount1 = normalize_amount(invoice1.get('total_amount', 0))
    amount2 = normalize_amount(invoice2.get('total_amount', 0))
    
    invoice_num1 = normalize_invoice_number(invoice1.get('invoice_number', ''))
    invoice_num2 = normalize_invoice_number(invoice2.get('invoice_number', ''))
    
    print(f"🔍 AGGRESSIVE Comparison:")
    print(f"   Raw 1: {invoice1.get('vendor', '')} | {invoice1.get('date', '')} | ${invoice1.get('total_amount', 0)} | #{invoice1.get('invoice_number', '')}")
    print(f"   Raw 2: {invoice2.get('vendor', '')} | {invoice2.get('date', '')} | ${invoice2.get('total_amount', 0)} | #{invoice2.get('invoice_number', '')}")
    print(f"   Norm 1: {vendor1} | {date1} | ${amount1} | #{invoice_num1}")
    print(f"   Norm 2: {vendor2} | {date2} | ${amount2} | #{invoice_num2}")
    
    # Calculate exact matches
    vendor_match = vendor1 == vendor2
    date_match = date1 == date2
    amount_match = abs(amount1 - amount2) < 0.01
    invoice_num_match = invoice_num1 == invoice_num2 if invoice_num1 and invoice_num2 else False
    
    print(f"   📊 EXACT Matches:")
    print(f"      Vendor: {'✅' if vendor_match else '❌'} ({vendor1} vs {vendor2})")
    print(f"      Date: {'✅' if date_match else '❌'} ({date1} vs {date2})")
    print(f"      Amount: {'✅' if amount_match else '❌'} (${amount1} vs ${amount2})")
    print(f"      Invoice #: {'✅' if invoice_num_match else '❌'} ({invoice_num1} vs {invoice_num2})")
    
    # STRICT duplicate detection rules
    
    # Rule 1: EXACT MATCH on vendor + invoice number + amount (ignore date differences)
    if vendor_match and invoice_num_match and amount_match and invoice_num1:
        print(f"   🔄 DUPLICATE: Rule 1 - EXACT vendor + invoice # + amount")
        return True
    
    # Rule 2: EXACT MATCH on vendor + date + amount (for invoices without numbers)
    if vendor_match and date_match and amount_match:
        print(f"   🔄 DUPLICATE: Rule 2 - EXACT vendor + date + amount")
        return True
    
    # Rule 3: EXACT MATCH on vendor + amount + similar dates (within 30 days)
    if vendor_match and amount_match and dates_within_tolerance(date1, date2, 30):
        print(f"   🔄 DUPLICATE: Rule 3 - EXACT vendor + amount + similar dates")
        return True
    
    # Rule 4: EXACT invoice number + similar vendor + exact amount
    if invoice_num_match and amount_match and invoice_num1 and vendor_similarity_loose(vendor1, vendor2) > 0.7:
        print(f"   🔄 DUPLICATE: Rule 4 - EXACT invoice # + amount + similar vendor")
        return True
    
    print(f"   ✅ NOT DUPLICATE")
    return False

def dates_within_tolerance(date1, date2, tolerance_days):
    """Check if dates are within tolerance"""
    if not date1 or not date2:
        return date1 == date2
    
    if date1 == date2:
        return True
    
    try:
        if len(date1) == 8 and len(date2) == 8:
            dt1 = datetime.strptime(date1, '%Y%m%d')
            dt2 = datetime.strptime(date2, '%Y%m%d')
            diff = abs((dt1 - dt2).days)
            return diff <= tolerance_days
    except ValueError:
        pass
    
    return False

def vendor_similarity_loose(vendor1, vendor2):
    """Loose vendor similarity for fallback cases"""
    if not vendor1 or not vendor2:
        return 0.0
    
    if vendor1 == vendor2:
        return 1.0
    
    # Check if one contains the other
    if vendor1 in vendor2 or vendor2 in vendor1:
        return 0.9
    
    # Use sequence matching
    return SequenceMatcher(None, vendor1, vendor2).ratio()

def clean_duplicates():
    """Remove duplicate invoices with AGGRESSIVE detection"""
    
    # Path to the invoices file
    invoice_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'invoices.json')
    
    if not os.path.exists(invoice_file):
        print("❌ No invoices.json file found")
        return 0
    
    print(f"📂 Loading invoices from: {invoice_file}")
    
    # Load existing data
    with open(invoice_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    invoices = data.get('invoices', [])
    print(f"📊 Found {len(invoices)} total invoices")
    
    if len(invoices) <= 1:
        print("✅ No duplicates possible with 1 or fewer invoices")
        return len(invoices)
    
    # Step 1: Remove invalid invoices
    print("\n🧹 Step 1: Removing invalid invoices...")
    valid_invoices = []
    for i, invoice in enumerate(invoices):
        if (invoice.get('vendor') and 
            invoice.get('total_amount') is not None and 
            invoice.get('date')):
            valid_invoices.append(invoice)
        else:
            print(f"   🗑️ Removed invalid invoice #{i+1}: {invoice.get('vendor', 'No vendor')} - ${invoice.get('total_amount', 'No amount')}")
    
    print(f"✅ {len(valid_invoices)} valid invoices after removing invalid ones")
    
    # Step 2: AGGRESSIVE duplicate detection
    print("\n🔍 Step 2: AGGRESSIVE duplicate detection...")
    unique_invoices = []
    duplicates_found = 0
    
    for i, current_invoice in enumerate(valid_invoices):
        print(f"\n📋 Processing invoice {i+1}/{len(valid_invoices)}:")
        print(f"    {current_invoice.get('vendor')} - ${current_invoice.get('total_amount')} - {current_invoice.get('date')} - #{current_invoice.get('invoice_number', 'No #')}")
        
        is_duplicate = False
        for j, existing_invoice in enumerate(unique_invoices):
            if are_invoices_duplicate(current_invoice, existing_invoice):
                is_duplicate = True
                duplicates_found += 1
                print(f"   🔄 MARKED AS DUPLICATE (matches unique invoice #{j+1})")
                print(f"       Matches: {existing_invoice.get('vendor')} - ${existing_invoice.get('total_amount')} - {existing_invoice.get('date')}")
                break
        
        if not is_duplicate:
            unique_invoices.append(current_invoice)
            print(f"   ✅ ADDED AS UNIQUE INVOICE #{len(unique_invoices)}")
    
    print(f"\n" + "="*80)
    print(f"📊 AGGRESSIVE DUPLICATE DETECTION RESULTS:")
    print(f"="*80)
    print(f"   - Original invoices: {len(invoices)}")
    print(f"   - Valid invoices: {len(valid_invoices)}")
    print(f"   - Unique invoices: {len(unique_invoices)}")
    print(f"   - Duplicates removed: {duplicates_found}")
    print(f"   - Invalid removed: {len(invoices) - len(valid_invoices)}")
    print(f"="*80)
    
    # Show the final unique invoices
    print(f"\n📋 FINAL UNIQUE INVOICES:")
    for i, invoice in enumerate(unique_invoices):
        print(f"   {i+1}. {invoice.get('vendor')} - ${invoice.get('total_amount')} - {invoice.get('date')} - #{invoice.get('invoice_number', 'No #')}")
    
    # Step 3: Create backup and save cleaned data
    if duplicates_found > 0 or len(invoices) != len(unique_invoices):
        backup_file = invoice_file + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Backup created: {backup_file}")
        
        # Save cleaned data
        cleaned_data = {"invoices": unique_invoices}
        with open(invoice_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Cleaned data saved successfully!")
    else:
        print(f"✅ No changes needed - no duplicates found!")
    
    return len(unique_invoices)

def analyze_duplicates():
    """Analyze potential duplicates without removing them"""
    invoice_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'invoices.json')
    
    if not os.path.exists(invoice_file):
        print("❌ No invoices.json file found")
        return
    
    with open(invoice_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    invoices = data.get('invoices', [])
    print(f"📊 Analyzing {len(invoices)} invoices for duplicates...")
    
    potential_duplicates = []
    
    for i, invoice1 in enumerate(invoices):
        for j, invoice2 in enumerate(invoices[i+1:], i+1):
            if are_invoices_duplicate(invoice1, invoice2):
                potential_duplicates.append((i, j, invoice1, invoice2))
    
    print(f"\n🔍 AGGRESSIVE DUPLICATE ANALYSIS RESULTS:")
    print(f"Found {len(potential_duplicates)} duplicate pairs:")
    
    for idx, (i, j, inv1, inv2) in enumerate(potential_duplicates):
        print(f"\n{idx+1}. Duplicate pair #{i+1} and #{j+1}:")
        print(f"   A: {inv1.get('vendor')} - ${inv1.get('total_amount')} - {inv1.get('date')} - #{inv1.get('invoice_number', 'No #')}")
        print(f"   B: {inv2.get('vendor')} - ${inv2.get('total_amount')} - {inv2.get('date')} - #{inv2.get('invoice_number', 'No #')}")

if __name__ == "__main__":
    print("AGGRESSIVE DUPLICATE CLEANUP UTILITY")
    print("="*60)
    print("1. Analyze duplicates (no changes)")
    print("2. Clean duplicates (removes duplicates)")
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        analyze_duplicates()
    elif choice == "2":
        clean_duplicates()
    else:
        print("Invalid choice")