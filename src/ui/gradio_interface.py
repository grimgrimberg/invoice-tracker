import os
import json
import pandas as pd
import gradio as gr
import plotly.express as px
import plotly.graph_objects as go
from api.invoice_analyzer import analyze_invoice as analyzer
from database.json_storage import save_invoice_to_json
from database.chroma_client import InvoiceChromaDB

# Initialize services
print("Initializing services...")
chroma_db = InvoiceChromaDB()

# Try to import RAG service, but handle if it fails
try:
    from services.rag_service import InvoiceRAGService
    rag_service = InvoiceRAGService()
    RAG_AVAILABLE = True
    print("RAG service initialized successfully")
except Exception as e:
    print(f"RAG service not available: {e}")
    rag_service = None
    RAG_AVAILABLE = False

print(f"Gradio version: {gr.__version__}")
print("Services initialized successfully")

def load_invoices():
    """Load invoices from JSON file with detailed debugging"""
    invoice_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'invoices.json')
    print(f"DEBUG: Looking for invoice file at: {invoice_file}")
    print(f"DEBUG: File exists: {os.path.exists(invoice_file)}")
    
    if os.path.exists(invoice_file):
        try:
            with open(invoice_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            invoices = data.get('invoices', [])
            print(f"DEBUG: Successfully loaded {len(invoices)} invoices")
            
            # Print first invoice as sample
            if invoices:
                print(f"DEBUG: First invoice vendor: {invoices[0].get('vendor', 'Unknown')}")
                print(f"DEBUG: First invoice total: {invoices[0].get('total_amount', 'Unknown')}")
            
            return invoices
        except Exception as e:
            print(f"DEBUG: Error loading invoices: {e}")
            return []
    else:
        print("DEBUG: Invoice file not found")
        return []

def analyze_invoice(file):
    """Analyze uploaded invoice with enhanced feedback and duplicate detection"""
    if not file:
        return "❌ No file uploaded. Please select a file first."
    
    print(f"\n{'='*60}")
    print("STARTING INVOICE ANALYSIS")
    print('='*60)
    print(f"Processing file: {file.name}")
    
    try:
        # Analyze the invoice
        result = analyzer(file.name)
        print(f"Analysis result length: {len(str(result))}")
        print(f"Analysis result preview: {str(result)[:200]}...")
        
        # Save if analysis was successful
        if result and not result.startswith("Error"):
            print("✅ Analysis successful, attempting to save...")
            
            # Try to save to JSON (with duplicate checking)
            json_saved = save_invoice_to_json(result)
            
            # Try to save to Chroma DB
            chroma_saved = True
            try:
                chroma_db.add_invoice(result)
            except Exception as e:
                print(f"⚠️ Chroma DB save failed: {e}")
                chroma_saved = False
            
            success_msg = "\n\n📊 **Save Results:**"
            if json_saved:
                success_msg += "\n✅ New invoice saved to JSON successfully"
            else:
                success_msg += "\n🔄 Invoice already exists (duplicate detected) - not saved"
            
            if chroma_saved:
                success_msg += "\n✅ Saved to Chroma DB successfully"
            else:
                success_msg += "\n❌ Failed to save to Chroma DB"
            
            if json_saved:
                # Add refresh instruction only if it was actually saved
                success_msg += "\n\n🔄 **Go to Dashboard tab and click 'Refresh Data' to see your new invoice!**"
            else:
                success_msg += "\n\n📋 **This invoice was already processed before.**"
            
            result += success_msg
        else:
            result += "\n\n❌ Analysis failed - invoice not saved"
        
        print('='*60)
        return result
        
    except Exception as e:
        error_msg = f"❌ **Error during analysis:** {str(e)}"
        print(f"ERROR: {error_msg}")
        return error_msg

def cleanup_duplicates():
    """Clean up existing duplicates in the database"""
    try:
        from utils.cleanup_duplicates import clean_duplicates
        unique_count = clean_duplicates()
        return f"✅ Cleanup complete! Now have {unique_count} unique invoices."
    except Exception as e:
        return f"❌ Error during cleanup: {str(e)}"

def get_dashboard_data():
    """Get dashboard statistics and data with detailed debugging"""
    print("DEBUG: Starting get_dashboard_data()")
    invoices = load_invoices()
    print(f"DEBUG: get_dashboard_data loaded {len(invoices)} invoices")
    
    if not invoices:
        print("DEBUG: No invoices found, returning empty state")
        empty_df = pd.DataFrame({
            'Date': ['No invoices found'],
            'Vendor': ['Upload invoices first'],
            'Invoice #': [''],
            'Category': [''],
            'Total Amount': [''],
            'Items Preview': ['']
        })
        return "📊 **No invoices found**\n\nUpload some invoices to see statistics here!", empty_df, "No data available"
    
    # Calculate statistics
    total_invoices = len(invoices)
    total_amount = 0
    
    # Calculate total with proper error handling
    for invoice in invoices:
        try:
            amount = float(invoice.get('total_amount', 0))
            total_amount += amount
        except (ValueError, TypeError):
            print(f"DEBUG: Invalid total_amount in invoice: {invoice.get('total_amount')}")
            continue
    
    print(f"DEBUG: Calculated total_amount: ${total_amount:.2f}")
    
    # Category breakdown
    categories = {}
    vendors = {}
    
    for invoice in invoices:
        category = invoice.get('category', 'Unknown').title()  # Normalize case
        vendor = invoice.get('vendor', 'Unknown')
        try:
            amount = float(invoice.get('total_amount', 0))
        except (ValueError, TypeError):
            amount = 0
        
        categories[category] = categories.get(category, 0) + amount
        vendors[vendor] = vendors.get(vendor, 0) + amount
    
    print(f"DEBUG: Categories found: {list(categories.keys())}")
    print(f"DEBUG: Vendors found: {list(vendors.keys())[:5]}")  # First 5
    
    # Create summary text
    avg_amount = total_amount / total_invoices if total_invoices > 0 else 0
    summary = f"""
📊 **Invoice Summary**

**Total Invoices:** {total_invoices}
**Total Amount:** ${total_amount:.2f}
**Average per Invoice:** ${avg_amount:.2f}

**Top Categories:**
"""
    
    for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]:
        percentage = (amt / total_amount * 100) if total_amount > 0 else 0
        summary += f"\n• {cat}: ${amt:.2f} ({percentage:.1f}%)"
    
    summary += "\n\n**Top Vendors:**"
    for vendor, amt in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:5]:
        summary += f"\n• {vendor}: ${amt:.2f}"
    
    # Create DataFrame for table
    df_data = []
    for i, invoice in enumerate(invoices):
        print(f"DEBUG: Processing invoice {i+1}: {invoice.get('vendor', 'Unknown')}")
        
        # Get first few items as preview
        items = invoice.get('items', [])
        items_preview = ""
        if items:
            preview_items = []
            for item in items[:3]:  # Show up to 3 items
                desc = item.get('description', 'N/A')
                if len(desc) > 40:
                    desc = desc[:40] + '...'
                preview_items.append(desc)
            items_preview = ", ".join(preview_items)
            if len(items) > 3:
                items_preview += f" (+{len(items)-3} more)"
        else:
            items_preview = "No items"
        
        df_data.append({
            'Date': invoice.get('date', 'N/A'),
            'Vendor': invoice.get('vendor', 'Unknown'),
            'Invoice #': invoice.get('invoice_number', 'N/A'),
            'Category': invoice.get('category', 'N/A'),
            'Total Amount': f"${invoice.get('total_amount', 'N/A')}",
            'Items Preview': items_preview
        })
    
    df = pd.DataFrame(df_data)
    print(f"DEBUG: Created DataFrame with {len(df)} rows")
    
    return summary, df, f"Loaded {len(df)} invoices successfully! 🎉"

