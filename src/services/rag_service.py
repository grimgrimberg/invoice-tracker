import os
import json
import sys
from typing import List, Dict, Any
from dotenv import load_dotenv

# Add the src directory to Python path for proper imports
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.append(src_dir)

# Load environment variables from the CORRECT path (src folder)
env_path = os.path.join(src_dir, '.env')
print(f"🔍 RAG: Loading .env from: {env_path}")
load_dotenv(env_path)

class InvoiceRAGService:
    def __init__(self):
        """Initialize RAG service with enhanced error handling"""
        try:
            # Get API key from environment variable - FIXED: correct variable name
            self.api_key = os.getenv('GOOGLE_API_KEY')  # Changed from GOOGLE_API_KEY
            
            print(f"📁 RAG: Looking for .env at: {env_path}")
            print(f"📁 RAG: .env file exists: {os.path.exists(env_path)}")
            print(f"🔑 RAG: API key found: {'Yes' if self.api_key else 'No'}")
            print(f"🔑 RAG: API key length: {len(self.api_key) if self.api_key else 0}")
            
            if not self.api_key:
                print("❌ GEMINI_API_KEY not found in .env file")
                print(f"📁 Expected .env location: {env_path}")
                print("💡 Make sure your .env file contains: GEMINI_API_KEY=your_actual_key")
                raise ValueError("GEMINI_API_KEY not found in environment variables")
            
            # Try to import and configure Google AI
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                
                # Use working model with fallback
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                print("✅ RAG: Google AI configured successfully with gemini-1.5-flash")
            except ImportError:
                print("❌ RAG: google-generativeai package not installed")
                print("💡 Install with: pip install google-generativeai")
                raise ValueError("google-generativeai package not available")
            
            # FIXED: Initialize ChromaDB connection with correct import
            try:
                from services.chroma_db import InvoiceChromaDB
                self.chroma_db = InvoiceChromaDB()
                print("✅ RAG: ChromaDB connection established")
            except ImportError:
                # If that doesn't work, try direct ChromaDB access
                print("⚠️ RAG: ChromaDB service not found, using direct ChromaDB access")
                self.chroma_db = self._init_direct_chroma()
                print("✅ RAG: Direct ChromaDB connection established")
            except Exception as e:
                print(f"❌ RAG: Failed to connect to ChromaDB: {e}")
                raise e
            
            print("✅ RAG Service initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing RAG service: {e}")
            raise e
    
    def _init_direct_chroma(self):
        """Initialize ChromaDB directly if service import fails"""
        try:
            import chromadb
            
            # Path to your ChromaDB data
            chroma_path = os.path.join(os.path.dirname(src_dir), 'data', 'chroma_db')
            print(f"📂 RAG: Direct ChromaDB path: {chroma_path}")
            
            # Initialize ChromaDB client
            client = chromadb.PersistentClient(path=chroma_path)
            
            # Get the invoices collection
            collection = client.get_collection("invoices")
            print(f"✅ RAG: Direct ChromaDB collection loaded")
            
            return DirectChromaDBWrapper(collection)
            
        except Exception as e:
            print(f"❌ RAG: Direct ChromaDB initialization failed: {e}")
            raise e
    
    def load_invoice_data_from_db(self) -> List[Dict]:
        """Load invoice data from ChromaDB instead of JSON file"""
        try:
            print("📂 RAG: Loading invoice data from ChromaDB...")
            
            # Get all invoices from the database
            invoices = self.chroma_db.get_all_invoices()
            
            print(f"📊 RAG: Loaded {len(invoices)} invoices from ChromaDB")
            return invoices
                
        except Exception as e:
            print(f"❌ RAG: Error loading invoice data from ChromaDB: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def search_similar_invoices(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for similar invoices using vector similarity"""
        try:
            print(f"🔍 RAG: Searching for invoices similar to: '{query}'")
            
            # Use ChromaDB's similarity search
            similar_invoices = self.chroma_db.search_similar(query, n_results=n_results)
            
            print(f"📊 RAG: Found {len(similar_invoices)} similar invoices")
            return similar_invoices
            
        except Exception as e:
            print(f"❌ RAG: Error searching similar invoices: {e}")
            return []
    
    def create_enhanced_context(self, invoices: List[Dict], query: str) -> str:
        """Create enhanced context with both general stats and query-specific data"""
        if not invoices:
            return "No invoice data available."
        
        try:
            context_parts = []
            
            # Add overall statistics
            total_amount = sum(float(inv.get('total_amount', 0)) for inv in invoices)
            context_parts.append("=== INVOICE DATABASE OVERVIEW ===")
            context_parts.append(f"Total invoices in database: {len(invoices)}")
            context_parts.append(f"Total spending: ${total_amount:.2f}")
            if len(invoices) > 0:
                context_parts.append(f"Average per invoice: ${total_amount/len(invoices):.2f}")
            
            # Add category breakdown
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
                
                # Extract month-year for monthly analysis
                if date:
                    try:
                        month_key = date[:7]  # Assuming YYYY-MM format
                        monthly_spending[month_key] = monthly_spending.get(month_key, 0) + amount
                    except:
                        pass
            
            context_parts.append("\n=== SPENDING BY CATEGORY ===")
            for cat, amt in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]:
                percentage = (amt / total_amount) * 100 if total_amount > 0 else 0
                context_parts.append(f"- {cat}: ${amt:.2f} ({percentage:.1f}%)")
            
            context_parts.append("\n=== TOP VENDORS ===")
            for vendor, amt in sorted(vendors.items(), key=lambda x: x[1], reverse=True)[:10]:
                percentage = (amt / total_amount) * 100 if total_amount > 0 else 0
                context_parts.append(f"- {vendor}: ${amt:.2f} ({percentage:.1f}%)")
            
            context_parts.append("\n=== MONTHLY SPENDING TRENDS ===")
            for month, amt in sorted(monthly_spending.items(), reverse=True)[:6]:
                context_parts.append(f"- {month}: ${amt:.2f}")
            
            # Add query-specific similar invoices
            context_parts.append(f"\n=== INVOICES MOST RELEVANT TO QUERY: '{query}' ===")
            similar_invoices = self.search_similar_invoices(query, n_results=15)
            
            for i, invoice in enumerate(similar_invoices[:15]):
                context_parts.append(
                    f"{i+1}. {invoice.get('vendor', 'Unknown')} - "
                    f"${invoice.get('total_amount', 0)} on {invoice.get('date', 'Unknown')} "
                    f"({invoice.get('category', 'Unknown')}) "
                    f"[Invoice #{invoice.get('invoice_number', 'N/A')}]"
                )
            
            return "\n".join(context_parts)
            
        except Exception as e:
            print(f"❌ RAG: Error creating enhanced context: {e}")
            return "Error processing invoice data."
    
    def query(self, question: str) -> str:
        """Query the RAG system with Chain-of-Thought reasoning"""
        try:
            print(f"🤖 RAG Query: {question}")
            
            # Step 1: Load invoice data from ChromaDB
            invoices = self.load_invoice_data_from_db()
            
            if not invoices:
                return "❌ No invoice data available in the database. Please upload some invoices first!"
            
            # Step 2: Create enhanced context with query-specific search
            context = self.create_enhanced_context(invoices, question)
            print(f"📝 RAG: Enhanced context length: {len(context)} characters")
            
            # Step 3: Chain-of-Thought prompt with structured reasoning
            prompt = f"""
You are an expert financial analyst AI assistant analyzing personal spending data. 

Your task is to answer the user's question using a systematic Chain-of-Thought approach.

INVOICE DATA:
{context}

USER QUESTION: {question}

Please follow this Chain-of-Thought process:

1. UNDERSTANDING THE QUESTION:
   - What specific information is the user asking for?
   - What type of analysis is needed (spending patterns, comparisons, trends, etc.)?
   - What time period or categories are relevant?

2. DATA ANALYSIS APPROACH:
   - What data points from the invoices are most relevant?
   - What calculations or comparisons need to be made?
   - Are there any patterns or trends to identify?

3. CALCULATIONS & INSIGHTS:
   - Perform the necessary calculations step by step
   - Identify key insights and patterns
   - Note any significant findings or anomalies

4. FINAL ANSWER:
   - Provide a clear, direct answer to the user's question
   - Include specific numbers, percentages, and concrete insights
   - Add actionable recommendations if relevant
   - Mention any limitations or additional data that would be helpful

Please structure your response with clear headings for each step of your reasoning process.
"""
            
            # Step 4: Generate Chain-of-Thought response
            print("🔄 RAG: Generating Chain-of-Thought response...")
            response = self.model.generate_content(prompt)
            
            if response and hasattr(response, 'text') and response.text:
                print("✅ RAG: Chain-of-Thought response generated successfully")
                return response.text
            else:
                print("❌ RAG: Empty response from AI model")
                return "❌ No response generated from AI model"
                
        except Exception as e:
            print(f"❌ RAG: Error in Chain-of-Thought query: {e}")
            import traceback
            traceback.print_exc()
            
            # If it's a model error, try alternative models
            if "not found" in str(e).lower():
                return self._try_alternative_models(question, context if 'context' in locals() else "")
            
            return f"❌ Error processing your question: {str(e)}"
    
    def _try_alternative_models(self, question: str, context: str) -> str:
        """Try alternative model names if the primary fails"""
        alternative_models = [
            'gemini-1.5-pro',
            'gemini-1.0-pro',
            'models/gemini-1.5-flash',
            'models/gemini-1.5-pro'
        ]
        
        import google.generativeai as genai
        
        for model_name in alternative_models:
            try:
                print(f"🔄 RAG: Trying alternative model: {model_name}")
                model = genai.GenerativeModel(model_name)
                
                simple_prompt = f"""
Based on this invoice data, please answer the question: {question}

{context}

Provide a clear, helpful answer with specific numbers and insights.
"""
                
                response = model.generate_content(simple_prompt)
                
                if response and hasattr(response, 'text') and response.text:
                    print(f"✅ RAG: Success with model: {model_name}")
                    # Update the working model for future use
                    self.model = model
                    return f"**Using fallback model {model_name}:**\n\n{response.text}"
                    
            except Exception as e:
                print(f"⚠️ RAG: Model {model_name} failed: {e}")
                continue
        
        return "❌ All model alternatives failed. Please check your API key and internet connection."


