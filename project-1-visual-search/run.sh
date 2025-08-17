#!/bin/bash

# Visual Memory Search - Interactive Launcher
# Easy way to run the interactive CLI

echo "======================================"
echo "   Visual Memory Search - Interactive"
echo "======================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Setting up environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -q -r requirements.txt
    echo "✓ Environment ready"
else
    source venv/bin/activate
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found!"
    echo "Creating .env from template..."
    cp .env.example .env
    echo ""
    echo "Please edit .env and add your OpenAI API key"
    echo "Then run this script again."
    exit 1
fi

# Check if API key is set
if grep -q "your_openai_api_key_here" .env; then
    echo "⚠️  Please update your OpenAI API key in .env file"
    echo "Current .env contains placeholder text"
    exit 1
fi

# Launch interactive mode
echo "Launching Visual Memory Search..."
echo ""
python visual_memory.py

# Alternative: Run with specific command
# python visual_memory.py interactive  # Interactive mode
# python visual_memory.py index screenshots/  # Direct indexing
# python visual_memory.py search "your query"  # Direct search