def create_category_pie_chart():
    """Create an interactive pie chart for spending by category"""
    print("DEBUG: Creating category pie chart")
    invoices = load_invoices()
    
    if not invoices:
        print("DEBUG: No invoices for pie chart")
        fig = go.Figure()
        fig.add_annotation(
            text="No data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, xanchor='center', yanchor='middle',
            showarrow=False, font=dict(size=20)
        )
        fig.update_layout(title="Spending by Category")
        return fig
    
    # Calculate category totals
    categories = {}
    for invoice in invoices:
        category = invoice.get('category', 'Unknown').title()  # Normalize case
        try:
            amount = float(invoice.get('total_amount', 0))
        except (ValueError, TypeError):
            amount = 0
        categories[category] = categories.get(category, 0) + amount
    
    print(f"DEBUG: Pie chart categories: {categories}")
    
    if not categories or all(v == 0 for v in categories.values()):
        fig = go.Figure()
        fig.add_annotation(
            text="No valid spending data",
            xref="paper", yref="paper",
            x=0.5, y=0.5, xanchor='center', yanchor='middle',
            showarrow=False, font=dict(size=20)
        )
        fig.update_layout(title="Spending by Category")
        return fig
    
    # Create pie chart
    fig = px.pie(
        values=list(categories.values()),
        names=list(categories.keys()),
        title="💰 Spending by Category",
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    # Update layout for better appearance
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>Amount: $%{value:.2f}<br>Percentage: %{percent}<extra></extra>'
    )
    
    fig.update_layout(
        title_font_size=20,
        title_x=0.5,
        showlegend=True,
        height=500
    )
    
    return fig

