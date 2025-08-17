#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "Please edit .env with your API keys before running."
    exit 1
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Check for required environment variables
if [ -z "$SLACK_BOT_TOKEN" ]; then
    echo "❌ SLACK_BOT_TOKEN not set in .env file"
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ] && [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "❌ Either OPENAI_API_KEY or ANTHROPIC_API_KEY must be set in .env file"
    exit 1
fi

echo "🚀 Starting Employee Engagement Pulse Dashboard..."
echo "📊 Open http://localhost:8524 in your browser"
echo ""

# Run Streamlit
streamlit run app.py --server.port 8524