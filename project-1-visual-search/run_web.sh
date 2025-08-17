#!/bin/bash

# Visual Memory Search - Web UI Launcher
# Streamlit interface for visual search

echo "======================================"
echo "   Visual Memory Search - Web UI"
echo "======================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Setting up environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -q -r requirements.txt
    pip install -q -r requirements_web.txt
    echo "✓ Environment ready"
else
    source venv/bin/activate
    # Install web requirements if not already installed
    pip install -q -r requirements_web.txt 2>/dev/null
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

# Launch Streamlit app
echo "🚀 Launching Visual Memory Search Web UI..."
echo "Opening in your browser at http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run Streamlit with custom settings
streamlit run app.py \
    --server.port 8501 \
    --server.address localhost \
    --browser.serverAddress localhost \
    --theme.primaryColor "#4CAF50" \
    --theme.backgroundColor "#FFFFFF" \
    --theme.secondaryBackgroundColor "#F0F2F6" \
    --theme.textColor "#262730"