def create_vendor_bar_chart():
    """Create a bar chart for top vendors"""
    print("DEBUG: Creating vendor bar chart")
    invoices = load_invoices()
    
    if not invoices:
        fig = go.Figure()
        fig.add_annotation(
            text="No data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, xanchor='center', yanchor='middle',
            showarrow=False, font=dict(size=20)
        )
        fig.update_layout(title="Top Vendors")
        return fig
    
    # Calculate vendor totals
    vendors = {}
    for invoice in invoices:
        vendor = invoice.get('vendor', 'Unknown')
        try:
            amount = float(invoice.get('total_amount', 0))
        except (ValueError, TypeError):
            amount = 0
        vendors[vendor] = vendors.get(vendor, 0) + amount
    
    # Get top 10 vendors
    top_vendors = sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:10]
    print(f"DEBUG: Top vendors: {top_vendors}")
    
    if not top_vendors:
        fig = go.Figure()
        fig.add_annotation(
            text="No vendor data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, xanchor='center', yanchor='middle',
            showarrow=False, font=dict(size=20)
        )
        fig.update_layout(title="Top Vendors")
        return fig
    
    # Create bar chart
    fig = px.bar(
        x=[vendor[1] for vendor in top_vendors],
        y=[vendor[0] for vendor in top_vendors],
        orientation='h',
        title="🏪 Top 10 Vendors by Spending",
        labels={'x': 'Amount ($)', 'y': 'Vendor'},
        color=[vendor[1] for vendor in top_vendors],
        color_continuous_scale='viridis'
    )
    
    fig.update_traces(
        hovertemplate='<b>%{y}</b><br>Amount: $%{x:.2f}<extra></extra>'
    )
    
    fig.update_layout(
        title_font_size=20,
        title_x=0.5,
        yaxis={'categoryorder': 'total ascending'},
        height=500
    )
    
    return fig

def refresh_dashboard():
    """Refresh dashboard data with detailed logging"""
    print("\n🔄 REFRESHING DASHBOARD DATA...")
    print("="*50)
    
    try:
        summary, df, status = get_dashboard_data()
        pie_chart = create_category_pie_chart()
        bar_chart = create_vendor_bar_chart()
        
        print(f"✅ Dashboard refresh completed:")
        print(f"   - Summary length: {len(summary)}")
        print(f"   - DataFrame shape: {df.shape}")
        print(f"   - Status: {status}")
        print("="*50)
        
        return summary, df, status, pie_chart, bar_chart
        
    except Exception as e:
        print(f"❌ Error refreshing dashboard: {e}")
        import traceback
        traceback.print_exc()
        
        error_summary = f"❌ **Error loading data:** {str(e)}"
        error_df = pd.DataFrame({'Error': ['Failed to load data']})
        error_status = f"Error: {str(e)}"
        
        # Return empty charts
        empty_fig = go.Figure()
        empty_fig.add_annotation(text="Error loading data", x=0.5, y=0.5, showarrow=False)
        
        return error_summary, error_df, error_status, empty_fig, empty_fig

