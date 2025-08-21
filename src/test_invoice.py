import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.invoice_analyzer import analyze_invoice
from database.json_storage import save_invoice_to_json

def test_sample_invoice():
    """Test the specific sample invoice"""
    
    # Path to the sample invoice
    sample_invoice = r"C:\Users\yuval\AI_DEV-Institue\30.7.25\invoice-tracker\sample_invoices\images\download.jpg"
    
    print("="*60)
    print("TESTING SAMPLE INVOICE")
    print("="*60)
    print(f"Testing file: {sample_invoice}")
    print(f"File exists: {os.path.exists(sample_invoice)}")
    
    if not os.path.exists(sample_invoice):
        print("❌ Sample invoice file not found!")
        return
    
    try:
        # Test analysis
        print("\n🔄 Starting analysis...")
        result = analyze_invoice(sample_invoice)
        
        print(f"\n📊 Analysis Result:")
        print(f"Length: {len(str(result))}")
        print(f"Success: {not result.startswith('Error')}")
        print(f"Preview: {str(result)[:300]}...")
        
        if result and not result.startswith("Error"):
            print("\n💾 Testing save...")
            saved = save_invoice_to_json(result)
            print(f"Saved successfully: {saved}")
        else:
            print("\n❌ Analysis failed, not testing save")
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_sample_invoice()