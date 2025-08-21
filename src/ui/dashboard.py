from flask import Flask, render_template, jsonify, request
import json
import os
from database.chroma_client import InvoiceChromaDB
from datetime import datetime
from services.rag_service import InvoiceRAGService

app = Flask(__name__)
chroma_db = InvoiceChromaDB()
rag_service = InvoiceRAGService()

def load_invoices():
    invoice_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'invoices.json')
    if os.path.exists(invoice_file):
        with open(invoice_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"invoices": []}

@app.route('/')
def dashboard():
    invoices = load_invoices()
    total_invoices = len(invoices.get('invoices', []))
    
    # Calculate statistics
    total_amount = sum(float(inv.get('total_amount', 0)) for inv in invoices.get('invoices', []))
    categories = {}
    vendors = {}
    
    for invoice in invoices.get('invoices', []):
        category = invoice.get('category', 'Unknown')
        vendor = invoice.get('vendor', 'Unknown')
        amount = float(invoice.get('total_amount', 0))
        
        categories[category] = categories.get(category, 0) + amount
        vendors[vendor] = vendors.get(vendor, 0) + amount
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Invoice Dashboard</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
            .header {{ background-color: #2c3e50; color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }}
            .stats {{ display: flex; gap: 20px; margin-bottom: 20px; }}
            .stat-card {{ background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); flex: 1; }}
            .invoice-table {{ background: white; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); overflow: hidden; }}
            table {{ width: 100%; border-collapse: collapse; }}
            th {{ background-color: #34495e; color: white; padding: 15px; text-align: left; }}
            td {{ padding: 12px 15px; border-bottom: 1px solid #eee; }}
            tr:hover {{ background-color: #f8f9fa; }}
            .search-box {{ margin: 20px 0; }}
            .search-box input {{ padding: 10px; width: 300px; border: 1px solid #ddd; border-radius: 5px; }}
            .search-box button {{ padding: 10px 20px; background-color: #3498db; color: white; border: none; border-radius: 5px; cursor: pointer; }}
            .rag-section {{ background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🧾 Invoice Dashboard</h1>
            <p>Total Invoices: {total_invoices} | Total Amount: ${total_amount:.2f}</p>
        </div>
        
        <div class="stats">
            <div class="stat-card">
                <h3>📊 By Category</h3>
                {''.join([f'<p><strong>{cat}:</strong> ${amt:.2f}</p>' for cat, amt in categories.items()])}
            </div>
            <div class="stat-card">
                <h3>🏪 By Vendor</h3>
                {''.join([f'<p><strong>{vendor}:</strong> ${amt:.2f}</p>' for vendor, amt in list(vendors.items())[:5]])}
            </div>
        </div>
        
        <div class="rag-section">
            <h3>🤖 Ask Questions About Your Invoices</h3>
            <div class="search-box">
                <input type="text" id="ragQuery" placeholder="Ask about your spending habits, categories, vendors..." />
                <button onclick="askRAG()">Ask AI</button>
            </div>
            <div id="ragResult" style="margin-top: 15px; padding: 15px; background-color: #f8f9fa; border-radius: 5px; display: none;"></div>
        </div>
        
        <div class="search-box">
            <input type="text" id="searchInput" placeholder="Search invoices..." onkeyup="searchInvoices()" />
        </div>
        
        <div class="invoice-table">
            <table id="invoiceTable">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Vendor</th>
                        <th>Invoice #</th>
                        <th>Category</th>
                        <th>Total Amount</th>
                        <th>Items</th>
                    </tr>
                </thead>
                <tbody>
                    {format_invoices_table(invoices.get('invoices', []))}
                </tbody>
            </table>
        </div>
        
        <script>
            function searchInvoices() {{
                const input = document.getElementById('searchInput');
                const filter = input.value.toUpperCase();
                const table = document.getElementById('invoiceTable');
                const tr = table.getElementsByTagName('tr');
                
                for (let i = 1; i < tr.length; i++) {{
                    const row = tr[i];
                    const cells = row.getElementsByTagName('td');
                    let found = false;
                    
                    for (let j = 0; j < cells.length; j++) {{
                        if (cells[j].innerHTML.toUpperCase().indexOf(filter) > -1) {{
                            found = true;
                            break;
                        }}
                    }}
                    
                    row.style.display = found ? '' : 'none';
                }}
            }}
            
            async function askRAG() {{
                const query = document.getElementById('ragQuery').value;
                const resultDiv = document.getElementById('ragResult');
                
                if (!query.trim()) {{
                    alert('Please enter a question');
                    return;
                }}
                
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = '🤔 Thinking...';
                
                try {{
                    const response = await fetch(`/api/rag/${{encodeURIComponent(query)}}`);
                    const data = await response.json();
                    resultDiv.innerHTML = `<strong>AI Answer:</strong><br>${{data.answer}}`;
                }} catch (error) {{
                    resultDiv.innerHTML = `<strong>Error:</strong> ${{error.message}}`;
                }}
            }}
        </script>
    </body>
    </html>
    """

@app.route('/api/invoices')
def api_invoices():
    return jsonify(load_invoices())

@app.route('/api/search/<query>')
def search_invoices(query):
    results = chroma_db.search_invoices(query)
    return jsonify(results)

@app.route('/api/rag/<query>')
def rag_query(query):
    """
    RAG endpoint for answering questions about invoices using LLM
    """
    try:
        answer = rag_service.query(query)
        return jsonify({
            "answer": answer,
            "query": query
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def create_rag_context(search_results, all_invoices, query):
    """
    Create context for RAG from search results and invoice data
    """
    context = f"User question: {query}\n\n"
    
    # Add statistics
    invoices = all_invoices.get('invoices', [])
    total_invoices = len(invoices)
    total_amount = sum(float(inv.get('total_amount', 0)) for inv in invoices)
    
    # Category breakdown
    categories = {}
    vendors = {}
    monthly_spending = {}
    
    for invoice in invoices:
        category = invoice.get('category', 'Unknown')
        vendor = invoice.get('vendor', 'Unknown')
        amount = float(invoice.get('total_amount', 0))
        date = invoice.get('date', '')
        
        categories[category] = categories.get(category, 0) + amount
        vendors[vendor] = vendors.get(vendor, 0) + amount
        
        # Extract month/year for spending trends
        try:
            if '/' in date:
                month_year = '/'.join(date.split('/')[-2:])  # Get MM/YYYY
                monthly_spending[month_year] = monthly_spending.get(month_year, 0) + amount
        except:
            pass
    
    context += f"INVOICE DATABASE SUMMARY:\n"
    context += f"Total invoices: {total_invoices}\n"
    context += f"Total spending: ${total_amount:.2f}\n\n"
    
    context += f"SPENDING BY CATEGORY:\n"
    for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        context += f"- {cat}: ${amt:.2f}\n"
    
    context += f"\nTOP VENDORS:\n"
    for vendor, amt in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:5]:
        context += f"- {vendor}: ${amt:.2f}\n"
    
    # Add relevant search results
    if search_results.get('documents'):
        context += f"\nRELEVANT INVOICES:\n"
        for i, doc in enumerate(search_results['documents'][0][:3]):
            context += f"Invoice {i+1}: {doc}\n"
    
    return context

def generate_rag_answer(context, query):
    """
    Generate answer using the context (simplified version)
    For production, you'd use an LLM here
    """
    # Simple rule-based responses for common queries
    query_lower = query.lower()
    
    if 'total' in query_lower and ('spend' in query_lower or 'amount' in query_lower):
        lines = context.split('\n')
        for line in lines:
            if 'Total spending:' in line:
                return f"Based on your invoice data, your {line.split(':', 1)[1].strip()}."
    
    elif 'category' in query_lower or 'categories' in query_lower:
        lines = context.split('\n')
        in_category_section = False
        categories = []
        for line in lines:
            if 'SPENDING BY CATEGORY:' in line:
                in_category_section = True
                continue
            elif in_category_section and line.startswith('- '):
                categories.append(line[2:])
            elif in_category_section and not line.startswith('- '):
                break
        
        if categories:
            return f"Your spending by category:\n" + "\n".join(categories[:5])
    
    elif 'vendor' in query_lower or 'store' in query_lower or 'shop' in query_lower:
        lines = context.split('\n')
        in_vendor_section = False
        vendors = []
        for line in lines:
            if 'TOP VENDORS:' in line:
                in_vendor_section = True
                continue
            elif in_vendor_section and line.startswith('- '):
                vendors.append(line[2:])
            elif in_vendor_section and not line.startswith('- '):
                break
        
        if vendors:
            return f"Your top vendors by spending:\n" + "\n".join(vendors)
    
    # Default response
    return f"I found information related to your query. Here's a summary of your invoice data:\n\n{context[:500]}..."

def format_invoices_table(invoices):
    html = ""
    for invoice in invoices:
        items_preview = ", ".join([item.get('description', 'N/A')[:30] + ('...' if len(item.get('description', '')) > 30 else '') 
                                 for item in invoice.get('items', [])[:3]])
        if len(invoice.get('items', [])) > 3:
            items_preview += f" (+{len(invoice.get('items', [])) - 3} more)"
        
        html += f"""
        <tr>
            <td>{invoice.get('date', 'N/A')}</td>
            <td>{invoice.get('vendor', 'Unknown')}</td>
            <td>{invoice.get('invoice_number', 'N/A')}</td>
            <td><span style="background-color: #3498db; color: white; padding: 4px 8px; border-radius: 4px; font-size: 12px;">{invoice.get('category', 'N/A')}</span></td>
            <td><strong>${invoice.get('total_amount', 'N/A')}</strong></td>
            <td>{items_preview}</td>
        </tr>
        """
    return html

if __name__ == '__main__':
    print("Starting Invoice Dashboard...")
    print("Open your browser and go to: http://localhost:5000")
    app.run(debug=True, port=5000)