def search_invoices(search_term):
    """Search invoices based on search term"""
    print(f"DEBUG: Searching for: '{search_term}'")
    
    if not search_term or not search_term.strip():
        print("DEBUG: Empty search, returning all invoices")
        return get_dashboard_data()[1]  # Return all invoices
    
    invoices = load_invoices()
    if not invoices:
        return pd.DataFrame({
            'Date': ['No data'],
            'Vendor': ['No data'],
            'Invoice #': ['No data'],
            'Category': ['No data'],
            'Total Amount': ['No data'],
            'Items Preview': ['No data']
        })
    
    filtered_invoices = []
    search_term = search_term.lower()
    
    for invoice in invoices:
        # Search in vendor, category, items
        if (search_term in invoice.get('vendor', '').lower() or
            search_term in invoice.get('category', '').lower() or
            search_term in invoice.get('invoice_number', '').lower() or
            any(search_term in item.get('description', '').lower() for item in invoice.get('items', []))):
            
            items = invoice.get('items', [])
            items_preview = ""
            if items:
                preview_items = []
                for item in items[:3]:
                    desc = item.get('description', 'N/A')
                    if len(desc) > 40:
                        desc = desc[:40] + '...'
                    preview_items.append(desc)
                items_preview = ", ".join(preview_items)
                if len(items) > 3:
                    items_preview += f" (+{len(items)-3} more)"
            else:
                items_preview = "No items"
            
            filtered_invoices.append({
                'Date': invoice.get('date', 'N/A'),
                'Vendor': invoice.get('vendor', 'Unknown'),
                'Invoice #': invoice.get('invoice_number', 'N/A'),
                'Category': invoice.get('category', 'N/A'),
                'Total Amount': f"${invoice.get('total_amount', 'N/A')}",
                'Items Preview': items_preview
            })
    
    print(f"DEBUG: Found {len(filtered_invoices)} matching invoices")
    
    if not filtered_invoices:
        return pd.DataFrame({
            'Date': ['No results found'],
            'Vendor': [f'No invoices match "{search_term}"'],
            'Invoice #': [''],
            'Category': [''],
            'Total Amount': [''],
            'Items Preview': ['']
        })
    
    return pd.DataFrame(filtered_invoices)

def ask_ai_question(question):
    """Ask AI about invoices using RAG or simple analysis with enhanced debugging"""
    if not question.strip():
        return "Please enter a question about your invoices."
    
    print(f"🤖 AI Question received: '{question}'")
    print(f"🔍 RAG Available: {RAG_AVAILABLE}")
    
    # If RAG service is available, use it
    if RAG_AVAILABLE and rag_service:
        try:
            print("🚀 Using RAG service...")
            answer = rag_service.query(question)
            print(f"✅ RAG response length: {len(answer)}")
            return f"🤖 **AI Answer (RAG):**\n\n{answer}"
        except Exception as e:
            print(f"❌ RAG Error: {e}")
            error_msg = f"❌ **RAG Error:** {str(e)}\n\nFalling back to simple analysis..."
            return error_msg + "\n\n" + simple_question_analysis(question)
    else:
        print("⚠️ Using simple analysis (RAG not available)")
        return f"🤖 **AI Answer (Simple):**\n\n{simple_question_analysis(question)}"

