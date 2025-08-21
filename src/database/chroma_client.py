import chromadb
import json
import os
from datetime import datetime
import shutil

class InvoiceChromaDB:
    def __init__(self):
        print("=" * 50)
        print("INITIALIZING CHROMA DB")
        print("=" * 50)
        
        # Get proper path to chroma db
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(current_dir))
        persist_directory = os.path.join(project_root, "data", "chroma_db")
        
        print(f"Current dir: {current_dir}")
        print(f"Project root: {project_root}")
        print(f"Chroma DB path: {persist_directory}")
        
        # Check if path exists and what type it is
        if os.path.exists(persist_directory):
            if os.path.isfile(persist_directory):
                print(f"WARNING: {persist_directory} exists as a file, removing it...")
                os.remove(persist_directory)
            elif os.path.isdir(persist_directory):
                print(f"Directory already exists: {persist_directory}")
            else:
                print(f"Unknown type at path: {persist_directory}, removing...")
                try:
                    shutil.rmtree(persist_directory)
                except:
                    os.remove(persist_directory)
        
        # Create directory
        try:
            os.makedirs(persist_directory, exist_ok=True)
            print(f"Directory created/verified: {os.path.exists(persist_directory)}")
        except Exception as e:
            print(f"Error creating directory: {e}")
            # Try alternative path
            persist_directory = os.path.join(project_root, "data", "chroma_database")
            print(f"Trying alternative path: {persist_directory}")
            os.makedirs(persist_directory, exist_ok=True)
        
        try:
            self.client = chromadb.PersistentClient(path=persist_directory)
            self.collection = self.client.get_or_create_collection(
                name="invoices",
                metadata={"description": "Invoice analysis storage"}
            )
            print(f"Collection created: {self.collection.name}")
            print("=" * 50)
            print("CHROMA DB INITIALIZED SUCCESSFULLY")
            print("=" * 50)
        except Exception as e:
            print(f"Error initializing Chroma DB: {e}")
            print("=" * 50)
            print("CHROMA DB INITIALIZATION FAILED")
            print("=" * 50)
            raise e
    
    def add_invoice(self, invoice_data, document_id=None):
        """
        Add invoice to Chroma DB
        """
        print("\n" + "=" * 50)
        print("STARTING CHROMA DB SAVE")
        print("=" * 50)
        
        try:
            print(f"Invoice data type: {type(invoice_data)}")
            print(f"Invoice data (first 200 chars): {str(invoice_data)[:200]}")
            
            # Parse JSON if it's a string
            if isinstance(invoice_data, str):
                print("Processing string data...")
                invoice_data = invoice_data.strip()
                if invoice_data.startswith("```json"):
                    invoice_data = invoice_data[7:]
                    print("Removed ```json prefix")
                if invoice_data.endswith("```"):
                    invoice_data = invoice_data[:-3]
                    print("Removed ``` suffix")
                
                print(f"Cleaned data: {invoice_data}")
                invoice_data = json.loads(invoice_data)
                print("Successfully parsed JSON for Chroma")
            
            # Generate ID if not provided
            if not document_id:
                document_id = invoice_data.get('id', f"invoice_{datetime.now().timestamp()}")
            print(f"Using document ID: {document_id}")
            
            # Create document text for embedding
            doc_text = f"""
            Vendor: {invoice_data.get('vendor', 'N/A')}
            Date: {invoice_data.get('date', 'N/A')}
            Total: {invoice_data.get('total_amount', 'N/A')}
            Category: {invoice_data.get('category', 'N/A')}
            Items: {', '.join([item.get('description', '') for item in invoice_data.get('items', [])])}
            """
            print(f"Document text created: {doc_text}")
            
            # Add to collection
            print("Adding to Chroma collection...")
            self.collection.add(
                documents=[doc_text],
                ids=[document_id],
                metadatas=[{
                    "vendor": invoice_data.get('vendor', ''),
                    "date": invoice_data.get('date', ''),
                    "category": invoice_data.get('category', ''),
                    "total_amount": str(invoice_data.get('total_amount', 0)),
                    "processed_date": datetime.now().isoformat()
                }]
            )
            
            print(f"✅ Invoice added to Chroma DB with ID: {document_id}")
            print("=" * 50)
            print("CHROMA DB SAVE COMPLETED SUCCESSFULLY")
            print("=" * 50)
            return True
            
        except Exception as e:
            print(f"❌ Error adding to Chroma DB: {e}")
            import traceback
            traceback.print_exc()
            print("=" * 50)
            print("CHROMA DB SAVE FAILED")
            print("=" * 50)
            return False
    
    def search_invoices(self, query, n_results=10):
        """
        Search invoices in Chroma DB
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results
    
    def get_all_invoices(self):
        """
        Get all invoices from Chroma DB
        """
        return self.collection.get()