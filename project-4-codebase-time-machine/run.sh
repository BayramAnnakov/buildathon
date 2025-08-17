#!/bin/bash

# Codebase Time Machine - Quick Start Script

echo "🕐 Codebase Time Machine - Starting..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
echo "Checking dependencies..."
pip install -q -r backend/requirements.txt

# Check for OpenAI API key
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  Warning: OPENAI_API_KEY not set!"
    echo "Set it with: export OPENAI_API_KEY='your-key-here'"
    echo ""
fi

# Start Streamlit app
echo "🚀 Starting Streamlit app..."
echo "Opening in browser: http://localhost:8508"
echo ""
echo "Press Ctrl+C to stop"
echo ""

streamlit run app.py --server.port 8508