class DirectChromaDBWrapper:
    """Wrapper for direct ChromaDB access when service import fails"""
    
    def __init__(self, collection):
        self.collection = collection
    
    def get_all_invoices(self) -> List[Dict]:
        """Get all invoices from the collection"""
        try:
            # Get all documents from the collection
            results = self.collection.get()
            
            invoices = []
            for i, doc_id in enumerate(results['ids']):
                metadata = results['metadatas'][i]
                invoices.append(metadata)
            
            print(f"📊 DirectChromaDB: Retrieved {len(invoices)} invoices")
            return invoices
            
        except Exception as e:
            print(f"❌ DirectChromaDB: Error getting all invoices: {e}")
            return []
    
    def search_similar(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for similar invoices using vector similarity"""
        try:
            # Query the collection for similar documents
            results = self.collection.query(
                query_texts=[query],
                n_results=min(n_results, 50)  # Limit to avoid too many results
            )
            
            similar_invoices = []
            if results['metadatas'] and len(results['metadatas']) > 0:
                for metadata in results['metadatas'][0]:  # First query result
                    similar_invoices.append(metadata)
            
            print(f"🔍 DirectChromaDB: Found {len(similar_invoices)} similar invoices for query: '{query}'")
            return similar_invoices
            
        except Exception as e:
            print(f"❌ DirectChromaDB: Error searching similar invoices: {e}")
            return []