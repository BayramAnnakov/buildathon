#!/usr/bin/env python3
"""
Quick setup test to verify the Codebase Time Machine is ready to run
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("=" * 60)
print("CODEBASE TIME MACHINE - SETUP VERIFICATION")
print("=" * 60)

# Check Python version
print(f"✓ Python version: {sys.version.split()[0]}")

# Check OpenAI API key
api_key = os.getenv("OPENAI_API_KEY")
if api_key:
    print(f"✓ OpenAI API key loaded: {api_key[:10]}...")
else:
    print("✗ OpenAI API key not found in .env file")
    sys.exit(1)

# Check imports
try:
    import streamlit
    print("✓ Streamlit installed")
except ImportError:
    print("✗ Streamlit not installed")

try:
    import fastapi
    print("✓ FastAPI installed")
except ImportError:
    print("✗ FastAPI not installed")

try:
    import openai
    print("✓ OpenAI library installed")
except ImportError:
    print("✗ OpenAI library not installed")

try:
    import chromadb
    print("✓ ChromaDB installed")
except ImportError:
    print("✗ ChromaDB not installed")

try:
    import plotly
    print("✓ Plotly installed")
except ImportError:
    print("✗ Plotly not installed")

# Test backend imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from semantic_engine import SemanticEngine
    engine = SemanticEngine()
    print("✓ Semantic Engine initialized")
except Exception as e:
    print(f"✗ Semantic Engine error: {e}")

try:
    from embeddings import VectorStore
    store = VectorStore()
    print("✓ Vector Store initialized")
except Exception as e:
    print(f"✗ Vector Store error: {e}")

print("=" * 60)
print("SETUP VERIFICATION COMPLETE")
print("=" * 60)
print("\nTo start the application:")
print("1. Web Interface:  streamlit run app.py")
print("2. CLI:           python cli.py --help")
print("3. API Server:    cd backend && uvicorn main:app --reload")
print("\nQuick test command:")
print("python cli.py analyze https://github.com/octocat/Hello-World --analyze-ai")