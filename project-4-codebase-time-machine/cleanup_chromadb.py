#!/usr/bin/env python3
"""
Cleanup script for ChromaDB database
Use this when encountering schema or migration issues
"""

import os
import shutil
import sys
from pathlib import Path

def cleanup_chromadb():
    """Clean up ChromaDB database and reset it"""
    
    print("=" * 60)
    print("ChromaDB Cleanup Utility")
    print("=" * 60)
    
    # Find ChromaDB directory
    chroma_dir = Path("chroma_db")
    
    if chroma_dir.exists():
        print(f"Found ChromaDB directory: {chroma_dir.absolute()}")
        
        # Backup option
        response = input("\nDo you want to backup the existing database? (y/n): ").lower()
        if response == 'y':
            backup_dir = Path(f"chroma_db_backup_{os.getpid()}")
            shutil.copytree(chroma_dir, backup_dir)
            print(f"✓ Backed up to: {backup_dir}")
        
        # Remove the directory
        print("\nRemoving ChromaDB directory...")
        shutil.rmtree(chroma_dir)
        print("✓ ChromaDB directory removed")
    else:
        print("No ChromaDB directory found")
    
    # Test that ChromaDB can recreate
    print("\nTesting ChromaDB recreation...")
    try:
        import chromadb
        from chromadb.config import Settings
        
        client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Try to create a test collection
        test_collection = client.create_collection(name="test_collection")
        print("✓ ChromaDB recreated successfully")
        
        # Clean up test collection
        client.delete_collection(name="test_collection")
        print("✓ Test collection cleaned up")
        
        print("\n✅ ChromaDB has been reset successfully!")
        print("You can now run the application without schema errors.")
        
    except Exception as e:
        print(f"\n❌ Error testing ChromaDB: {e}")
        print("Please check your ChromaDB installation")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(cleanup_chromadb())