def simple_question_analysis(question):
    """Simple analysis for when RAG is not available"""
    question_lower = question.lower()
    invoices = load_invoices()
    
    if not invoices:
        return "📊 **No invoice data available**\n\nPlease upload some invoices first!"
    
    # Calculate basic statistics
    total_amount = sum(float(inv.get('total_amount', 0)) for inv in invoices)
    total_invoices = len(invoices)
    avg_amount = total_amount / total_invoices if total_invoices > 0 else 0
    
    # Category analysis
    categories = {}
    vendors = {}
    
    for invoice in invoices:
        category = invoice.get('category', 'Unknown')
        vendor = invoice.get('vendor', 'Unknown')
        amount = float(invoice.get('total_amount', 0))
        
        categories[category] = categories.get(category, 0) + amount
        vendors[vendor] = vendors.get(vendor, 0) + amount
    
    # Answer based on question type
    if any(word in question_lower for word in ['total', 'spend', 'spent', 'amount']):
        return f"""💰 **Total Spending Analysis:**

• **Total Amount:** ${total_amount:.2f}
• **Number of Invoices:** {total_invoices}
• **Average per Invoice:** ${avg_amount:.2f}

**Top Categories:**
{chr(10).join([f"• {cat}: ${amt:.2f} ({(amt/total_amount*100):.1f}%)" for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]])}"""
    
    elif any(word in question_lower for word in ['category', 'categories']):
        return f"""📊 **Category Breakdown:**

{chr(10).join([f"• **{cat}:** ${amt:.2f} ({(amt/total_amount*100):.1f}%)" for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True)])}

**Total Categories:** {len(categories)}"""
    
    elif any(word in question_lower for word in ['vendor', 'store', 'shop', 'company']):
        return f"""🏪 **Vendor Analysis:**

**Top Vendors by Spending:**
{chr(10).join([f"• **{vendor}:** ${amt:.2f}" for vendor, amt in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:10]])}

**Total Vendors:** {len(vendors)}"""
    
    elif any(word in question_lower for word in ['grocery', 'groceries']):
        grocery_total = categories.get('Grocery', 0) + categories.get('grocery', 0)
        grocery_percentage = (grocery_total / total_amount * 100) if total_amount > 0 else 0
        return f"""🛒 **Grocery Spending:**

• **Total on Groceries:** ${grocery_total:.2f}
• **Percentage of Total Spending:** {grocery_percentage:.1f}%
• **Average per Grocery Invoice:** ${grocery_total / len([inv for inv in invoices if inv.get('category', '').lower() in ['grocery', 'groceries']]) if any(inv.get('category', '').lower() in ['grocery', 'groceries'] for inv in invoices) else 0:.2f}"""
    
    else:
        return f"""🤖 **General Invoice Summary:**

• **Total Invoices:** {total_invoices}
• **Total Spending:** ${total_amount:.2f}
• **Average Invoice:** ${avg_amount:.2f}

**Top 3 Categories:**
{chr(10).join([f"• {cat}: ${amt:.2f}" for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:3]])}

**Top 3 Vendors:**
{chr(10).join([f"• {vendor}: ${amt:.2f}" for vendor, amt in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:3]])}

*Try asking more specific questions like:*
- "How much did I spend in total?"
- "Show me spending by category"
- "Which vendors do I shop at most?"
- "How much did I spend on groceries?"
"""

