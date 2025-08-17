#!/usr/bin/env python3
"""
Test ChromaDB functionality
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

print("Testing ChromaDB...")

try:
    from embeddings import VectorStore
    
    # Initialize vector store
    store = VectorStore()
    print("✓ VectorStore initialized")
    
    # Test creating a collection
    test_repo = "test_repo"
    collection = store.get_or_create_collection(test_repo, "commits")
    print(f"✓ Collection created: {collection.name}")
    
    # Test indexing
    test_commits = [
        {
            "hash": "abc123",
            "message": "Initial commit",
            "author": "Test Author",
            "date": "2024-01-01",
            "files_changed": ["file1.py"],
            "semantic_summary": "Started the project",
            "business_impact": "Foundation laid",
            "patterns_introduced": []
        }
    ]
    
    indexed = store.index_commits(test_repo, test_commits)
    print(f"✓ Indexed {indexed} commits")
    
    # Test searching
    results = store.search_commits(test_repo, "initial commit", n_results=1)
    print(f"✓ Search returned {len(results)} results")
    
    # Cleanup
    store.clear_collection(test_repo, "commits")
    print("✓ Collection cleared")
    
    print("\n✅ ChromaDB is working correctly!")
    
except Exception as e:
    print(f"\n❌ ChromaDB Error: {e}")
    print("\nTrying to fix by reinitializing...")
    
    # Remove corrupted database
    import shutil
    if os.path.exists("chroma_db"):
        shutil.rmtree("chroma_db")
        print("Removed old ChromaDB database")
    
    print("Please try running the app again.")