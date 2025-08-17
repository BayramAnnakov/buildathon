#!/usr/bin/env python3
"""Check what was indexed for a specific screenshot"""

import os
import chromadb
from dotenv import load_dotenv

load_dotenv()

# Initialize ChromaDB client
client = chromadb.PersistentClient(path="./chroma_db")

# Get collection without embedding function for querying metadata
collection = client.get_collection("screenshots")

# Get all metadata
results = collection.get(include=['metadatas'])

print("Checking indexed screenshots for '10.53.22'...\n")

for metadata in results['metadatas']:
    if '10.53.22' in metadata.get('filename', ''):
        print(f"File: {metadata['filename']}")
        print(f"\nVisual Description:")
        print(f"{metadata.get('visual_preview', 'N/A')}")
        print(f"\nFull Visual (first 500 chars):")
        # The visual_preview is limited to 200 chars, let's see what we have
        print(metadata.get('visual_preview', '')[:500])
        print(f"\nTopics: {metadata.get('topics', [])}")
        break
else:
    print("Screenshot not found in index")

print("\n" + "="*60)
print("All indexed files:")
for metadata in results['metadatas']:
    print(f"- {metadata['filename']}")