def create_gradio_interface():
    """Create comprehensive Gradio interface with multiple tabs - Gradio 5.x Compatible"""
    
    with gr.Blocks(title="Invoice Tracker", theme=gr.themes.Soft()) as iface:
        gr.Markdown("# 🧾 Invoice Tracker")
        gr.Markdown("Upload, analyze, and explore your invoice data with interactive visualizations")
        
        with gr.Tabs():
            # Tab 1: Upload Invoice
            with gr.TabItem("📤 Upload Invoice"):
                gr.Markdown("### Upload and Analyze Invoice")
                gr.Markdown("*Duplicate invoices are automatically detected and prevented*")
                
                with gr.Row():
                    file_input = gr.File(
                        label="Upload Invoice (PDF or Image)", 
                        file_types=[".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"]
                    )
                    
                with gr.Row():
                    analyze_btn = gr.Button("Analyze Invoice", variant="primary", size="lg")
                    
                with gr.Row():
                    result_output = gr.Textbox(
                        label="Analysis Results", 
                        lines=15,
                        max_lines=20,
                        placeholder="Upload an invoice and click 'Analyze Invoice' to see results here..."
                    )
                
                analyze_btn.click(
                    fn=analyze_invoice,
                    inputs=[file_input],
                    outputs=[result_output]
                )
            
            # Tab 2: Dashboard
            with gr.TabItem("📊 Dashboard"):
                gr.Markdown("### Invoice Dashboard & Statistics")
                
                with gr.Row():
                    refresh_btn = gr.Button("🔄 Refresh Data", variant="primary", size="lg")
                    cleanup_btn = gr.Button("🧹 Remove Duplicates", variant="secondary")
                
                with gr.Row():
                    cleanup_output = gr.Textbox(
                        label="Cleanup Status", 
                        lines=1, 
                        value="Click 'Remove Duplicates' to clean existing data"
                    )
                
                with gr.Row():
                    with gr.Column(scale=2):
                        summary_output = gr.Markdown(value="🔄 Click 'Refresh Data' to load invoice statistics")
                    with gr.Column(scale=1):
                        status_output = gr.Textbox(label="Status", value="Ready to load data", lines=1)
                
                # Charts Row
                with gr.Row():
                    with gr.Column():
                        category_pie = gr.Plot(label="Spending by Category")
                    with gr.Column():
                        vendor_bar = gr.Plot(label="Top Vendors")
                
                with gr.Row():
                    search_input = gr.Textbox(
                        placeholder="Search invoices by vendor, category, items...",
                        label="🔍 Search Invoices"
                    )
                
                with gr.Row():
                    # Gradio 5.x compatible Dataframe - minimal parameters only
                    invoice_table = gr.Dataframe(
                        label="📋 Invoice Data",
                        interactive=False,
                        wrap=True,
                        value=pd.DataFrame({
                            'Date': ['Click "Refresh Data" button above'],
                            'Vendor': ['to load your invoices'],
                            'Invoice #': [''],
                            'Category': [''],
                            'Total Amount': [''],
                            'Items Preview': ['']
                        })
                    )
                
                # Event handlers
                refresh_btn.click(
                    fn=refresh_dashboard,
                    outputs=[summary_output, invoice_table, status_output, category_pie, vendor_bar]
                )
                
                search_input.change(
                    fn=search_invoices,
                    inputs=[search_input],
                    outputs=[invoice_table]
                )
                
                # Add cleanup button handler
                cleanup_btn.click(
                    fn=cleanup_duplicates,
                    outputs=[cleanup_output]
                )
            
            # Tab 3: AI Insights
            with gr.TabItem("🤖 AI Insights"):
                if RAG_AVAILABLE:
                    gr.Markdown("### Ask AI About Your Spending (Advanced RAG)")
                    gr.Markdown("✅ **Advanced AI with RAG is available** - Ask complex questions about your invoices!")
                else:
                    gr.Markdown("### Ask AI About Your Spending (Simple Analysis)")
                    gr.Markdown("⚠️ **Advanced RAG not available** - Using simple rule-based analysis.")
                
                with gr.Row():
                    question_input = gr.Textbox(
                        placeholder="e.g., 'How much did I spend on groceries?' or 'What's my biggest expense category?'",
                        label="Your Question",
                        lines=2
                    )
                
                with gr.Row():
                    ask_btn = gr.Button("Ask AI", variant="primary")
                    clear_btn = gr.Button("Clear", variant="secondary")
                
                with gr.Row():
                    ai_response = gr.Markdown()
                
                # Example questions
                with gr.Row():
                    gr.Markdown("**Example questions:**")
                with gr.Row():
                    example1 = gr.Button("💰 What's my total spending?", size="sm")
                    example2 = gr.Button("📈 Show spending by category", size="sm")
                    example3 = gr.Button("🏪 Which vendor do I shop at most?", size="sm")
                
                # Event handlers
                ask_btn.click(
                    fn=ask_ai_question,
                    inputs=[question_input],
                    outputs=[ai_response]
                )
                
                clear_btn.click(
                    lambda: ("", ""),
                    outputs=[question_input, ai_response]
                )
                
                # Example question handlers
                example1.click(
                    lambda: "What's my total spending?",
                    outputs=[question_input]
                )
                
                example2.click(
                    lambda: "Show me my spending by category",
                    outputs=[question_input]
                )
                
                example3.click(
                    lambda: "Which vendor do I shop at most?",
                    outputs=[question_input]
                )
    
    return iface

if __name__ == "__main__":
    os.chdir(r"C:\Users\yuval\AI_DEV-Institue\30.7.25\invoice-tracker\src")
    interface = create_gradio_interface()
    interface.launch(share=False, server_name="0.0.0.0", server_port=7860)