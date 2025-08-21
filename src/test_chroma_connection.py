import os
import chromadb

# Test ChromaDB connection
try:
    # Path to your ChromaDB data
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    chroma_path = os.path.join(project_root, 'data', 'chroma_db')
    
    print(f"📂 Testing ChromaDB at: {chroma_path}")
    print(f"📂 Path exists: {os.path.exists(chroma_path)}")
    
    # Initialize ChromaDB client
    client = chromadb.PersistentClient(path=chroma_path)
    print("✅ ChromaDB client created successfully")
    
    # List all collections
    collections = client.list_collections()
    print(f"📊 Found {len(collections)} collections:")
    for collection in collections:
        print(f"   - {collection.name}")
    
    # Try to get the invoices collection
    try:
        invoices_collection = client.get_collection("invoices")
        print("✅ Invoices collection found")
        
        # Get collection info
        count = invoices_collection.count()
        print(f"📊 Collection has {count} documents")
        
        # Test query
        if count > 0:
            # Get a few sample documents
            results = invoices_collection.get(limit=3)
            print(f"📋 Sample documents:")
            for i, doc_id in enumerate(results['ids']):
                metadata = results['metadatas'][i]
                print(f"   {i+1}. {metadata.get('vendor', 'Unknown')} - ${metadata.get('total_amount', 0)}")
            
            # Test similarity search
            print(f"\n🔍 Testing similarity search...")
            search_results = invoices_collection.query(
                query_texts=["grocery shopping"],
                n_results=3
            )
            print(f"📊 Found {len(search_results['ids'][0]) if search_results['ids'] else 0} similar documents")
        
    except Exception as e:
        print(f"❌ Error accessing invoices collection: {e}")
        print("💡 Try creating the collection first by uploading some invoices")
    
except Exception as e:
    print(f"❌ ChromaDB connection failed: {e}")
    print("💡 Make sure ChromaDB is installed: pip install chromadb")